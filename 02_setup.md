# 2. SO-101 のセットアップ

## 概要

リーダーアーム（手で動かす側）でフォロワーアーム（追従する側）を操作できる状態にする。所要時間は約 60 分。

## 準備物

- [1. LeRobot のインストール](./01_install.md) を終えた PC
- 組み立て済みの SO-101 リーダー・フォロワー各 1 台（組み立て方は補足資料 [11. 組み立て](./11_assemble.md)）
- USB ケーブル 2 本、フォロワー用電源
- USB カメラ 2 台（`front`: 正面用、`wrist`: 手元用）

> **安全のために**
> - 配線を抜き差しするときは、必ず電源を切る。
> - フォロワーの周りに物や手を置かない。
> - おかしな動きをしたら、すぐに `Ctrl + C` で止める。

## 机の配置例

アームとカメラを机に固定する。配置は自由に変えてよいが、収録を始めたら動かさない。

![机の配置例](./asset/setup.jpg)

| フォロワー | リーダー |
| --- | --- |
| ![フォロワーの設置例](./asset/setup-follower.jpg) | ![リーダーの設置例](./asset/setup-leader.jpg) |

## 変数の使い方

ポート名などの値は **変数** に保存しておき、コマンドでは変数名で使う。値を一度保存すれば、毎回コマンドを書き換えなくて済む。

| 変数 | 保存する値 | 値を調べる場所 |
| --- | --- | --- |
| `ROBOT_TYPE` | `so101_follower` | 固定（手順 1） |
| `ROBOT_ID` | `my_follower` | 固定（手順 1） |
| `TELEOP_TYPE` | `so101_leader` | 固定（手順 1） |
| `TELEOP_ID` | `my_leader` | 固定（手順 1） |
| `ROBOT_PORT` | フォロワーの USB ポート名 | 手順 2 |
| `TELEOP_PORT` | リーダーの USB ポート名 | 手順 2 |
| `CAMERAS` | 2 台のカメラの設定 | 手順 6 |

変数は LeRobot 用の環境（`lerobot`）に保存する。保存した変数は、ターミナルを閉じても消えない。**新しいターミナルでも `conda activate lerobot` を実行すれば、自動で使えるようになる。**

| やること | コマンド | Mac / Windows |
| --- | --- | --- |
| 変数を保存する | `conda env config vars set ROBOT_ID=my_follower` | 共通 |
| 保存を反映する | `conda activate lerobot`（保存のたびに実行する） | 共通 |
| 保存した変数を一覧で見る | `conda env config vars list` | 共通 |
| コマンドの中で使う | Mac: `$ROBOT_ID` / Windows: `%ROBOT_ID%` | 違う |

`=` の前後にスペースを入れない。コマンドの中で使う書き方が違うので、各手順の **「Mac の場合」「Windows の場合」** のうち、自分の PC の方のコマンドを使う。

## 手順 1: 環境と固定の変数を準備する

```bash
conda activate lerobot
conda env config vars set ROBOT_TYPE=so101_follower
conda env config vars set ROBOT_ID=my_follower
conda env config vars set TELEOP_TYPE=so101_leader
conda env config vars set TELEOP_ID=my_leader
conda activate lerobot
```

1 行目で環境を有効にし、2〜5 行目で変数を 1 つずつ保存し、最後の行で保存を反映する。

`ROBOT_ID` と `TELEOP_ID` は、キャリブレーション結果の保存名である。以降の資料でも同じ名前を使う。

## 手順 2: USB ポートを調べて変数に入れる

1. リーダーとフォロワーを USB で PC につなぐ。フォロワーは電源もつなぐ。
2. 次を実行する。

   ```bash
   lerobot-find-port
   ```

3. `Remove the USB cable...` と出たら、**フォロワーの USB だけ** を抜いて `Enter` を押す。
4. 表示された `The port of this MotorsBus is ...` の値がフォロワーのポートである。USB を差し直す。
5. もう一度 2〜4 を行い、今度はリーダーの USB を抜いてリーダーのポートを調べる。
6. 調べた値を変数に保存する（例の値を自分の値に置き換える）。

   **Mac の場合**

   ```bash
   conda env config vars set ROBOT_PORT=/dev/tty.usbmodem5A7A0185911
   conda env config vars set TELEOP_PORT=/dev/tty.usbmodem5A7A0574321
   conda activate lerobot
   ```

   **Windows の場合**

   ```bat
   conda env config vars set ROBOT_PORT=COM3
   conda env config vars set TELEOP_PORT=COM4
   conda activate lerobot
   ```

