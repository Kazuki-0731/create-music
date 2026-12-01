# 円形オーディオスペクトラム動画をAIで作る — 会話ログ

- 日時: 2026-11-30 〜 2026-12-01（Claude ブラウザ版）
- 目的: 自作のWAV音源から、円形のオーディオスペクトラム動画（YouTube用MP4）を作る
- 成果物: `spectrum_video.py`（このファイルの末尾に全文を掲載）
  - `--style neon`（既定）: シアン単色のデザイン
  - `--style rainbow`: 虹色の放射状バーのデザイン

> Claude Code CLI へ: このファイルは過去の会話の記録です。続きの作業では末尾の `spectrum_video.py` を出発点にしてください。

---

## やり取り 1: シアン単色の円形スペクトラム（neon）

### プロンプト

```
動画編集をAIでやりたい。
やりたいこととしては、私が作成したwavファイルの音源があり、これを動画化させたい。
例えば、添付のような円形のオーディオスペクトラム動画を想定しています。
https://www.youtube.com/watch?v=bOZyxbt4Ct0

参考となる記事です。
https://note.com/elfa/n/na243daec2a1f
```

添付画像: YouTube「My Song 5」（ELFA、限定公開）のスクリーンショット。黒背景に以下の要素。
- 中央: シアンの塗りリング（音に合わせて一部が膨らむ）
- その外側: シアンのギザギザした細い線の円
- 画面中央を横切る、点線状の縦バー列

### Claude の作業

1. 参考の note 記事を確認した。iPad の GarageBand（Live Loops）で作曲し、After Effects でスペクトラム映像を作った制作記録。円形スペクトラムの作り方やコード、設定値は書かれていない（外部チュートリアルへのリンクのみ）。
2. After Effects を使わず、Python + ffmpeg で WAV から直接 MP4 を書き出すスクリプトを作成した。
3. 合成したテスト音源（キック、ハイハット、ノコギリ波のシンセ）で15秒のプレビューを書き出して確認した。
4. 発光が強すぎて内側リングが白飛びしたため、発光の倍率を 1.6 → 0.9 に下げた。
5. 日本語タイトルが Mac / Windows でも表示されるよう、フォントの自動検出（ヒラギノ、游ゴシック、メイリオ、Noto CJK）を追加した。

### 回答（要旨）

WAV を入れると MP4 を書き出す Python スクリプト（spectrum_video.py）を作成。テスト音源で15秒の動画を書き出して見た目を確認済み。

**見た目（添付画像に近づけた）**
- **内側のリング:** 中を塗った太めのリング。低音で膨らみ、なめらかに揺れる。
- **外側の線:** 細いギザギザの線。高い音ほど細かく動き、ゆっくり回る。
- **中央のバー:** 横一列に並び、真ん中が低音で左右対称。
- **その他:** 発光、音量に反応する粒子、曲名の表示（日本語も可）。

**使い方**
```bash
pip install numpy opencv-python pillow   # ffmpeg も必要（brew install ffmpeg）

# まず先頭10秒だけ試す
python spectrum_video.py mysong.wav --preview 10 --title "My Song 5"

# 本番
python spectrum_video.py mysong.wav -o mysong.mp4 --title "My Song 5" --color "#7ff6ff"
```

**主なオプション**
- `--bg 画像`: 背景画像を敷く。明るさは `--bg-dim` で調整。
- `--color`: メインの色。曲ごとに色を変えるとシリーズにできる。
- `--glow`: 発光の強さ。0にすると光らない。
- `--size 3840x2160`: 4Kで書き出す。
- `--fps 60`: 60fpsで書き出す。

書き出し速度: 15秒の動画に約13秒（2コアのクラウド環境）。2分の曲なら2分弱が目安。音源は ffmpeg で読むので、24bit WAV や MP3 もそのまま使える。

---

## やり取り 2: 虹色の放射状バー（rainbow）

### プロンプト

```
https://www.youtube.com/watch?v=0_wd38J5718
こういう感じにもできますか？
```

