"""Claude が 2 台のカメラを見てフォロワーアームを動かし、タスクを実行する。

Claude Agent SDK を使う。ロボット操作はこの PC 上のツール（in-process MCP サーバー）で行い、
Claude はツールで画像を見て、関節の目標値を決める。

使い方:
  python tools/claude_arm.py "赤いブロックをつかんで右に置いて"

オプション:
  --max-turns 40        Claude が考えて動く回数の上限
  --max-budget-usd 5    料金の上限（ドル）
  --no-return           終了時に開始姿勢へ戻さない

設定は リポジトリ直下の .env から読み込む。
Ctrl+C で止めると、開始姿勢に戻してからトルクを切る。
"""

import argparse
import asyncio
import base64
import os
import threading
import time
from pathlib import Path
from typing import Any

import cv2
from dotenv import load_dotenv

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    ResultMessage,
    TextBlock,
    ToolAnnotations,
    ToolUseBlock,
    create_sdk_mcp_server,
    tool,
)
from lerobot.cameras.opencv import OpenCVCameraConfig
from lerobot.robots import make_robot_from_config
from lerobot.robots.so_follower import SOFollowerRobotConfig

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env", override=True)  # conda 環境の古い変数より .env を優先

JOINTS = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll", "gripper"]
# 関節の値の範囲（キャリブレーション後の正規化値）
LIMITS = {j: (-100.0, 100.0) for j in JOINTS} | {"gripper": (0.0, 100.0)}
MAX_DELTA_PER_CALL = 30.0  # 1 回の指示で動かせる最大量（安全のため）
STEP_SIZE = 2.0  # 補間の 1 ステップあたりの最大移動量
STEP_DT = 1 / 30  # 補間の周期（秒）

SYSTEM_PROMPT = f"""\
あなたは SO-101 ロボットアーム（6 軸）を操作して、ユーザーのタスクを実行する。

## 使えるツール
- look: 2 台のカメラ画像と現在の関節の値を返す。
  - front: 上から作業台全体を見下ろすカメラ
  - wrist: アームの先（グリッパー付近）に付いたカメラ
- move_joints: 関節を目標値まで動かす。動いた後の画像と関節の値を返す。

## 関節（値はキャリブレーションで正規化されている）
- shoulder_pan: 根元の左右回転（-100〜100）
- shoulder_lift: 肩の上げ下げ（-100〜100）
- elbow_flex: 肘の曲げ伸ばし（-100〜100）
- wrist_flex: 手首の上下（-100〜100）
- wrist_roll: 手首の回転（-100〜100）
- gripper: グリッパー（0 = 閉じる, 100 = 全開）

## 進め方
1. 最初に look で状況を確認する。
2. どの方向に値を変えるとアームがどう動くかは分かっていない。最初は 1 関節ずつ小さく（5〜10）動かし、
   画像で動いた向きを確かめてから大きく動かす。
3. 1 回の move_joints で、各関節は現在値から最大 {MAX_DELTA_PER_CALL:.0f} までしか動かない（それ以上は切り詰められる）。
4. 物をつかむときは、グリッパーを開く → 対象の真上に移動 → 下ろす → 閉じる → 持ち上げる、の順に進め、
   各段階で wrist カメラの画像を見て位置を確認する。
5. アームや物が作業台・周りの物にぶつかりそうなら、止めて別の動きを考える。
6. 終了後、このプログラムはグリッパーを開いてアームを開始姿勢に戻す。持ったまま終わると物が落ちるので、
   タスクで指示がなければ、最後に物を作業台へそっと置いてグリッパーを開いてから終える。
7. 終わったら、何をしたかと結果（成功・失敗）を短く日本語で報告する。
"""


