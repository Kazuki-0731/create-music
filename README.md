# create-music

WAV や MP3 などの音源から、円形オーディオスペクトラム動画 (MP4) を生成する Python スクリプトです。

## 必要なもの

- Python 3
- ffmpeg（PATH に入っていること）
- Python パッケージ

```sh
pip install numpy opencv-python pillow
```

## 使い方

```sh
# 最小構成
python spectrum_video.py input.wav -o output.mp4

# 色・タイトル・背景画像を指定
python spectrum_video.py input.wav -o out.mp4 --color "#7ff6ff" --title "My Song" --bg bg.jpg

# 先頭 10 秒だけ試し書き出し
python spectrum_video.py input.wav --preview 10

# レインボースタイル
python spectrum_video.py input.wav --style rainbow --title "Audio spectrum"
```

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
