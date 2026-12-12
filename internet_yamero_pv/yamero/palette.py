"""NEEDY / 電波 / 地雷 / 匿名版 color language."""

from __future__ import annotations

import math
from typing import Tuple

RGB = Tuple[int, int, int]


def clamp(x: float, lo: int = 0, hi: int = 255) -> int:
    return max(lo, min(hi, int(x)))


def rgb(r: float, g: float, b: float) -> RGB:
    return (clamp(r), clamp(g), clamp(b))


def lerp(a: RGB, b: RGB, t: float) -> RGB:
    t = max(0.0, min(1.0, t))
    return rgb(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def mul(c: RGB, k: float) -> RGB:
    return rgb(c[0] * k, c[1] * k, c[2] * k)


def add(a: RGB, b: RGB) -> RGB:
    return rgb(a[0] + b[0], a[1] + b[1], a[2] + b[2])


def hsv(h: float, s: float, v: float) -> RGB:
    h = h % 1.0
    i = int(h * 6.0)
    f = h * 6.0 - i
    p = v * (1.0 - s)
    q = v * (1.0 - f * s)
    t = v * (1.0 - (1.0 - f) * s)
    i %= 6
    if i == 0:
        r, g, b = v, t, p
    elif i == 1:
        r, g, b = q, v, p
    elif i == 2:
        r, g, b = p, v, t
    elif i == 3:
        r, g, b = p, q, v
    elif i == 4:
        r, g, b = t, p, v
    else:
        r, g, b = v, p, q
    return rgb(r * 255, g * 255, b * 255)


def rainbow(t: float, s: float = 0.95, v: float = 1.0) -> RGB:
    return hsv(t % 1.0, s, v)


# Core cast
PINK = rgb(255, 105, 180)
HOT_PINK = rgb(255, 20, 147)
MAGENTA = rgb(255, 0, 200)
BLACK = rgb(0, 0, 0)
WHITE = rgb(255, 255, 255)
CRT_GREEN = rgb(80, 255, 120)
PC98_CYAN = rgb(0, 220, 255)
PC98_YELLOW = rgb(255, 240, 80)
NICHAN_BG = rgb(240, 224, 214)
NICHAN_LINK = rgb(0, 0, 204)
HELL_RED = rgb(180, 0, 20)
POISON = rgb(180, 255, 80)
SNOW = rgb(220, 235, 255)
MONITOR = rgb(160, 210, 255)
ANGEL = rgb(255, 250, 220)
VOID = rgb(8, 4, 18)
NIGHT = rgb(12, 10, 40)
JIRAI_BLACK = rgb(20, 10, 18)
JIRAI_PINK = rgb(255, 120, 170)
MYSLLEE = rgb(140, 180, 255)
ECSTASY = rgb(255, 60, 200)
SAIKOU = rgb(255, 230, 40)
FOLLOW = rgb(100, 200, 255)
NUKUMORI = rgb(255, 170, 140)


def mood_color(mood: str, t: float, energy: float = 0.5) -> RGB:
    e = 0.55 + 0.45 * energy
    if mood == "angel":
        return rainbow(t * 0.15 + energy * 0.1, 0.7, e)
    if mood == "cute":
        return lerp(PINK, WHITE, 0.3 + 0.2 * math.sin(t * 3))
    if mood == "lonely":
        return lerp(NIGHT, MONITOR, 0.2 + 0.3 * energy)
    if mood == "hell":
        return lerp(HELL_RED, MAGENTA, (math.sin(t * 8) + 1) * 0.5)
    if mood == "hakkyo":
        return rainbow(t * 2.5 + energy, 1.0, e)
    if mood == "poison":
        return lerp(POISON, SNOW, (math.sin(t * 2) + 1) * 0.5)
    if mood == "warm":
        return lerp(NUKUMORI, FOLLOW, 0.4)
    if mood == "saikou":
        return lerp(SAIKOU, HOT_PINK, (math.sin(t * 10) + 1) * 0.5)
    if mood == "2chan":
        return lerp(NICHAN_BG, PC98_YELLOW, 0.15 * energy)
    if mood == "sacred":
        return lerp(MONITOR, ANGEL, 0.5 + 0.3 * math.sin(t))
    if mood == "glitch":
        return hsv((t * 7 + energy) % 1.0, 1.0, e)
    return rainbow(t * 0.2, 0.8, e)