class Arm:
    """フォロワーアームを安全に動かすためのラッパー。ロボットへのアクセスは 1 つずつ行う。"""

    def __init__(self):
        width, height, fps = 640, 480, 30
        cameras = {
            "front": OpenCVCameraConfig(
                index_or_path=int(os.environ["FRONT_CAMERA_INDEX"]), width=width, height=height, fps=fps
            ),
            "wrist": OpenCVCameraConfig(
                index_or_path=int(os.environ["WRIST_CAMERA_INDEX"]), width=width, height=height, fps=fps
            ),
        }
        cfg = SOFollowerRobotConfig(
            port=os.environ["ROBOT_PORT"],
            id=os.environ["ROBOT_ID"],
            cameras=cameras,
        )
        self.robot = make_robot_from_config(cfg)
        self.lock = threading.Lock()
        self.start_pose: dict[str, float] = {}

    def connect(self):
        self.robot.connect()
        self.start_pose = self.joints()
        print("開始姿勢:", fmt_joints(self.start_pose))

    def joints(self) -> dict[str, float]:
        with self.lock:
            pos = self.robot.bus.sync_read("Present_Position")
        return {j: float(pos[j]) for j in JOINTS}

    def observe(self) -> tuple[dict[str, float], dict[str, Any]]:
        with self.lock:
            obs = self.robot.get_observation()
        joints = {j: float(obs[f"{j}.pos"]) for j in JOINTS}
        images = {name: obs[name] for name in ("front", "wrist")}
        return joints, images

    def move(
        self, targets: dict[str, float], relative: bool, use_limits: bool = True
    ) -> tuple[dict[str, float], list[str]]:
        """目標値まで少しずつ動かす。切り詰めた内容をメモとして返す。

        use_limits=False は開始姿勢に戻すときだけ使う（開始姿勢が LIMITS の外にあることがあるため）。
        """
        notes: list[str] = []
        current = self.joints()
        goal = dict(current)
        for j, v in targets.items():
            want = current[j] + v if relative else v
            lo, hi = LIMITS[j] if use_limits else (-float("inf"), float("inf"))
            clipped = max(lo, min(hi, want))
            clipped = max(current[j] - MAX_DELTA_PER_CALL, min(current[j] + MAX_DELTA_PER_CALL, clipped))
            if abs(clipped - want) > 1e-6:
                notes.append(f"{j}: {want:.1f} → {clipped:.1f} に切り詰めた")
            goal[j] = clipped

        n_steps = max(1, int(max(abs(goal[j] - current[j]) for j in JOINTS) / STEP_SIZE))
        for i in range(1, n_steps + 1):
            a = i / n_steps
            cmd = {f"{j}.pos": current[j] + (goal[j] - current[j]) * a for j in JOINTS}
            with self.lock:
                self.robot.send_action(cmd)
            time.sleep(STEP_DT)
        time.sleep(0.4)  # 止まるのを待つ
        return goal, notes

    def shutdown(self, return_home: bool):
        if not self.robot.is_connected:
            return
        try:
            if return_home and self.start_pose:
                print("開始姿勢に戻しています…")
                # 物を持ったまま閉じようとするとグリッパーが過負荷になるので、先に開く
                self.move({"gripper": max(self.joints()["gripper"], 40.0)}, relative=False)
                body = {j: self.start_pose[j] for j in JOINTS if j != "gripper"}
                # MAX_DELTA_PER_CALL を超える距離でも戻れるよう、何回かに分けて動かす
                for _ in range(15):
                    cur = self.joints()
                    if max(abs(cur[j] - body[j]) for j in body) < 2:
                        break
                    self.move(body, relative=False, use_limits=False)
                self.move({"gripper": self.start_pose["gripper"]}, relative=False, use_limits=False)
        except Exception as e:  # 戻す途中で失敗しても、必ずトルクを切りにいく
            print(f"開始姿勢に戻せませんでした: {e}")
        finally:
            self._disconnect_safely()

    def _disconnect_safely(self):
        try:
            self.robot.disconnect()
            print("切断しました（トルク OFF）")
            return
        except Exception as e:
            print(f"切断中にエラー: {e}")
        # 過負荷などで書き込みに失敗したモーターがあれば、少し待ってから 1 つずつトルクを切り直す
        time.sleep(1.0)
        failed = []
        for motor in JOINTS:
            try:
                self.robot.bus.write("Torque_Enable", motor, 0, num_retry=5)
            except Exception:
                failed.append(motor)
        if failed:
            print(f"警告: {failed} のトルクを切れませんでした。フォロワーの電源を一度抜いて挿し直してください。")
        else:
            print("トルクを切りました")


def fmt_joints(joints: dict[str, float]) -> str:
    return ", ".join(f"{j}={v:.1f}" for j, v in joints.items())


def to_jpeg_b64(rgb) -> str:
    ok, buf = cv2.imencode(".jpg", cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 80])
    if not ok:
        raise RuntimeError("JPEG への変換に失敗した")
    return base64.b64encode(buf.tobytes()).decode()


def observation_content(arm: Arm, header: str) -> list[dict[str, Any]]:
    joints, images = arm.observe()
    content: list[dict[str, Any]] = [{"type": "text", "text": f"{header}\n関節: {fmt_joints(joints)}"}]
    for name, img in images.items():
        content.append({"type": "text", "text": f"[{name} カメラ]"})
        content.append({"type": "image", "data": to_jpeg_b64(img), "mimeType": "image/jpeg"})
    return content


