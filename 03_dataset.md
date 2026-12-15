# 3. データセットの収録

## 概要

リーダーでお手本の動き（デモ）を操作し、学習用データとして Hugging Face Hub に保存する。所要時間は約 90 分。

## 準備物

- [2. SO-101 のセットアップ](./02_setup.md) で保存した変数
- Hugging Face アカウント（手順 2 で作る）
- 白い立方体と茶色い箱

> **公開範囲に注意**
> データセットは **誰でも見られる公開設定** で Hub に保存される。人の顔、名札、画面、書類などがカメラに映らないようにする。

## この資料で追加する変数

| 変数 | 例 | 値を決める場所 |
| --- | --- | --- |
| `TASK_DESCRIPTION` | `白い立方体を茶色い箱に入れる` | 手順 3（全エピソードで同じ文を使う） |
| `DATASET_REPO_ID` | `taro-yamada/so101-pick-cube-test` | 手順 4（`Hugging Face のユーザー名/データセット名`） |

**エピソード** は 1 回分のデモのこと（置く → つかむ → 運ぶ → 離す、までの 1 回）。

変数の保存と使い方は [2. SO-101 のセットアップ](./02_setup.md#変数の使い方) と同じ。コマンドは **「Mac の場合」「Windows の場合」** のうち、自分の PC の方を使う。

## 手順 1: 変数を確認する

ターミナルを開き、次を実行する。

```bash
conda activate lerobot
conda env config vars list
```

2 で保存した `ROBOT_PORT`、`CAMERAS` などが表示されれば OK。新しいターミナルでも、`conda activate lerobot` だけで使える。

## 手順 2: Hugging Face にログインする

1. [Hugging Face](https://huggingface.co/join) でアカウントを作る。
2. [Access Tokens](https://huggingface.co/settings/tokens) で **Create new token** を押し、種類を **Write** にして作成する。
3. 表示されたトークン（`hf_` で始まる文字列）をコピーする。**一度しか表示されない。**
4. 次を実行し、トークンを貼り付けて `Enter` を押す（入力しても画面には何も表示されない）。

   ```bash
   hf auth login
   ```

   追加の質問（git credential など）が出たら `n` でよい。

5. ユーザー名を確認する。

   ```bash
   hf auth whoami
   ```

   表示されたユーザー名（例: `taro-yamada`）を、手順 4 のデータセット名に使う。

> トークンはパスワードと同じ。チャットやスクリーンショットに載せない。次の [4. ACT の学習と評価](./04_act.md) でも使う。

## 手順 3: タスクを決める

収録前に、次を決めて紙やメモに書いておく。

| 決めること | 例 |
| --- | --- |
| タスク | 白い立方体を茶色い箱に入れる |
| 成功の条件 | 立方体が茶色い箱に入り、グリッパーが離れている |
| 立方体の置き場所 | 茶色い箱の中 |
| 立方体の開始位置 | テープで印を付けた 5 か所（左手前・左奥・中央・右手前・右奥） |
| 固定するもの | カメラ、茶色い箱、照明 |

**ポイント**: カメラ映像だけを見て、自分でもタスクができるかを確認する。見えないものはモデルにも分からない。

決めたタスクを変数に保存する。

```bash
conda env config vars set TASK_DESCRIPTION="白い立方体を茶色い箱に入れる"
conda activate lerobot
```

## 手順 4: 試しに 3 回収録する

本番の前に、正しく保存できるかを 3 エピソードで確かめる。

1. 試し用の保存先を変数に保存する。**`taro-yamada` を手順 2 のユーザー名に置き換える。** データセット名は小文字・数字・ハイフンで付け、`eval_` で始めない。

   ```bash
   conda env config vars set DATASET_REPO_ID=taro-yamada/so101-pick-cube-test
   conda activate lerobot
   ```

2. 収録を始める。

   **Mac の場合**

   ```bash
   lerobot-record \
     --robot.type=$ROBOT_TYPE \
     --robot.port=$ROBOT_PORT \
     --robot.id=$ROBOT_ID \
     --robot.cameras="$CAMERAS" \
     --teleop.type=$TELEOP_TYPE \
     --teleop.port=$TELEOP_PORT \
     --teleop.id=$TELEOP_ID \
     --display_data=true \
     --dataset.repo_id=$DATASET_REPO_ID \
     --dataset.single_task="$TASK_DESCRIPTION" \
     --dataset.num_episodes=3 \
     --dataset.episode_time_s=30 \
     --dataset.reset_time_s=10 \
     --dataset.no_stamp=true
   ```

   **Windows の場合**

   ```bat
   lerobot-record ^
     --robot.type=%ROBOT_TYPE% ^
     --robot.port=%ROBOT_PORT% ^
     --robot.id=%ROBOT_ID% ^
     --robot.cameras="%CAMERAS%" ^
     --teleop.type=%TELEOP_TYPE% ^
     --teleop.port=%TELEOP_PORT% ^
     --teleop.id=%TELEOP_ID% ^
     --display_data=true ^
     --dataset.repo_id=%DATASET_REPO_ID% ^
     --dataset.single_task="%TASK_DESCRIPTION%" ^
     --dataset.num_episodes=3 ^
     --dataset.episode_time_s=30 ^
     --dataset.reset_time_s=10 ^
     --dataset.no_stamp=true
   ```

| 指定 | 意味 |
| --- | --- |
| `--dataset.repo_id` | 保存先（`ユーザー名/データセット名`） |
| `--dataset.num_episodes` | 収録する回数 |
| `--dataset.episode_time_s` | 1 回の最大秒数 |
| `--dataset.reset_time_s` | 次の回までの片付け時間（秒） |
| `--dataset.no_stamp=true` | 名前に日時を付け足さない |

### 収録の流れ

1. 収録が始まったら、リーダーを操作してタスクを行う。
2. 終わったら `→` キーで次へ進む（30 秒たつと自動で進む）。
3. 片付け時間（10 秒）の間に、立方体とアームを最初の位置へ戻す。
4. 3 回終わると、動画の変換と Hub へのアップロードが自動で始まる。**終わるまでターミナルを閉じない。**

### キー操作

| キー | 動作 |
| --- | --- |
| `→` または `n` | 今の回を終えて次へ進む |
| `←` または `r` | 今の回を捨てて撮り直す |
| `Esc` または `q` | 収録を終了して保存・アップロードする |

> macOS でキーが効かない場合: 収録中はターミナルをクリックして選択した状態にしておく。

## 手順 5: 保存したデータを確認する

1. [LeRobot Dataset Visualizer](https://huggingface.co/spaces/lerobot/visualize_dataset) を開く。
2. `DATASET_REPO_ID` の値（例: `taro-yamada/so101-pick-cube-test`）を入力して表示する。値は `conda env config vars list` で確認できる。
3. 3 回分すべてについて、次を確認する。

- [ ] `front` と `wrist` の両方の映像が最後まで映っている
- [ ] 立方体・グリッパー・茶色い箱が見えている
- [ ] 白い画面、映像の乱れ、途中停止がない

問題があれば、カメラや照明を直して手順 4 をやり直す。やり直すときは、`DATASET_REPO_ID` を `taro-yamada/so101-pick-cube-test2` のように **別の名前で保存し直す**（同じ名前ではエラーになる）。

## 手順 6: 本番の 50 回を収録する

試しの収録に問題がなければ、名前を本番用に変えて 50 回収録する。

1. 記録せずに 5〜10 回練習し、動かし方を毎回そろえる。
2. 本番用の保存先を変数に保存し直す（`taro-yamada` を自分のユーザー名に置き換える）。

   ```bash
   conda env config vars set DATASET_REPO_ID=taro-yamada/so101-pick-cube
   conda activate lerobot
   ```

3. 手順 4 の収録コマンドを、`--dataset.num_episodes=3` を `--dataset.num_episodes=50` に変えて実行する。
4. 立方体の開始位置を 5 か所に分け、**各 10 回ずつ** 収録する。

| 開始位置 | 回数 |
| --- | ---: |
| 左手前 | 10 |
| 左奥 | 10 |
| 中央 | 10 |
| 右手前 | 10 |
| 右奥 | 10 |

### 良いデータにするコツ

- 動きの順番（近づく → つかむ → 持ち上げる → 運ぶ → 離す）を毎回そろえる。
- 失敗したり、もたついたりした回は `←` で撮り直す。**成功したデモだけを残す。**
- 終わったらすぐ `→` を押し、止まっているだけの時間を入れない。
- カメラ、照明、茶色い箱の位置は途中で変えない。

収録後は、手順 5 と同じ方法で 50 回分を確認する。

## 途中で中断した・あとから追加したい場合

同じデータセットに続けて収録できる。

1. `conda activate lerobot` を実行し、`conda env config vars list` で `DATASET_REPO_ID` が続けたいデータセットになっているか確認する。
2. 次を実行する。`--dataset.num_episodes` は **追加する回数**（合計数ではない）。例は 20 回追加する場合。

   **Mac の場合**

   ```bash
   lerobot-record \
     --robot.type=$ROBOT_TYPE \
     --robot.port=$ROBOT_PORT \
     --robot.id=$ROBOT_ID \
     --robot.cameras="$CAMERAS" \
     --teleop.type=$TELEOP_TYPE \
     --teleop.port=$TELEOP_PORT \
     --teleop.id=$TELEOP_ID \
     --display_data=true \
     --dataset.repo_id=$DATASET_REPO_ID \
     --dataset.single_task="$TASK_DESCRIPTION" \
     --dataset.num_episodes=20 \
     --dataset.episode_time_s=30 \
     --dataset.reset_time_s=10 \
     --resume=true \
     --dataset.root=$HOME/.cache/huggingface/lerobot/$DATASET_REPO_ID
   ```

   **Windows の場合**

   ```bat
   lerobot-record ^
     --robot.type=%ROBOT_TYPE% ^
     --robot.port=%ROBOT_PORT% ^
     --robot.id=%ROBOT_ID% ^
     --robot.cameras="%CAMERAS%" ^
     --teleop.type=%TELEOP_TYPE% ^
     --teleop.port=%TELEOP_PORT% ^
     --teleop.id=%TELEOP_ID% ^
     --display_data=true ^
     --dataset.repo_id=%DATASET_REPO_ID% ^
     --dataset.single_task="%TASK_DESCRIPTION%" ^
     --dataset.num_episodes=20 ^
     --dataset.episode_time_s=30 ^
     --dataset.reset_time_s=10 ^
     --resume=true ^
     --dataset.root=%USERPROFILE%\.cache\huggingface\lerobot\%DATASET_REPO_ID%
   ```

カメラ・ID・タスク説明は、最初の収録と同じ値を使う。

## うまくいかないとき

| 症状 | 対処 |
| --- | --- |
| アップロードで `401` / `403` が出る | `hf auth whoami` を確認し、**Write** 権限のトークンで `hf auth login` をやり直す |
| `already exists` と出て始まらない | 同じ名前のデータセットがある。新しく作るなら `DATASET_REPO_ID` を別の名前で保存し直す。続きなら上の「追加したい場合」を使う |
| `repo_id` などが空のままコマンドが動く | 変数が読み込まれていない。`conda activate lerobot` を実行し、`conda env config vars list` で確認する |
| カメラが映らない | カメラを使う他のアプリを閉じ、`lerobot-find-cameras opencv` で番号を確認し直す |
| アップロードだけ失敗した | データは PC に残っている。ネット接続を確認し、次を実行する |

アップロードのやり直し:

**Mac の場合**

```bash
hf upload $DATASET_REPO_ID $HOME/.cache/huggingface/lerobot/$DATASET_REPO_ID --repo-type dataset
```

**Windows の場合**

```bat
hf upload %DATASET_REPO_ID% %USERPROFILE%\.cache\huggingface\lerobot\%DATASET_REPO_ID% --repo-type dataset
```

## 保存した変数を確認する

```bash
conda env config vars list
```

2 の 7 つに加えて、次の 2 つが表示されれば完了。次の資料でもこの変数をそのまま使う。

```text
TASK_DESCRIPTION = 白い立方体を茶色い箱に入れる
DATASET_REPO_ID = taro-yamada/so101-pick-cube
```

## 次へ

[4. ACT の学習と評価](./04_act.md)

## 参考

- [LeRobot 公式: Record a dataset](https://huggingface.co/docs/lerobot/v0.7.1/il_robots#record-a-dataset)
- [What makes a good dataset（公式ブログ）](https://huggingface.co/blog/lerobot-datasets#what-makes-a-good-dataset)