添付画像: YouTube「【After Effects】オーディオスペクトラムの作り方 Audio Spectrum《アフターエフェクトチュートリアル》」（TETERON）のスクリーンショット。濃紺〜黒の背景に以下の要素。
- 円の外向きに伸びる多数の細い放射状バー
- 角度ごとに虹色のグラデーション（上がマゼンタ、左がオレンジ、下が黄〜緑）
- 内側に重なって揺れる複数の細い線（残像のような見た目）
- 中央に白い文字「Audio spectrum」

### Claude の作業

1. スクリプトを「スタイル」クラス（`NeonStyle` / `RainbowStyle`）に分け、`--style` で切り替えられるようにした。
2. rainbow スタイルを実装した。
   - 図形はすべてグレースケールのマスクに描き、角度ごとの色相マップを掛けて虹色にする（描画の手間を省くため）。
   - 前フレームのマスクを減衰させて重ね、残像を出す。
3. 15秒のプレビューを書き出して確認した。ピーク時に上のバーが画面外にはみ出したので、バーの長さを `300 * vb**2.2` → `230 * vb**2.6` に変更し、短めでトゲの立った形にした。
4. neon スタイルが壊れていないことも確認した。

### 回答（要旨）

同じスクリプトに `--style rainbow` を追加。前回のシアンのデザインも `--style neon`（既定）でそのまま使える。

**rainbow スタイルの中身**
- **放射状のバー:** 円の外向きに240本並び、真上が低音で左右対称。キックで上に大きく伸びる。
- **色:** 角度ごとに虹色のグラデーション。時間とともにゆっくり回る。
- **内側のリング:** 3本の線が音に合わせて揺れ、前フレームの形が残像として薄く残る。
- **背景と文字:** 中央が少し明るい濃紺〜黒のグラデーション背景。`--title` の文字は白で画面中央に置く。

**使い方**
```bash
python spectrum_video.py mysong.wav -o mysong.mp4 --style rainbow --title "Audio spectrum"
```

**rainbow 用の調整オプション**
- `--hue-speed`: 色の回転速度。初期値は8、0で固定。
- `--trail`: 残像の強さ（0〜0.9）。0で残像なし。
- `--glow`: 発光の強さ。参考動画くらいならそのままでよい。

注意: テスト音源は単調な合成音なので、バーが全体的に密集して見えた。実際の曲では帯域ごとのメリハリが出る。書き出しは neon より重く、15秒で約27秒、2分の曲なら4分弱が目安。

---

## 設計メモ

**音声の解析（`analyze()`）**
- 音源は ffmpeg でモノラル float32 / 44.1kHz にデコードする。
- 1フレームごとに 4096 サンプルの FFT（ハン窓）をとる。
- 35Hz〜16kHz を対数間隔のバンドに分ける（neon は72本、rainbow は120本）。
- 高域が見えるように +3dB/oct の補正をかける。
- 曲全体の 99.7 パーセンタイルを上限にして、そこから -50dB までを 0〜1 に正規化する。
- 低音（150Hz以下）の強さと RMS も別に出す（脈動とパーティクルの速さに使う）。

**動きのなめらかさ**
- 時間方向: 立ち上がりを速く、減衰をゆっくりにする（`envelope()`。スペクトラムは attack 0.7 / decay 0.18、低音は 0.8 / 0.12）。
- 円周方向: ガウス平滑化（`circ_smooth()`）。
- 配置: 右半周に低音→高音を並べ、左半周に鏡像を置いて継ぎ目をなくす（`mirror()`）。真上が低音になる。

**描画**
- OpenCV で描画する（`LINE_AA` と `shift=4` でサブピクセル描画）。
- 発光: 1/4 に縮小 → ガウスぼかし → 拡大して加算する。
- 合成は黒背景のレイヤーに加算するので、黒が透明扱いになる。

**出力**
- 生フレームを ffmpeg にパイプで渡し、libx264（veryfast, CRF 18, yuv420p）と AAC 320k で MP4 にする。`+faststart` 付き。

**今後の改善候補**
- 実際の曲での見え方の調整（バンド数、正規化の幅、バーの長さ）
- 速度改善（フレーム描画の並列化）
- スタイルの追加

---

## 付録: spectrum_video.py（全文）

