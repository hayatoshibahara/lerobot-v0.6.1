"""Follower アームとカメラの映像を Rerun に表示する（leader 不要）。

フォロワーのトルクは切ったままにするので、手でアームを動かして
関節の値とカメラ映像を確認できる。Ctrl+C で終了。

使い方 (Mac):
  python tools/view_follower.py \
    --robot.type=$ROBOT_TYPE --robot.port=$ROBOT_PORT --robot.id=$ROBOT_ID \
    --robot.cameras="$CAMERAS"
"""

import time
from dataclasses import dataclass

from lerobot.cameras.opencv import OpenCVCameraConfig  # noqa: F401  (registers type: opencv)
from lerobot.configs import parser
from lerobot.robots import (  # noqa: F401
    RobotConfig,
    make_robot_from_config,
    so_follower,
)
from lerobot.utils.visualization_utils import (
    init_visualization,
    log_visualization_data,
    shutdown_visualization,
)


@dataclass
class ViewConfig:
    robot: RobotConfig
    fps: int = 30


@parser.wrap()
def main(cfg: ViewConfig):
    init_visualization("rerun", session_name="view_follower")
    robot = make_robot_from_config(cfg.robot)
    robot.connect()
    robot.bus.disable_torque()  # 手で動かせるようにする
    print("Rerun に表示中。Ctrl+C で終了。")
    try:
        while True:
            start = time.perf_counter()
            obs = robot.get_observation()
            log_visualization_data("rerun", observation=obs)
            time.sleep(max(0.0, 1 / cfg.fps - (time.perf_counter() - start)))
    except KeyboardInterrupt:
        pass
    finally:
        robot.disconnect()
        shutdown_visualization("rerun")


if __name__ == "__main__":
    main()