7. 保存できたか確認する。

   ```bash
   conda env config vars list
   ```

   `ROBOT_PORT` と `TELEOP_PORT` が表示されれば OK。

> USB を差す場所を変えるとポート名が変わることがある。その場合は調べ直して、6 をやり直す（同じ名前で保存すると上書きされる）。

## 手順 3: モーターを設定する（新品のときだけ）

> **すでに設定済みのアームでは、この手順を飛ばして手順 4 へ進む。**
> 新品のモーターを使うとき、またはモーターを交換したときだけ行う。

各モーターに番号（ID）を書き込む。**ボードにはモーターを 1 個ずつつなぐ**。

### フォロワー

**Mac の場合**

```bash
lerobot-setup-motors \
  --robot.type=$ROBOT_TYPE \
  --robot.port=$ROBOT_PORT
```

**Windows の場合**

```bat
lerobot-setup-motors ^
  --robot.type=%ROBOT_TYPE% ^
  --robot.port=%ROBOT_PORT%
```

画面の指示に従って進める。

1. `Connect the controller board to the 'gripper' motor only` と出たら、グリッパーのモーター **だけ** をボードにつなぎ、`Enter` を押す。
2. `'gripper' motor id set to 6` と出たら成功。
3. 次のモーター名が表示されるので、そのモーターだけをつなぎ替えて `Enter` を押す。6 個すべて繰り返す。
4. 終わったら、モーター同士をケーブルで数珠つなぎにし、肩のモーター（ID 1）をボードにつなぐ。

