"""TrueColor character-cell framebuffer + half-block pixel layer."""

from __future__ import annotations

import math
import os
import shutil
from dataclasses import dataclass
from typing import Iterable, List, Optional, Sequence, Tuple

import numpy as np

from .palette import RGB, BLACK, WHITE, clamp, hsv, lerp, mul, rainbow, rgb


# Marks the trailing cell of a fullwidth/CJK glyph — never printed.
WIDE_CONT = "\x00"


@dataclass
class Cell:
    ch: str = " "
    fg: RGB = WHITE
    bg: RGB = BLACK


class Canvas:
    def __init__(self, w: int, h: int):
        self.w = max(40, w)
        self.h = max(12, h)
        self.cells: List[List[Cell]] = [[Cell() for _ in range(self.w)] for _ in range(self.h)]
        # pixel layer (half-block): h*2 rows of RGB, optional
        self.px = np.zeros((self.h * 2, self.w, 3), dtype=np.float32)
        self.use_px = True

    @classmethod
    def from_terminal(cls) -> "Canvas":
        size = shutil.get_terminal_size((100, 30))
        return cls(size.columns, size.lines - 1)

    def clear(self, color: RGB = BLACK) -> None:
        for y in range(self.h):
            for x in range(self.w):
                self.cells[y][x] = Cell(" ", WHITE, color)
        self.px[:, :] = color

    def put(self, x: int, y: int, ch: str, fg: RGB = WHITE, bg: Optional[RGB] = None) -> None:
        if not (0 <= x < self.w and 0 <= y < self.h):
            return
        if not ch:
            return
        glyph = ch[0]
        c = self.cells[y][x]
        c.ch = glyph
        c.fg = fg
        if bg is not None:
            c.bg = bg
        if glyph == WIDE_CONT:
            return
        if _is_wide(glyph):
            if x + 1 < self.w:
                tail = self.cells[y][x + 1]
                tail.ch = WIDE_CONT
                tail.fg = fg
                if bg is not None:
                    tail.bg = bg
        elif x + 1 < self.w and self.cells[y][x + 1].ch == WIDE_CONT:
            self.cells[y][x + 1].ch = " "

    def text(
        self,
        x: int,
        y: int,
        s: str,
        fg: RGB = WHITE,
        bg: Optional[RGB] = None,
        center: bool = False,
    ) -> None:
        if center:
            x = x - display_width(s) // 2
        i = 0
        for ch in s:
            w = 2 if _is_wide(ch) else 1
            if 0 <= x + i < self.w and 0 <= y < self.h:
                self.put(x + i, y, ch, fg, bg)
                if w == 2 and x + i + 1 < self.w:
                    tail = self.cells[y][x + i + 1]
                    tail.ch = WIDE_CONT
                    tail.fg = fg
                    if bg is not None:
                        tail.bg = bg
            i += w

    def text_wrap(self, x: int, y: int, s: str, width: int, fg: RGB = WHITE, bg: Optional[RGB] = None) -> int:
        row = 0
        col = 0
        for ch in s:
            w = 2 if _is_wide(ch) else 1
            if col + w > width:
                row += 1
                col = 0
            self.text(x + col, y + row, ch, fg, bg)
            col += w
        return row + 1

    def rect(self, x: int, y: int, w: int, h: int, bg: RGB, border: Optional[RGB] = None) -> None:
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.put(xx, yy, " ", WHITE, bg)
        if border is not None:
            for xx in range(x, x + w):
                self.put(xx, y, "─", border, bg)
                self.put(xx, y + h - 1, "─", border, bg)
            for yy in range(y, y + h):
                self.put(x, yy, "│", border, bg)
                self.put(x + w - 1, yy, "│", border, bg)
            self.put(x, y, "┌", border, bg)
            self.put(x + w - 1, y, "┐", border, bg)
            self.put(x, y + h - 1, "└", border, bg)
            self.put(x + w - 1, y + h - 1, "┘", border, bg)

    def win98(self, x: int, y: int, w: int, h: int, title: str) -> None:
        body = rgb(192, 192, 192)
        titlebar = rgb(0, 0, 128)
        self.rect(x, y, w, h, body, rgb(255, 255, 255))
        for xx in range(x + 1, x + w - 1):
            self.put(xx, y, " ", WHITE, titlebar)
        self.text(x + 2, y, title[: max(0, w - 6)], WHITE, titlebar)
        self.put(x + w - 3, y, "×", WHITE, rgb(192, 80, 80))

    def set_px(self, x: int, y: int, color: RGB) -> None:
        if 0 <= x < self.w and 0 <= y < self.h * 2:
            self.px[y, x] = color

    def add_px(self, x: int, y: int, color: RGB, k: float = 1.0) -> None:
        if 0 <= x < self.w and 0 <= y < self.h * 2:
            self.px[y, x] = np.clip(self.px[y, x] + np.array(color) * k, 0, 255)

    def fill_px(self, color: RGB) -> None:
        self.px[:, :] = color

    def merge_px_to_cells(self) -> None:
        """Pack pixel pairs into ▀ half-blocks; preserve glyphs & wide tails."""
        for y in range(self.h):
            for x in range(self.w):
                cell = self.cells[y][x]
                top = tuple(int(v) for v in self.px[y * 2, x])
                bot = tuple(int(v) for v in self.px[y * 2 + 1, x])
                if cell.ch not in (" ", "　", ""):
                    # keep glyph / wide-cont; tint bg from pixels
                    cell.bg = bot
                    continue
                if top == bot:
                    cell.ch = " "
                    cell.fg = top
                    cell.bg = top
                else:
                    cell.ch = "▀"
                    cell.fg = top
                    cell.bg = bot

    def to_ansi(self, full: bool = True) -> str:
        parts: List[str] = []
        if full:
            parts.append("\033[H")
        last_fg = None
        last_bg = None
        for y in range(self.h):
            if y:
                parts.append("\n")
            for x in range(self.w):
                c = self.cells[y][x]
                if c.ch == WIDE_CONT:
                    continue
                if c.fg != last_fg:
                    parts.append(f"\033[38;2;{c.fg[0]};{c.fg[1]};{c.fg[2]}m")
                    last_fg = c.fg
                if c.bg != last_bg:
                    parts.append(f"\033[48;2;{c.bg[0]};{c.bg[1]};{c.bg[2]}m")
                    last_bg = c.bg
                parts.append(c.ch if c.ch else " ")
        parts.append("\033[0m")
        return "".join(parts)

    def to_rgb_image(self, cell_w: int = 10, cell_h: int = 18) -> np.ndarray:
        """Rasterize for recording (approx monospace, CJK-friendly)."""
        from PIL import Image, ImageDraw

        img = Image.new("RGB", (self.w * cell_w, self.h * cell_h), BLACK)
        draw = ImageDraw.Draw(img)
        font = _load_font(cell_h - 3)
        font_sm = _load_font(max(10, cell_h - 6))
        for y in range(self.h):
            for x in range(self.w):
                c = self.cells[y][x]
                if c.ch == WIDE_CONT:
                    # already painted with previous wide glyph's bg strip
                    x0, y0 = x * cell_w, y * cell_h
                    draw.rectangle([x0, y0, x0 + cell_w, y0 + cell_h], fill=c.bg)
                    continue
                x0, y0 = x * cell_w, y * cell_h
                wide = _is_wide(c.ch) if c.ch else False
                wspan = cell_w * (2 if wide else 1)
                draw.rectangle([x0, y0, x0 + wspan, y0 + cell_h], fill=c.bg)
                if c.ch and c.ch not in (" ", "　"):
                    f = font if wide or c.ch not in "▀▄█▌▐░▒▓═║┌┐└┘─│" else font_sm
                    draw.text((x0 + 1, y0 + 1), c.ch, fill=c.fg, font=f)
        return np.asarray(img)


