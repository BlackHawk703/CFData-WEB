"""Audio clock, LRC, and precomputed analysis."""

from __future__ import annotations

import re
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np

BPM = 93.75
PULSE_BPM = 187.5
BEAT = 60.0 / BPM
PULSE = 60.0 / PULSE_BPM


@dataclass
class LyricLine:
    t: float
    text: str
    end: float = 0.0


class Analysis:
    def __init__(self, path: Path):
        z = np.load(path)
        self.t = z["t"]
        self.rms = z["rms"]
        self.flux = z["flux"]
        self.duration = float(z["duration"])

    def at(self, t: float) -> Tuple[float, float]:
        if t <= self.t[0]:
            return float(self.rms[0]), float(self.flux[0])
        if t >= self.t[-1]:
            return float(self.rms[-1]), float(self.flux[-1])
        i = int(np.searchsorted(self.t, t))
        i = min(max(i, 1), len(self.t) - 1)
        t0, t1 = self.t[i - 1], self.t[i]
        u = 0.0 if t1 == t0 else (t - t0) / (t1 - t0)
        rms = float(self.rms[i - 1] * (1 - u) + self.rms[i] * u)
        flux = float(self.flux[i - 1] * (1 - u) + self.flux[i] * u)
        return rms, flux


def parse_lrc(path: Path) -> List[LyricLine]:
    lines: List[LyricLine] = []
    rx = re.compile(r"\[(\d+):(\d+(?:\.\d+)?)\](.*)")
    for raw in path.read_text(encoding="utf-8").splitlines():
        m = rx.match(raw.strip())
        if not m:
            continue
        t = int(m.group(1)) * 60 + float(m.group(2))
        text = m.group(3).strip()
        lines.append(LyricLine(t=t, text=text))
    for i, line in enumerate(lines):
        line.end = lines[i + 1].t if i + 1 < len(lines) else line.t + 3.0
    return [ln for ln in lines if ln.text]


def current_lyric(lyrics: List[LyricLine], t: float) -> Optional[LyricLine]:
    cur = None
    for ln in lyrics:
        if ln.t <= t:
            cur = ln
        else:
            break
    return cur


def beat_phase(t: float, bpm: float = BPM, phase0: float = 0.213) -> float:
    period = 60.0 / bpm
    return ((t - phase0) % period) / period


def on_beat(t: float, bpm: float = BPM, phase0: float = 0.213, window: float = 0.08) -> bool:
    return beat_phase(t, bpm, phase0) < window or beat_phase(t, bpm, phase0) > 1 - window


class AudioPlayer:
    """Play flac via ffplay; clock from monotonic time after start."""

    def __init__(self, path: Path):
        self.path = path
        self.proc: Optional[subprocess.Popen] = None
        self.t0 = 0.0
        self.offset = 0.0

    def start(self, start_at: float = 0.0) -> None:
        self.offset = start_at
        cmd = [
            "ffplay",
            "-nodisp",
            "-autoexit",
            "-loglevel",
            "quiet",
            "-ss",
            str(start_at),
            str(self.path),
        ]
        self.proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.t0 = time.monotonic()

    def time(self) -> float:
        return self.offset + (time.monotonic() - self.t0)

    def stop(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.proc = None
