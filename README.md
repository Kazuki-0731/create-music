# create-music

自作の WAV / MP3 音源から、**円形オーディオスペクトラム動画 (MP4)** を生成する Python パッケージ。YouTube への投稿を見据えて、動画生成・圧縮・編集素材の運用までを 1 つのリポジトリにまとめています。

## ディレクトリ構成

```
create-music/
├── src/create_music/       # Python パッケージ本体
│   ├── cli.py              # エントリポイント
│   ├── audio.py            # 音声読み込み・FFT 解析・平滑化
│   ├── render.py           # 描画ループ + ffmpeg パイプ
│   ├── compress.py         # YouTube 向け再エンコード
│   └── styles/             # 描画スタイル（neon, rainbow, ...）
├── assets/                 # 共通素材
│   ├── overlays/           # 透過 PNG / MOV のオーバーレイ
│   ├── thumbnails/         # サムネイル素材・テンプレ
│   ├── editor-projects/    # DaVinci / Premiere テンプレ
│   ├── backgrounds/        # 動画生成時の背景画像
│   └── fonts/              # 日本語フォント（ライセンス次第）
├── tracks/<slug>/          # 曲ごとのプロジェクト
│   ├── config.yml          # title / style / color / bg など
│   ├── source.wav          # 音源（git 対象外）
│   └── out/                # 書き出し結果（git 対象外）
├── scripts/                # render.sh / render_all.sh
└── docs/                   # memo.md（開発会話ログ）、styles.md
```

## 必要なもの

- Python 3.10+
- ffmpeg（`brew install ffmpeg` など）

```sh
pip install -e .
```

## 使い方

### 単発で動画を書き出す

```sh
# 最小構成
python -m create_music input.wav -o output.mp4

# 色・タイトル・背景画像を指定
python -m create_music input.wav -o out.mp4 --color "#7ff6ff" --title "My Song" --bg assets/backgrounds/city.jpg

# 先頭 10 秒だけ試し書き出し
python -m create_music input.wav --preview 10

# レインボースタイル
python -m create_music input.wav --style rainbow --title "Audio spectrum"
```

### 曲ごとに設定をファイル化して書き出す

`tracks/my-song-05/config.yml` に設定を書き、音源を `source.wav` として置いておくと、1 コマンドで書き出せます。

```yaml
# tracks/my-song-05/config.yml
style: neon
color: "#7ff6ff"
title: "My Song 5"
size: 1920x1080
fps: 30
```

```sh
scripts/render.sh tracks/my-song-05                 # 本番
scripts/render.sh tracks/my-song-05 --preview 10    # プレビュー
scripts/render_all.sh                               # tracks/* まとめて
```

### YouTube 向けに圧縮する

```sh
python -m create_music.compress out.mp4 -o out_yt.mp4 --preset youtube-1080p
```

プリセット: `youtube-1080p` / `youtube-4k` / `compact-720p`

## 主なオプション

| オプション | 説明 |
| --- | --- |
| `-o`, `--output` | 出力ファイル名（既定: `spectrum.mp4`） |
| `--style` | `neon` / `rainbow` |
| `--size` | 解像度（既定: `1920x1080`） |
| `--fps` | フレームレート（既定: `30`） |
| `--color` | [neon] メインカラー（HEX） |
| `--hue-speed` | [rainbow] 色の回転速度 |
| `--trail` | [rainbow] 残像の強さ 0..0.9 |
| `--bg` | 背景画像 |
| `--bg-dim` | 背景の明るさ 0..1 |
| `--title` | 曲名テキスト（日本語可） |
| `--font` | タイトル用フォントファイル |
| `--glow` | 発光の強さ 0..2 |
| `--bands` | 周波数バンド数 |
| `--no-particles` | [neon] パーティクルを消す |
| `--preview` | 先頭 N 秒だけ書き出す |
| `--crf` | H.264 CRF（既定: `18`） |

## スタイル

- **neon**: シアン単色。内側の塗りリング、外側のギザギザ線、中央の横バー、パーティクル。
- **rainbow**: 虹色グラデーション。放射状バー、内側の揺れる多重リング、残像、中央タイトル。

新しいスタイルの追加方法は [`docs/styles.md`](docs/styles.md) を参照。

## 開発経緯

元々のプロトタイプと設計メモは [`docs/memo.md`](docs/memo.md)（ブラウザ版 Claude との開発ログ）。
