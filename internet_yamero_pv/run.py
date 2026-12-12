#!/usr/bin/env python3
"""INTERNET YAMERO — full console PV.

Usage:
  python3 run.py                  # live terminal + audio
  python3 run.py --start 100      # seek
  python3 run.py --record out.mp4 # offline render (no live audio)
  python3 run.py --preview 30     # record first N seconds
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from yamero.audio_sync import Analysis, AudioPlayer, current_lyric, parse_lrc
from yamero.canvas import Canvas
from yamero.scenes import FrameContext, render_frame, section_at


MEDIA = ROOT / "media"
DEFAULT_AUDIO = MEDIA / "INTERNET_YAMERO.flac"
DEFAULT_LRC = MEDIA / "INTERNET_YAMERO.lrc"
DEFAULT_ANALYSIS = MEDIA / "analysis.npz"


def find_audio() -> Path:
    for name in (
        "INTERNET_YAMERO.flac",
        "INTERNET YAMERO.flac",
        "NEEDY GIRL OVERDOSE,KOTOKO,Aiobahn +81 - INTERNET YAMERO.flac",
    ):
        p = MEDIA / name
        if p.exists():
            return p
        p2 = ROOT.parent / name
        if p2.exists():
            return p2
    return DEFAULT_AUDIO


def enter_alt_screen() -> None:
    sys.stdout.write("\033[?1049h\033[?25l\033[2J\033[H")
    sys.stdout.flush()


def leave_alt_screen() -> None:
    sys.stdout.write("\033[?25h\033[?1049l\033[0m\n")
    sys.stdout.flush()


def play_live(args: argparse.Namespace) -> None:
    audio = find_audio()
    if not audio.exists():
        print(f"Audio not found: {audio}", file=sys.stderr)
        print("Place the FLAC in internet_yamero_pv/media/INTERNET_YAMERO.flac", file=sys.stderr)
        sys.exit(1)
    lyrics = parse_lrc(DEFAULT_LRC)
    analysis = Analysis(DEFAULT_ANALYSIS)
    cols = args.width or None
    rows = args.height or None
    if cols and rows:
        cv = Canvas(cols, rows)
    else:
        cv = Canvas.from_terminal()

    player = AudioPlayer(audio)
    enter_alt_screen()
    player.start(args.start)
    fps = args.fps
    frame_dt = 1.0 / fps
    try:
        while True:
            t = player.time()
            if t >= analysis.duration - 0.05:
                break
            t0 = time.monotonic()
            rms, flux = analysis.at(t)
            lyric = current_lyric(lyrics, t)
            local = (t - lyric.t) if lyric else 0.0
            progress = 0.0
            if lyric and lyric.end > lyric.t:
                progress = max(0.0, min(1.0, (t - lyric.t) / (lyric.end - lyric.t)))
            ctx = FrameContext(
                t=t,
                rms=rms,
                flux=flux,
                lyric=lyric,
                section=section_at(t),
                local=local,
                progress=progress,
            )
            cv.clear()
            render_frame(cv, ctx)
            sys.stdout.write(cv.to_ansi(full=True))
            sys.stdout.flush()
            elapsed = time.monotonic() - t0
            time.sleep(max(0.0, frame_dt - elapsed))
    except KeyboardInterrupt:
        pass
    finally:
        player.stop()
        leave_alt_screen()


def record_video(args: argparse.Namespace) -> None:
    import subprocess

    import numpy as np
    from PIL import Image

    lyrics = parse_lrc(DEFAULT_LRC)
    analysis = Analysis(DEFAULT_ANALYSIS)
    cv = Canvas(args.width or 120, args.height or 36)
    fps = args.fps
    start = args.start
    end = analysis.duration if args.preview <= 0 else min(analysis.duration, start + args.preview)
    out = Path(args.record)
    out.parent.mkdir(parents=True, exist_ok=True)

    # pipe raw frames to ffmpeg
    audio = find_audio()
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{cv.w * 10}x{cv.h * 18}",
        "-r",
        str(fps),
        "-i",
        "-",
    ]
    if audio.exists():
        cmd += ["-ss", str(start), "-i", str(audio), "-shortest"]
    cmd += [
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "18",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        str(out),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    n_frames = int((end - start) * fps)
    try:
        for i in range(n_frames):
            t = start + i / fps
            rms, flux = analysis.at(t)
            lyric = current_lyric(lyrics, t)
            local = (t - lyric.t) if lyric else 0.0
            progress = 0.0
            if lyric and lyric.end > lyric.t:
                progress = max(0.0, min(1.0, (t - lyric.t) / (lyric.end - lyric.t)))
            ctx = FrameContext(
                t=t,
                rms=rms,
                flux=flux,
                lyric=lyric,
                section=section_at(t),
                local=local,
                progress=progress,
            )
            cv.clear()
            render_frame(cv, ctx)
            img = cv.to_rgb_image(10, 18)
            # ensure even dims for yuv420p
            h, w, _ = img.shape
            if w % 2 or h % 2:
                img = np.ascontiguousarray(img[: h - h % 2, : w - w % 2])
            proc.stdin.write(img.tobytes())
            if i % 30 == 0:
                print(f"\rrender {i}/{n_frames} t={t:.2f}s [{section_at(t)}]", end="", flush=True)
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        rc = proc.wait()
        print()
        if rc != 0:
            print(err[-2000:], file=sys.stderr)
            raise SystemExit(f"ffmpeg failed: {rc}")
        print(f"wrote {out}")
    except BrokenPipeError:
        err = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        print(err[-2000:], file=sys.stderr)
        raise


def main() -> None:
    ap = argparse.ArgumentParser(description="INTERNET YAMERO console PV")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--fps", type=float, default=24.0)
    ap.add_argument("--width", type=int, default=0)
    ap.add_argument("--height", type=int, default=0)
    ap.add_argument("--record", type=str, default="")
    ap.add_argument("--preview", type=float, default=0.0, help="seconds to record (with --record)")
    args = ap.parse_args()
    if args.record:
        if not args.width:
            args.width = 100
        if not args.height:
            args.height = 32
        record_video(args)
    else:
        play_live(args)


if __name__ == "__main__":
    main()
