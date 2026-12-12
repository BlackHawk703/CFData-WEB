#!/usr/bin/env python3
"""Rebuild media/analysis.npz from a FLAC/WAV (drop your own copy into media/)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

ROOT = Path(__file__).resolve().parent
MEDIA = ROOT / "media"


def main() -> None:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else MEDIA / "INTERNET_YAMERO.flac"
    if not src.exists():
        raise SystemExit(f"missing audio: {src}")
    data, sr = sf.read(str(src), always_2d=True)
    mono = data.mean(axis=1)
    dur = len(mono) / sr
    g = max(1, int(round(sr / 24000)))
    mono_ds = signal.decimate(mono, g, zero_phase=True) if g > 1 else mono
    sr_ds = sr / g
    hop, frame = 512, 2048
    n_frames = 1 + (len(mono_ds) - frame) // hop
    win = np.hanning(frame)
    rms = np.empty(n_frames)
    specs = []
    for i in range(n_frames):
        chunk = mono_ds[i * hop : i * hop + frame]
        rms[i] = np.sqrt(np.mean(chunk**2))
        specs.append(np.abs(np.fft.rfft(chunk * win)))
    specs = np.asarray(specs)
    flux = np.maximum(0, np.diff(specs, axis=0).sum(axis=1))
    flux = np.concatenate([[0], flux])
    flux = np.convolve(flux, np.ones(5) / 5, mode="same")
    times = np.arange(n_frames) * hop / sr_ds
    t50 = np.arange(0, dur, 1 / 50)
    rms50 = np.interp(t50, times, rms)
    flux50 = np.interp(t50, times, flux)
    rms50 /= rms50.max() + 1e-9
    flux50 /= flux50.max() + 1e-9
    out = MEDIA / "analysis.npz"
    np.savez_compressed(out, t=t50, rms=rms50, flux=flux50, sr=sr, duration=dur)
    print(f"wrote {out} duration={dur:.3f}s")


if __name__ == "__main__":
    main()