def _is_wide(ch: str) -> bool:
    o = ord(ch)
    return (
        0x1100 <= o <= 0x115F
        or 0x2E80 <= o <= 0xA4CF
        or 0xAC00 <= o <= 0xD7A3
        or 0xF900 <= o <= 0xFAFF
        or 0xFE10 <= o <= 0xFE6F
        or 0xFF00 <= o <= 0xFF60
        or 0xFFE0 <= o <= 0xFFE6
        or 0x1F300 <= o <= 0x1FAFF
        or 0x3000 <= o <= 0x30FF
        or 0x4E00 <= o <= 0x9FFF
    )


def display_width(s: str) -> int:
    return sum(2 if _is_wide(ch) else 1 for ch in s)


_FONT_CACHE = {}


def _load_font(size: int):
    from PIL import ImageFont

    if size in _FONT_CACHE:
        return _FONT_CACHE[size]
    candidates = [
        "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                font = ImageFont.truetype(path, size=size)
                _FONT_CACHE[size] = font
                return font
            except Exception:
                continue
    font = ImageFont.load_default()
    _FONT_CACHE[size] = font
    return font


def plasma(x: float, y: float, t: float) -> float:
    return (
        math.sin(x * 0.11 + t)
        + math.sin(y * 0.13 - t * 1.2)
        + math.sin((x + y) * 0.07 + t * 0.7)
        + math.sin(math.hypot(x - 40, y - 20) * 0.09 - t)
    ) * 0.25 + 0.5
