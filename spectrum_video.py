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