```python
#!/usr/bin/env python3
"""
WAV（またはffmpegが読める音源）から円形オーディオスペクトラム動画(MP4)を生成する。

必要なもの:
  - ffmpeg（PATHに入っていること）
  - pip install numpy opencv-python pillow

使い方:
  python spectrum_video.py input.wav -o output.mp4
  python spectrum_video.py input.wav -o out.mp4 --color "#7ff6ff" --title "My Song 5" --bg bg.jpg
  python spectrum_video.py input.wav --preview 10   # 先頭10秒だけ試し書き出し
  python spectrum_video.py input.wav --style rainbow --title "Audio spectrum"
"""
import argparse
import math
import subprocess
import sys

import cv2
import numpy as np

SR = 44100


# ---------------------------------------------------------------- 音声読み込み
def load_audio(path: str) -> np.ndarray:
    """ffmpegでモノラルfloat32にデコード（16/24/32bit WAV, MP3等すべて対応）"""
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
    raw = subprocess.run(cmd, check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


# ---------------------------------------------------------------- 解析
def analyze(audio: np.ndarray, fps: int, n_bands: int, fft_size: int = 4096):
    """フレームごとのバンド強度(0..1)・低音強度・RMSを返す"""
    n_frames = int(math.ceil(len(audio) / SR * fps))
    pad = np.pad(audio, (fft_size, fft_size))
    win = np.hanning(fft_size).astype(np.float32)
    freqs = np.fft.rfftfreq(fft_size, 1 / SR)

    edges = np.logspace(np.log10(35), np.log10(16000), n_bands + 1)
    lo = np.searchsorted(freqs, edges[:-1])
    hi = np.maximum(np.searchsorted(freqs, edges[1:]), lo + 1)
    centers = np.sqrt(edges[:-1] * edges[1:])
    tilt = 3.0 * np.log2(centers / 1000.0)  # 高域を持ち上げて見栄えを均す (+3dB/oct)
    bass_hi = np.searchsorted(freqs, 150)

    spec_db = np.zeros((n_frames, n_bands), np.float32)
    bass = np.zeros(n_frames, np.float32)
    rms = np.zeros(n_frames, np.float32)
    for f in range(n_frames):
        c = int(f / fps * SR) + fft_size
        seg = pad[c - fft_size // 2: c + fft_size // 2]
        mag = np.abs(np.fft.rfft(seg * win))
        band = np.array([mag[a:b].max() for a, b in zip(lo, hi)])
        spec_db[f] = 20 * np.log10(band + 1e-9) + tilt
        bass[f] = mag[1:bass_hi].mean()
        rms[f] = np.sqrt(np.mean(seg ** 2))

    # 曲全体で正規化（ピーク付近=1, そこから-50dB=0）
    top = np.percentile(spec_db, 99.7)
    spec = np.clip((spec_db - (top - 50)) / 50, 0, 1)
    bass = bass / (np.percentile(bass, 99) + 1e-9)
    rms = rms / (np.percentile(rms, 99) + 1e-9)
    return spec, np.clip(bass, 0, 1.2), np.clip(rms, 0, 1.2)


def envelope(x: np.ndarray, attack: float, decay: float) -> np.ndarray:
    """立ち上がり速く・減衰ゆっくりの平滑化（時間方向）"""
    out = np.empty_like(x)
    s = x[0]
    for i in range(len(x)):
        k = np.where(x[i] > s, attack, decay)
        s = s + (x[i] - s) * k
        out[i] = s
    return out


def circ_smooth(v: np.ndarray, sigma: float) -> np.ndarray:
    """円周方向のガウス平滑化（ループの継ぎ目なし）"""
    if sigma <= 0:
        return v
    r = int(sigma * 3) + 1
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    ext = np.concatenate([v[-r:], v, v[:r]])
    return np.convolve(ext, k, mode="same")[r:-r]


def mirror(v: np.ndarray, n_out: int) -> np.ndarray:
    """右半周に低→高、左半周に鏡像を配置して1周分にリサンプリング"""
    full = np.concatenate([v, v[::-1]])
    x = np.linspace(0, len(full), n_out, endpoint=False)
    return np.interp(x, np.arange(len(full) + 1), np.append(full, full[0]))


# ---------------------------------------------------------------- 描画
def hex_to_bgr(h: str):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return (b, g, r)


def polar(cx, cy, radii, rot=0.0):
    n = len(radii)
    th = np.linspace(0, 2 * np.pi, n, endpoint=False) - np.pi / 2 + rot
    pts = np.stack([cx + radii * np.cos(th), cy + radii * np.sin(th)], 1)
    return (pts * 16).astype(np.int32)  # shift=4 でサブピクセル描画


def load_font(font_path, size):
    from PIL import ImageFont
    candidates = [font_path] if font_path else [
        "/System/Library/Fonts/ヒラギノ角ゴシック W4.ttc",          # macOS
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "C:/Windows/Fonts/YuGothM.ttc", "C:/Windows/Fonts/meiryo.ttc",  # Windows
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",      # Linux
        "NotoSansCJK-Regular.ttc",
    ]
    for p in candidates:
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    print("日本語フォントが見つかりません。--font で指定してください", file=sys.stderr)
    return ImageFont.load_default(size)


def make_title_layer(w, h, title, color_bgr, font_path, center=False, spacing=0.0):
    """タイトル文字レイヤー（黒背景・加算合成用）。center=True で画面中央に配置"""
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (w, h), (0, 0, 0))
    d = ImageDraw.Draw(img)
    size = int(h * 0.045)
    font = load_font(font_path, size)
    b, g, r = color_bgr
    gap = size * spacing
    widths = [d.textlength(ch, font=font) for ch in title]
    tw = sum(widths) + gap * (len(title) - 1)
    x = (w - tw) / 2
    y = (h - size) / 2 - size * 0.15 if center else h * 0.86
    for ch, cw in zip(title, widths):
        d.text((x, y), ch, font=font, fill=(r, g, b))
        x += cw + gap
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)


def radial_gradient(W, H, inner_bgr, outer_bgr):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 1.2
    d = np.clip(d, 0, 1)[..., None] ** 1.2
    a, b = np.array(inner_bgr, np.float32), np.array(outer_bgr, np.float32)
    return (a * (1 - d) + b * d).astype(np.uint8)


# ---------------------------------------------------------------- スタイル: neon
class NeonStyle:
    """シアン単色: 内側の塗りリング＋外側のギザギザ線＋中央の横バー＋パーティクル"""
    default_bands = 72

    def __init__(self, W, H, fps, args):
        self.W, self.H, self.fps, self.args = W, H, fps, args
        self.col = hex_to_bgr(args.color)
        self.dim = tuple(int(c * 0.55) for c in self.col)
        self.U = H / 1080
        rng = np.random.default_rng(7)
        self.NP = 0 if args.no_particles else 140
        self.p_ang = rng.uniform(0, 2 * np.pi, self.NP)
        self.p_dist = rng.uniform(0, 1, self.NP)
        self.p_spd = rng.uniform(0.6, 1.6, self.NP)
        self.p_size = rng.uniform(1.0, 2.6, self.NP)
        self.title = make_title_layer(W, H, args.title, self.col, args.font) if args.title else None
        self.bg = np.zeros((H, W, 3), np.uint8)

    def draw(self, f, v, b, rms):
        W, H, U, col, dim = self.W, self.H, self.U, self.col, self.dim
        cx, cy = W / 2, H / 2
        pulse = 1 + 0.05 * b
        R_in, A_in, R_out, A_out, N = 250 * U, 90 * U, 360 * U, 70 * U, 720
        fg = np.zeros((H, W, 3), np.uint8)

        vo = mirror(circ_smooth(v, 0.6), N)
        cv2.polylines(fg, [polar(cx, cy, R_out * pulse + A_out * vo ** 1.3, rot=f / self.fps * 0.08)],
                      True, dim, max(1, int(2 * U)), cv2.LINE_AA, shift=4)

        vi = mirror(circ_smooth(v, 2.5), N)
        outer = polar(cx, cy, R_in * pulse + A_in * vi ** 1.6)
        inner = polar(cx, cy, np.full(N, R_in * pulse - 10 * U))[::-1]
        cv2.fillPoly(fg, [outer, inner], col, cv2.LINE_AA, shift=4)

        nb = 64
        idx = np.abs(np.linspace(-1, 1, nb))
        bv = np.interp(idx * (len(v) - 1), np.arange(len(v)), v)
        for x, a in zip(np.linspace(W * 0.08, W * 0.92, nb), bv):
            hh = (4 + 38 * a ** 1.8) * U
            cv2.line(fg, (int(x), int(cy - hh)), (int(x), int(cy + hh)),
                     col if a > 0.45 else dim, max(2, int(4 * U)), cv2.LINE_AA)

        if self.NP:
            self.p_dist[:] = (self.p_dist + self.p_spd * (0.0015 + 0.006 * rms)) % 1.0
            pr = R_out + self.p_dist * (max(W, H) * 0.6)
            px, py = cx + pr * np.cos(self.p_ang), cy + pr * np.sin(self.p_ang)
            alpha = np.sin(self.p_dist * np.pi) * (0.35 + 0.65 * min(1.0, rms))
            for x, y, s_, a in zip(px, py, self.p_size, alpha):
                cv2.circle(fg, (int(x * 16), int(y * 16)), int(s_ * U * 16),
                           tuple(int(c * a) for c in col), -1, cv2.LINE_AA, shift=4)

        if self.title is not None:
            fg = cv2.add(fg, self.title)
        return fg, 0.9


# ---------------------------------------------------------------- スタイル: rainbow
class RainbowStyle:
    """虹色グラデーション: 放射状バー＋内側の揺れる多重リング＋残像＋中央タイトル"""
    default_bands = 120

    def __init__(self, W, H, fps, args):
        self.W, self.H, self.fps, self.args = W, H, fps, args
        self.U = H / 1080
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        ang = np.arctan2(xx - W / 2, -(yy - H / 2))           # 真上=0, 時計回り
        self.hue_base = (ang / (2 * np.pi) * 180) % 180          # OpenCVのHueは0..180
        self.sat = np.full((H, W), 235, np.uint8)
        self.val = np.full((H, W), 255, np.uint8)
        self.prev = np.zeros((H, W), np.uint8)
        self.title = (make_title_layer(W, H, args.title, (255, 255, 255), args.font,
                                       center=True, spacing=0.12) if args.title else None)
        self.bg = radial_gradient(W, H, (40, 34, 30), (8, 8, 10))

    def hue_layer(self, f):
        off = f / self.fps * args_hue_speed(self.args)
        h = ((self.hue_base + off) % 180).astype(np.uint8)
        return cv2.cvtColor(cv2.merge([h, self.sat, self.val]), cv2.COLOR_HSV2BGR)

    def draw(self, f, v, b, rms):
        W, H, U = self.W, self.H, self.U
        cx, cy = W / 2, H / 2
        pulse = 1 + 0.04 * b
        R = 255 * U * pulse
        mask = np.zeros((H, W), np.uint8)

        # 放射状バー（真上が低音、左右対称）
        NB = 240
        vb = mirror(circ_smooth(v, 0.8), NB)
        th = np.linspace(0, 2 * np.pi, NB, endpoint=False) - np.pi / 2
        r0 = R + 8 * U
        r1 = r0 + 6 * U + 230 * U * vb ** 2.6
        c, s = np.cos(th), np.sin(th)
        segs = np.stack([np.stack([cx + r0 * c, cy + r0 * s], 1),
                         np.stack([cx + r1 * c, cy + r1 * s], 1)], 1)
        cv2.polylines(mask, list((segs * 16).astype(np.int32)), False, 255,
                      max(2, int(3 * U)), cv2.LINE_AA, shift=4)

        # 内側の揺れる多重リング
        N = 720
        for k, (inten, sm, amp, rot) in enumerate([(255, 1.2, 26, 0.0), (190, 2.0, 20, 0.35),
                                                   (130, 3.0, 16, -0.6)]):
            vr = mirror(circ_smooth(v, sm), N)
            wob = 4 * U * np.sin(np.linspace(0, 2 * np.pi * 7, N, endpoint=False) + f / self.fps * (1.5 + k))
            rr = R - (6 + 16 * k) * U + amp * U * vr * 1.4 + wob
            cv2.polylines(mask, [polar(cx, cy, rr, rot=rot * vr.mean())], True, inten,
                          max(1, int(2 * U)), cv2.LINE_AA, shift=4)

        # 残像（前フレームを減衰させて重ねる）
        trail = self.args.trail
        if trail > 0:
            mask = cv2.max(mask, cv2.convertScaleAbs(self.prev, alpha=trail))
        self.prev = mask

        fg = cv2.multiply(self.hue_layer(f), cv2.merge([mask, mask, mask]), scale=1 / 255)
        if self.title is not None:
            fg = cv2.add(fg, self.title)
        return fg, 1.2


def args_hue_speed(args):
    return args.hue_speed


STYLES = {"neon": NeonStyle, "rainbow": RainbowStyle}


# ---------------------------------------------------------------- メイン
def main():
    ap = argparse.ArgumentParser(description="円形オーディオスペクトラム動画ジェネレーター")
    ap.add_argument("input")
    ap.add_argument("-o", "--output", default="spectrum.mp4")
    ap.add_argument("--style", choices=STYLES.keys(), default="neon", help="neon / rainbow")
    ap.add_argument("--size", default="1920x1080")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--color", default="#7ff6ff", help="[neon] メインカラー")
    ap.add_argument("--hue-speed", type=float, default=8.0, help="[rainbow] 色の回転速度（0で固定）")
    ap.add_argument("--trail", type=float, default=0.55, help="[rainbow] 残像の強さ 0..0.9")
    ap.add_argument("--bg", help="背景画像（任意）")
    ap.add_argument("--bg-dim", type=float, default=0.45, help="背景の明るさ 0..1")
    ap.add_argument("--title", help="曲名テキスト（日本語可）")
    ap.add_argument("--font", help="タイトル用フォントファイル(.ttf/.ttc/.otf)")
    ap.add_argument("--glow", type=float, default=1.0, help="発光の強さ 0..2")
    ap.add_argument("--bands", type=int, help="周波数バンド数（省略時はスタイル既定）")
    ap.add_argument("--no-particles", action="store_true", help="[neon] パーティクルを消す")
    ap.add_argument("--preview", type=float, help="先頭N秒だけ書き出す")
    ap.add_argument("--crf", type=int, default=18)
    args = ap.parse_args()

    W, H = map(int, args.size.lower().split("x"))
    fps = args.fps
    Style = STYLES[args.style]
    style = Style(W, H, fps, args)

    print("音源を読み込み中...", file=sys.stderr)
    audio = load_audio(args.input)
    if args.preview:
        audio = audio[: int(args.preview * SR)]
    print("スペクトラム解析中...", file=sys.stderr)
    spec, bass, rms = analyze(audio, fps, args.bands or Style.default_bands)
    spec = envelope(spec, attack=0.7, decay=0.18)
    bass = envelope(bass, attack=0.8, decay=0.12)
    n_frames = len(spec)

    bg = style.bg
    if args.bg:
        img = cv2.imread(args.bg)
        if img is None:
            sys.exit(f"背景画像を読めません: {args.bg}")
        s = max(W / img.shape[1], H / img.shape[0])
        img = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        y0, x0 = (img.shape[0] - H) // 2, (img.shape[1] - W) // 2
        bg = (img[y0:y0 + H, x0:x0 + W] * args.bg_dim).astype(np.uint8)

    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error",
         "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
         "-i", args.input, *(["-t", str(args.preview)] if args.preview else []),
         "-map", "0:v", "-map", "1:a",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", str(args.crf), "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "320k", "-shortest", "-movflags", "+faststart", args.output],
        stdin=subprocess.PIPE)

    gs = (W // 4, H // 4)
    for f in range(n_frames):
        fg, glow_gain = style.draw(f, spec[f], float(bass[f]), float(rms[f]))
        if args.glow > 0:  # 発光（縮小→ぼかし→拡大して加算）
            small = cv2.GaussianBlur(cv2.resize(fg, gs, interpolation=cv2.INTER_AREA), (0, 0), 6)
            glow = cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)
            fg = cv2.addWeighted(fg, 1.0, glow, glow_gain * args.glow, 0)
        ff.stdin.write(cv2.add(bg, fg).tobytes())
        if f % (fps * 5) == 0:
            print(f"\r描画中 {f / n_frames * 100:5.1f}%", end="", file=sys.stderr)

    ff.stdin.close()
    ff.wait()
    print(f"\r完了: {args.output}            ", file=sys.stderr)


if __name__ == "__main__":
    main()
```