手順は公式動画で確認できる: [モーター設定の動画](https://huggingface.co/datasets/huggingface/documentation-images/resolve/main/lerobot/setup_motors_so101_2.mp4)

### リーダー

同じ流れで行う。

**Mac の場合**

```bash
lerobot-setup-motors \
  --teleop.type=$TELEOP_TYPE \
  --teleop.port=$TELEOP_PORT
```

**Windows の場合**

```bat
lerobot-setup-motors ^
  --teleop.type=%TELEOP_TYPE% ^
  --teleop.port=%TELEOP_PORT%
```

> エラーが出たら: 電源、USB ケーブル、モーターの 3 ピンケーブルが抜けていないか確認する。

## 手順 4: キャリブレーションする

リーダーとフォロワーが同じ姿勢で同じ値になるよう、各関節の範囲を登録する。**両方のアームで行う。**

### フォロワー

**Mac の場合**

```bash
lerobot-calibrate \
  --robot.type=$ROBOT_TYPE \
  --robot.port=$ROBOT_PORT \
  --robot.id=$ROBOT_ID
```

**Windows の場合**

```bat
lerobot-calibrate ^
  --robot.type=%ROBOT_TYPE% ^
  --robot.port=%ROBOT_PORT% ^
  --robot.id=%ROBOT_ID%
```

1. アームを手で動かし、すべての関節を **可動範囲の真ん中** に合わせて `Enter` を押す。
2. 各関節を **端から端まで** ゆっくり動かす。グリッパーも全開・全閉にする。
3. 全関節を動かしたら `Enter` を押して終了する。

> 2 回目以降は `Press ENTER to use provided calibration file ...` と聞かれる。やり直すときは `c` を入力して `Enter`。

動きは公式動画で確認できる: [キャリブレーションの動画](https://huggingface.co/datasets/huggingface/documentation-images/resolve/main/lerobot/calibrate_so101_2.mp4)

### リーダー

同じ流れで行う。

**Mac の場合**

```bash
lerobot-calibrate \
  --teleop.type=$TELEOP_TYPE \
  --teleop.port=$TELEOP_PORT \
  --teleop.id=$TELEOP_ID
```

**Windows の場合**

```bat
lerobot-calibrate ^
  --teleop.type=%TELEOP_TYPE% ^
  --teleop.port=%TELEOP_PORT% ^
  --teleop.id=%TELEOP_ID%
```

## 手順 5: テレオペレーションで動かす

リーダーを動かすとフォロワーが追従するか確認する。フォロワーの周りに何もないことを確認してから実行する。

**Mac の場合**

```bash
lerobot-teleoperate \
  --robot.type=$ROBOT_TYPE \
  --robot.port=$ROBOT_PORT \
  --robot.id=$ROBOT_ID \
  --teleop.type=$TELEOP_TYPE \
  --teleop.port=$TELEOP_PORT \
  --teleop.id=$TELEOP_ID
```

**Windows の場合**

```bat
lerobot-teleoperate ^
  --robot.type=%ROBOT_TYPE% ^
  --robot.port=%ROBOT_PORT% ^
  --robot.id=%ROBOT_ID% ^
  --teleop.type=%TELEOP_TYPE% ^
  --teleop.port=%TELEOP_PORT% ^
  --teleop.id=%TELEOP_ID%
```

**確認**: リーダーをゆっくり動かし、フォロワーが同じように動けば OK。終了は `Ctrl + C`。

> 動かない・姿勢が大きくずれる場合: `conda env config vars list` で変数の値を確認し、手順 4 のキャリブレーションをやり直す。

## 手順 6: カメラを追加する

### カメラ番号を調べて変数に保存する

1. カメラ 2 台を PC につなぎ、次を実行する。

   ```bash
   lerobot-find-cameras opencv
   ```

2. 見つかったカメラの番号（`0`、`1` など）を確認する。どちらが正面・手元か分からなければ、表示される画像を見て判断する。
3. 2 台分の設定を `CAMERAS` に保存する。`index_or_path:` の後ろの数字が番号である。**`front` の `0` と `wrist` の `1` を、自分の番号に置き換える。**

   ```bash
   conda env config vars set CAMERAS="{front: {type: opencv, index_or_path: 0, width: 640, height: 480, fps: 30}, wrist: {type: opencv, index_or_path: 1, width: 640, height: 480, fps: 30}}"
   conda activate lerobot
   ```

   `CAMERAS` は、カメラの名前（`front`、`wrist`）、番号、解像度（640×480）、フレームレート（30）をまとめた設定である。

### カメラ付きで動かす

**Mac の場合**

```bash
lerobot-teleoperate \
  --robot.type=$ROBOT_TYPE \
  --robot.port=$ROBOT_PORT \
  --robot.id=$ROBOT_ID \
  --robot.cameras="$CAMERAS" \
  --teleop.type=$TELEOP_TYPE \
  --teleop.port=$TELEOP_PORT \
  --teleop.id=$TELEOP_ID \
  --display_data=true
```

**Windows の場合**

```bat
lerobot-teleoperate ^
  --robot.type=%ROBOT_TYPE% ^
  --robot.port=%ROBOT_PORT% ^
  --robot.id=%ROBOT_ID% ^
  --robot.cameras="%CAMERAS%" ^
  --teleop.type=%TELEOP_TYPE% ^
  --teleop.port=%TELEOP_PORT% ^
  --teleop.id=%TELEOP_ID% ^
  --display_data=true
```

**確認**: 映像ウィンドウが開き、次が見えれば OK。

- `front`: 作業台全体と対象物
- `wrist`: グリッパーと対象物

カメラの位置・向き・照明はここで決めて **固定する**。データ収録後に動かすと、学習したモデルがうまく動かなくなる。

カメラ配置の例（左のスタンドに正面カメラ、フォロワーの手首に手元カメラ）:

![カメラ配置の例](./asset/setup.jpg)

> 映像が出ない場合: Zoom などカメラを使うアプリを閉じる。OS の設定でターミナル（Miniforge Prompt）にカメラの使用を許可する。

## 保存した変数を確認する

```bash
conda env config vars list
```

次のように 7 つの変数が表示されれば完了（値は人によって違う）。次の資料でもこの変数をそのまま使う。

```text
ROBOT_TYPE = so101_follower
ROBOT_ID = my_follower
TELEOP_TYPE = so101_leader
TELEOP_ID = my_leader
ROBOT_PORT = /dev/tty.usbmodem5A7A0185911
TELEOP_PORT = /dev/tty.usbmodem5A7A0574321
CAMERAS = {front: {type: opencv, index_or_path: 0, width: 640, height: 480, fps: 30}, wrist: {type: opencv, index_or_path: 1, width: 640, height: 480, fps: 30}}
```

> 間違った値を保存したら、正しい値でもう一度 `conda env config vars set` を実行して上書きする。変数を消すときは `conda env config vars unset 変数名`。

## 次へ

[3. データセットの収録](./03_dataset.md)

## 参考

- [LeRobot 公式: SO-101](https://huggingface.co/docs/lerobot/v0.6.1/so101)
- [LeRobot 公式: Imitation Learning on Real-World Robots](https://huggingface.co/docs/lerobot/v0.6.1/il_robots)
- [LeRobot 公式: Cameras](https://huggingface.co/docs/lerobot/v0.6.1/cameras)
- [LeRobot 公式: quickstart.ipynb](https://github.com/huggingface/lerobot/blob/main/examples/notebooks/quickstart.ipynb)（変数でコマンドを管理する方法の元）