def build_server(arm: Arm):
    big = ToolAnnotations(maxResultSizeChars=1_000_000)

    @tool("look", "2 台のカメラ（front: 上から, wrist: アーム先端）の画像と現在の関節の値を取得する。", {}, annotations=big)
    async def look(args: dict[str, Any]) -> dict[str, Any]:
        content = await asyncio.to_thread(observation_content, arm, "現在の状態")
        return {"content": content}

    move_schema = {
        "type": "object",
        "properties": {
            "targets": {
                "type": "object",
                "description": "動かす関節と値。例: {\"shoulder_pan\": 10, \"gripper\": 80}。書かない関節は今の値のまま。",
                "properties": {j: {"type": "number"} for j in JOINTS},
                "additionalProperties": False,
            },
            "relative": {
                "type": "boolean",
                "description": "true なら現在値からの差分、false なら絶対値として扱う。",
            },
        },
        "required": ["targets", "relative"],
        "additionalProperties": False,
    }

    @tool(
        "move_joints",
        f"関節を目標値までゆっくり動かし、動いた後の画像と関節の値を返す。各関節は 1 回で最大 {MAX_DELTA_PER_CALL:.0f} まで。",
        move_schema,
        annotations=big,
    )
    async def move_joints(args: dict[str, Any]) -> dict[str, Any]:
        targets = args.get("targets") or {}
        bad = [k for k in targets if k not in JOINTS]
        if bad or not targets:
            msg = f"不明な関節: {bad}" if bad else "targets が空"
            return {"content": [{"type": "text", "text": f"エラー: {msg}。使える関節: {JOINTS}"}], "is_error": True}
        targets = {k: float(v) for k, v in targets.items()}
        relative = bool(args.get("relative", False))
        print(f"  → move_joints {'relative' if relative else 'absolute'} {targets}")
        goal, notes = await asyncio.to_thread(arm.move, targets, relative)
        header = "移動しました。" + (" 注意: " + " / ".join(notes) if notes else "")
        content = await asyncio.to_thread(observation_content, arm, header)
        return {"content": content}

    return create_sdk_mcp_server(name="robot", version="1.0.0", tools=[look, move_joints])


def setup(max_turns: int, max_budget_usd: float):
    arm = Arm()
    arm.connect()
    options = ClaudeAgentOptions(
        model=os.environ.get("CLAUDE_MODEL", "claude-opus-5-5"),
        system_prompt=SYSTEM_PROMPT,
        tools=[],  # Claude Code 標準のツール（Bash, Edit など）は使わせない
        mcp_servers={"robot": build_server(arm)},
        allowed_tools=["mcp__robot__look", "mcp__robot__move_joints"],
        permission_mode="dontAsk",  # 上の 2 つ以外は拒否
        setting_sources=[],  # ユーザーの Claude Code 設定を読み込まない
        max_turns=max_turns,
        max_budget_usd=max_budget_usd,
        cwd=str(ROOT),
    )
    return arm, options


async def main_async(args):
    arm, options = setup(args.max_turns, args.max_budget_usd)
    try:
        async with ClaudeSDKClient(options=options) as client:
            await client.query(args.task)
            async for msg in client.receive_response():
                if isinstance(msg, AssistantMessage):
                    for block in msg.content:
                        if isinstance(block, TextBlock) and block.text.strip():
                            print(f"Claude: {block.text}")
                        elif isinstance(block, ToolUseBlock) and block.name.endswith("look"):
                            print("  → look")
                elif isinstance(msg, ResultMessage):
                    cost = f"${msg.total_cost_usd:.3f}" if msg.total_cost_usd is not None else "不明"
                    print(f"\n終了: {msg.subtype} / ターン数 {msg.num_turns} / 料金 {cost}")
    finally:
        arm.shutdown(return_home=not args.no_return)


def main():
    p = argparse.ArgumentParser(description="Claude がカメラを見てアームを動かす")
    p.add_argument("task", help="やってほしいタスク（日本語で OK）")
    p.add_argument("--max-turns", type=int, default=40)
    p.add_argument("--max-budget-usd", type=float, default=5.0)
    p.add_argument("--no-return", action="store_true", help="終了時に開始姿勢へ戻さない")
    args = p.parse_args()
    try:
        asyncio.run(main_async(args))
    except KeyboardInterrupt:
        print("\n中断しました")


if __name__ == "__main__":
    main()
