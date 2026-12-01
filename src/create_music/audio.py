"""音声の読み込み・解析・時系列平滑化"""
from __future__ import annotations

import math
import subprocess

import numpy as np

SR = 44100


def load_audio(path: str) -> np.ndarray:
    """ffmpeg でモノラル float32 にデコード（16/24/32bit WAV, MP3 など全対応）"""
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
    raw = subprocess.run(cmd, check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def analyze(audio: np.ndarray, fps: int, n_bands: int, fft_size: int = 4096):
    """フレームごとのバンド強度(0..1)・低音強度・RMS を返す"""
    n_frames = int(math.ceil(len(audio) / SR * fps))
    pad = np.pad(audio, (fft_size, fft_size))
    win = np.hanning(fft_size).astype(np.float32)
    freqs = np.fft.rfftfreq(fft_size, 1 / SR)

    edges = np.logspace(np.log10(35), np.log10(16000), n_bands + 1)
    lo = np.searchsorted(freqs, edges[:-1])
    hi = np.maximum(np.searchsorted(freqs, edges[1:]), lo + 1)
    centers = np.sqrt(edges[:-1] * edges[1:])
    tilt = 3.0 * np.log2(centers / 1000.0)  # +3dB/oct で高域を持ち上げる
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
    """右半周に低→高、左半周に鏡像を配置して 1 周分にリサンプリング"""
    full = np.concatenate([v, v[::-1]])
    x = np.linspace(0, len(full), n_out, endpoint=False)
    return np.interp(x, np.arange(len(full) + 1), np.append(full, full[0]))
