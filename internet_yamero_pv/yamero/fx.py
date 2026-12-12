"""Composable visual machines — plasma, glitch, particles, UI, AA, geometry."""

from __future__ import annotations

import math
import random
from typing import List, Optional, Sequence, Tuple

import numpy as np

from .canvas import Canvas, display_width, plasma
from .palette import (
    ANGEL,
    BLACK,
    CRT_GREEN,
    ECSTASY,
    FOLLOW,
    HELL_RED,
    HOT_PINK,
    MAGENTA,
    MONITOR,
    NICHAN_BG,
    NICHAN_LINK,
    NIGHT,
    NUKUMORI,
    PC98_CYAN,
    PC98_YELLOW,
    PINK,
    POISON,
    RGB,
    SAIKOU,
    SNOW,
    VOID,
    WHITE,
    hsv,
    lerp,
    mood_color,
    mul,
    rainbow,
    rgb,
)

KAOMOJI = [
    "(´・ω・`)",
    "(´；ω；`)",
    "(╯°□°）╯",
    "ヽ(゜∀゜)メ",
    "ｷﾀ――(ﾟ∀ﾟ)――!!",
    "(´▽｀)",
    " (†_†) ",
    "(༎ຶ⌑༎ຶ)",
    "ʕ•̫͡•ʕ•̫͡•ʔ•̫͡•ʔ",
    "(๑•̀ㅂ•́)و✧",
    "⊂(ﾟДﾟ⊂⌒`つ´Дﾟ)つ",
    "( ͡° ͜ʖ ͡°)",
    "¯\\_(ツ)_/¯",
    "(；〃∀〃)",
    "₍₍ (̨̡ ‾᷄ᗣ‾᷅ )̧̢ ₎₎",
]

NICHAN_SLANG = [
    "キボンヌ！",
    "オワタ！",
    "半年ROMれ！",
    "ｷﾀ――(ﾟ∀ﾟ)――!!",
    "age",
    "漏れ",
    "香具師",
    "逝ってヨシ",
    "ワロタ",
    "ぽまいら",
    "乙",
    "ぬるぽ",
    "ガッ",
    "禿同",
    "無理ぽ",
    "オマエモナー",
    "うｐ汁",
    "日本語でおｋ",
    ">>1の母です",
    "これは乙じゃなくてポニーテール",
    "ﾌﾋﾋ",
    "お礼は三行",
    "ID:???*",
    "sage",
    "gw",
    "安価",
]

HANDLES = [
    "@ame_chan",
    "@yami_girls",
    "@denpa_core",
    "@2ch_ghost",
    "@needygirl",
    "@internet_angel",
    "@kuso_genjitsu",
    "@myslee_melt",
    "@iine_spider",
    "@rom_only",
    "@ageage",
    "@poison_snow",
]


def seed_for(t: float, salt: int = 0) -> random.Random:
    return random.Random((int(t * 1000) ^ (salt * 2654435761)) & 0xFFFFFFFF)


def draw_plasma(cv: Canvas, t: float, energy: float, sat: float = 0.9, speed: float = 1.0) -> None:
    ph = t * speed
    yy = np.arange(cv.h * 2)[:, None]
    xx = np.arange(cv.w)[None, :]
    v = (
        np.sin(xx * 0.11 + ph)
        + np.sin(yy * 0.13 - ph * 1.2)
        + np.sin((xx + yy) * 0.07 + ph * 0.7)
        + np.sin(np.hypot(xx - 40, yy - 20) * 0.09 - ph)
    ) * 0.25 + 0.5
    v = (v + energy * 0.25 + ph * 0.05) % 1.0
    # HSV rainbow vectorized
    h = v
    s = sat
    val = 0.35 + 0.55 * energy
    i = np.floor(h * 6.0).astype(np.int32)
    f = h * 6.0 - i
    p = val * (1.0 - s)
    q = val * (1.0 - f * s)
    tch = val * (1.0 - (1.0 - f) * s)
    i = i % 6
    r = np.choose(i, [val, q, p, p, tch, val])
    g = np.choose(i, [tch, val, val, q, p, p])
    b = np.choose(i, [p, p, tch, val, val, q])
    cv.px[:, :, 0] = np.clip(r * 255, 0, 255)
    cv.px[:, :, 1] = np.clip(g * 255, 0, 255)
    cv.px[:, :, 2] = np.clip(b * 255, 0, 255)


def draw_void_stars(cv: Canvas, t: float, n: int = 80, color: RGB = MONITOR) -> None:
    rng = seed_for(t * 0.02, 7)
    for i in range(n):
        x = rng.randrange(cv.w)
        y = rng.randrange(cv.h * 2)
        tw = 0.4 + 0.6 * abs(math.sin(t * 3 + i))
        cv.add_px(x, y, mul(color, tw), 1.0)


def draw_scanlines(cv: Canvas, t: float, strength: float = 0.15) -> None:
    for y in range(0, cv.h * 2, 2):
        cv.px[y] *= 1.0 - strength
    band = int((t * 40) % (cv.h * 2))
    cv.px[band] = np.clip(cv.px[band] + 40, 0, 255)


def draw_glitch_slices(cv: Canvas, t: float, energy: float) -> None:
    rng = seed_for(t, 99)
    n = int(2 + energy * 12)
    for _ in range(n):
        y = rng.randrange(cv.h * 2)
        h = rng.randint(1, 3)
        shift = rng.randint(-8, 8)
        for dy in range(h):
            yy = min(cv.h * 2 - 1, y + dy)
            row = np.roll(cv.px[yy], shift, axis=0)
            if rng.random() < 0.4:
                row = row[:, ::-1] * 0 + np.array(rainbow(rng.random(), 1.0, 0.9), dtype=np.float32)
            cv.px[yy] = row


def draw_noise(cv: Canvas, t: float, amount: float) -> None:
    if amount <= 0:
        return
    noise = (np.random.rand(cv.h * 2, cv.w, 1) - 0.5) * 255 * amount
    cv.px = np.clip(cv.px + noise, 0, 255)


def draw_tunnel(cv: Canvas, t: float, energy: float, hue_speed: float = 0.2) -> None:
    cx, cy = cv.w / 2, cv.h
    yy = np.arange(cv.h * 2)[:, None]
    xx = np.arange(cv.w)[None, :]
    dx, dy = xx - cx, yy - cy
    r = np.hypot(dx, dy) + 0.001
    a = np.arctan2(dy, dx)
    v = (18.0 / r + a * 0.3 + t * 1.5 + hue_speed * t) % 1.0
    bright = 0.2 + 0.7 * energy * (1 - np.minimum(1.0, r / 50))
    h = v
    s = 0.85
    i = np.floor(h * 6.0).astype(np.int32) % 6
    f = h * 6.0 - np.floor(h * 6.0)
    p = bright * (1.0 - s)
    q = bright * (1.0 - f * s)
    tc = bright * (1.0 - (1.0 - f) * s)
    rr = np.choose(i, [bright, q, p, p, tc, bright])
    gg = np.choose(i, [tc, bright, bright, q, p, p])
    bb = np.choose(i, [p, p, tc, bright, bright, q])
    cv.px[:, :, 0] = np.clip(rr * 255, 0, 255)
    cv.px[:, :, 1] = np.clip(gg * 255, 0, 255)
    cv.px[:, :, 2] = np.clip(bb * 255, 0, 255)


def draw_waves(cv: Canvas, t: float, energy: float, color_a: RGB = FOLLOW, color_b: RGB = PINK) -> None:
    yy = np.arange(cv.h * 2)[:, None]
    xx = np.arange(cv.w)[None, :]
    w1 = np.sin(xx * 0.15 + t * 2 + yy * 0.05)
    w2 = np.sin(xx * 0.07 - t * 1.3 + yy * 0.1)
    v = (w1 + w2) * 0.25 + 0.5
    a = np.array(color_a, dtype=np.float32)
    b = np.array(color_b, dtype=np.float32)
    mix = a + (b - a) * v[..., None]
    scale = (0.3 + 0.7 * energy * v)[..., None]
    cv.px[:] = np.clip(mix * scale, 0, 255)


def draw_snow(cv: Canvas, t: float, n: int = 60, poison: bool = False) -> None:
    rng = seed_for(math.floor(t * 8), 3)
    for i in range(n):
        x = (rng.random() * cv.w + t * (10 + i % 7)) % cv.w
        y = (rng.random() * cv.h * 2 + t * (15 + i % 5)) % (cv.h * 2)
        c = POISON if poison and i % 3 == 0 else SNOW
        cv.add_px(int(x), int(y), c, 0.9)
        if i % 4 == 0:
            cv.add_px(int(x) + 1, int(y), mul(c, 0.5), 0.6)


def draw_spider_web(cv: Canvas, t: float, energy: float) -> None:
    cx, cy = cv.w // 2, cv.h
    for r in range(3, min(cv.w, cv.h * 2) // 2, 3):
        pts = []
        for i in range(12):
            a = i / 12 * math.tau + t * 0.2
            x = int(cx + math.cos(a) * r)
            y = int(cy + math.sin(a) * r * 0.7)
            pts.append((x, y))
        for i, (x, y) in enumerate(pts):
            x2, y2 = pts[(i + 1) % len(pts)]
            _line_px(cv, x, y, x2, y2, lerp(HELL_RED, MAGENTA, energy))
    for i in range(12):
        a = i / 12 * math.tau + t * 0.2
        _line_px(cv, cx, cy, int(cx + math.cos(a) * cv.w * 0.45), int(cy + math.sin(a) * cv.h * 0.9), HOT_PINK)


def _line_px(cv: Canvas, x0: int, y0: int, x1: int, y1: int, color: RGB) -> None:
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(steps + 1):
        u = i / steps
        x = int(x0 + (x1 - x0) * u)
        y = int(y0 + (y1 - y0) * u)
        cv.add_px(x, y, color, 0.85)


def draw_particles(cv: Canvas, t: float, n: int, palette: Sequence[RGB], speed: float = 1.0) -> None:
    rng = seed_for(0, 55)
    for i in range(n):
        px = (rng.random() * cv.w + math.sin(t * speed + i) * 10) % cv.w
        py = (rng.random() * cv.h * 2 + t * speed * (8 + i % 9)) % (cv.h * 2)
        cv.add_px(int(px), int(py), palette[i % len(palette)], 0.8)


def draw_big_chars(
    cv: Canvas,
    text: str,
    t: float,
    energy: float,
    y: Optional[int] = None,
    jitter: float = 0.0,
    color: Optional[RGB] = None,
) -> None:
    if not text:
        return
    from .canvas import _is_wide

    y = cv.h // 2 if y is None else y
    x = max(0, (cv.w - display_width(text)) // 2)
    rng = seed_for(t, 12)
    for i, ch in enumerate(text):
        fg = color or rainbow((t * 0.5 + i * 0.07) % 1.0, 0.95, 0.85 + 0.15 * energy)
        jx = int((rng.random() - 0.5) * jitter * energy * 6) if jitter else 0
        jy = int((rng.random() - 0.5) * jitter * energy * 2) if jitter else 0
        cv.text(x + jx, y + jy, ch, fg, VOID if energy > 0.6 else None)
        x += 2 if _is_wide(ch) else 1


def draw_typewriter(cv: Canvas, text: str, progress: float, x: int, y: int, fg: RGB, bg: Optional[RGB] = None) -> None:
    n = max(0, min(len(text), int(len(text) * progress)))
    cv.text(x, y, text[:n], fg, bg)
    if progress < 1 and int(progress * 20) % 2 == 0:
        cv.put(x + display_width(text[:n]), y, "▌", fg, bg)


def draw_lyric_banner(cv: Canvas, text: str, t: float, local_t: float, energy: float, mood: str) -> None:
    if not text:
        return
    fg = mood_color(mood, t, energy)
    # shadow / echo layers — reserve bottom row for status
    for k, dy in enumerate((-1, 0, 1)):
        col = mul(fg, 0.35 + 0.65 * (k == 1))
        x = (cv.w - display_width(text)) // 2 + int(math.sin(t * 4 + k) * energy * 2)
        y = cv.h - 4 + dy
        if 0 <= y < cv.h - 1:
            cv.text(max(0, x), y, text, col, VOID if k == 1 else None)


def draw_angel(cv: Canvas, t: float, energy: float) -> None:
    """Blocky angel silhouette — インターネット・エンジェル."""
    art = [
        "      ░▒░      ",
        "     ░███░     ",
        "    ░█████░    ",
        "   ░██▀█▀██░   ",
        "   ░█ ░ ░ █░   ",
        "  ▓▓▓█████▓▓▓  ",
        " ▓▓█████████▓▓ ",
        "▓█████████████▓",
        "  ░░██░░░██░░  ",
        "  ░██░░░░░██░  ",
        " ░██░░░░░░░██░ ",
    ]
    ox = (cv.w - 16) // 2
    oy = max(1, cv.h // 2 - 7)
    pulse = 0.7 + 0.3 * math.sin(t * 3)
    for j, row in enumerate(art):
        for i, ch in enumerate(row):
            if ch == " ":
                continue
            c = lerp(ANGEL, PINK, (math.sin(t + i * 0.2 + j * 0.1) + 1) * 0.5)
            c = mul(c, pulse * (0.6 + 0.4 * energy))
            cv.put(ox + i, oy + j, ch, c, VOID)


def draw_account_swarm(cv: Canvas, t: float, n: int = 18) -> None:
    rng = seed_for(math.floor(t * 2), 21)
    for i in range(n):
        h = HANDLES[i % len(HANDLES)]
        x = int((rng.random() * cv.w + math.sin(t + i) * 5)) % max(1, cv.w - display_width(h))
        y = int((rng.random() * (cv.h - 4) + t * (0.5 + i % 5) * 0.3)) % max(1, cv.h - 2)
        alpha = 0.4 + 0.6 * abs(math.sin(t * 2 + i))
        cv.text(x, y, h, mul(PC98_CYAN, alpha), None)


def draw_iine_rain(cv: Canvas, t: float) -> None:
    hearts = ["♡", "♥", "いいね", "❤", "＋"]
    rng = seed_for(math.floor(t * 12), 8)
    for i in range(25):
        s = hearts[i % len(hearts)]
        x = rng.randrange(max(1, cv.w - 4))
        y = int((t * (8 + i % 6) + i * 3) % cv.h)
        cv.text(x, y, s, HOT_PINK if i % 2 else MAGENTA)


def draw_nichan_board(cv: Canvas, t: float, energy: float, flood: bool = False) -> None:
    cv.clear(NICHAN_BG)
    cv.use_px = False
    header_bg = rgb(255, 204, 102)
    for x in range(cv.w):
        cv.put(x, 0, " ", WHITE, header_bg)
    cv.text(2, 0, "【実況】INTERNET YAMERO 専用 ★80", rgb(0, 0, 0), header_bg)
    cv.text(2, 1, "https://2ch.sc/denpa/  名無しさん@インターネット", NICHAN_LINK, NICHAN_BG)
    n_posts = 12 if flood else 8
    rng = seed_for(math.floor(t * (6 if flood else 1.2)), 44)
    y = 3
    for i in range(n_posts):
        if y >= cv.h - 2:
            break
        no = 1 + int(t * 4 + i) % 900
        name = "名無しさん" if rng.random() > 0.25 else "◆InternetAngel"
        meta = f"{no} ：{name}：24/03/17 ID:?????"
        cv.text(1, y, meta[: cv.w - 2], rgb(90, 90, 90), NICHAN_BG)
        y += 1
        if flood:
            bits = [NICHAN_SLANG[rng.randrange(len(NICHAN_SLANG))] for _ in range(4)]
            msg = " ".join(bits)
            if rng.random() < 0.4:
                msg += " " + KAOMOJI[rng.randrange(len(KAOMOJI))]
        else:
            msg = NICHAN_SLANG[rng.randrange(len(NICHAN_SLANG))]
            if rng.random() < 0.35:
                msg += " " + KAOMOJI[rng.randrange(len(KAOMOJI))]
        # trim by display width
        clipped = ""
        w = 0
        for ch in msg:
            cw = 2 if ord(ch) > 0x2E80 else 1
            if w + cw > cv.w - 5:
                break
            clipped += ch
            w += cw
        cv.text(3, y, clipped, rgb(0, 0, 0), NICHAN_BG)
        y += 1
        if flood and rng.random() < 0.45:
            for line in _mini_aa(rng):
                if y >= cv.h - 2 or not line:
                    break
                cv.text(4, y, line[: cv.w - 6], rgb(40, 40, 40), NICHAN_BG)
                y += 1
        y += 1


def _mini_aa(rng: random.Random) -> List[str]:
    choices = [
        [" ∧＿∧", "(　･ω･)", "－∪ー∪－－－", ""],
        ["　　∧＿∧", "　（｡･ω･｡)つ━☆・*。", "⊂　　 ノ 　　　・゜+.", "しーＪ　　　°。+ *´¨)", ""],
        ["　∧＿∧　　＋＋", "（｡･ω･｡）つ≡≡≡♡", ""],
        ["ξ・∀・） ｷﾀ――(ﾟ∀ﾟ)――!!", ""],
    ]
    return choices[rng.randrange(len(choices))]


def draw_win_dialog(cv: Canvas, title: str, body: List[str], t: float) -> None:
    w = min(cv.w - 4, max(36, max(display_width(s) for s in body + [title]) + 6))
    h = min(cv.h - 2, len(body) + 5)
    x = (cv.w - w) // 2
    y = (cv.h - h) // 2
    cv.win98(x, y, w, h, title)
    for i, line in enumerate(body):
        cv.text(x + 2, y + 2 + i, line[: w - 4], BLACK, rgb(192, 192, 192))
    blink = int(t * 4) % 2 == 0
    cv.text(x + w // 2 - 4, y + h - 2, "[ OK ]" if blink else "[  OK ]", BLACK, rgb(192, 192, 192))


def draw_sns_chrome(cv: Canvas, t: float, notif: Optional[str] = None) -> None:
    for x in range(cv.w):
        cv.put(x, 0, " ", WHITE, rgb(20, 20, 28))
    cv.text(1, 0, "✦ STREAM  ✦  DM  ✦  通知", PINK, rgb(20, 20, 28))
    cv.text(cv.w - 12, 0, "● LIVE", HELL_RED, rgb(20, 20, 28))
    if notif:
        bw = min(cv.w - 4, display_width(notif) + 4)
        bx = cv.w - bw - 1
        cv.rect(bx, 2, bw, 3, rgb(30, 30, 45), PINK)
        cv.text(bx + 2, 3, notif[: bw - 4], FOLLOW, rgb(30, 30, 45))


def draw_braille_field(cv: Canvas, t: float, energy: float, mode: str = "sea") -> None:
    """Pseudo-bitmap via braille."""
    dots = " ⠁⠂⠃⠄⠅⠆⠇⠈⠉⠊⠋⠌⠍⠎⠏⠐⠑⠒⠓⠔⠕⠖⠗⠘⠙⠚⠛⠜⠝⠞⠟⠠⠡⠢⠣⠤⠥⠦⠧⠨⠩⠪⠫⠬⠭⠮⠯⠰⠱⠲⠳⠴⠵⠶⠷⠸⠹⠺⠻⠼⠽⠾⠿"
    for y in range(1, cv.h - 2):
        for x in range(0, cv.w, 2):
            if mode == "sea":
                v = math.sin(x * 0.2 + t * 2 + y * 0.3) + math.sin(y * 0.15 - t)
            else:
                v = math.sin((x + y) * 0.1 + t * 3) * energy
            idx = int((v * 0.5 + 0.5) * (len(dots) - 1))
            ch = dots[max(0, min(len(dots) - 1, idx))]
            cv.put(x, y, ch, rainbow((x * 0.01 + t * 0.1) % 1.0, 0.7, 0.5 + 0.5 * energy), VOID)


def draw_matrix_rain(cv: Canvas, t: float, glyphs: Optional[Sequence[str]] = None) -> None:
    glyphs = glyphs or list("インターネットヤメロ愛憎いいね発狂毒電波ROMAGE†††01ｱｲｳｴｵ")
    rng = seed_for(0, 66)
    cols = cv.w // 2
    for c in range(cols):
        speed = 6 + (c * 7) % 11
        head = int(t * speed + c * 5) % (cv.h + 10)
        for k in range(8):
            y = head - k
            if 0 <= y < cv.h:
                ch = glyphs[(c + k + int(t * 10)) % len(glyphs)]
                fg = CRT_GREEN if k else WHITE
                cv.put(c * 2, y, ch, mul(fg, 1 - k * 0.1), VOID)


def draw_pc98_border(cv: Canvas, t: float) -> None:
    cols = [PC98_CYAN, PC98_YELLOW, HOT_PINK, CRT_GREEN]
    for x in range(cv.w):
        cv.put(x, 0, "═", cols[x % 4], VOID)
        cv.put(x, cv.h - 1, "═", cols[(x + int(t * 8)) % 4], VOID)
    for y in range(cv.h):
        cv.put(0, y, "║", cols[y % 4], VOID)
        cv.put(cv.w - 1, y, "║", cols[(y + 1) % 4], VOID)


def draw_pseudo3d_plane(cv: Canvas, t: float, energy: float) -> None:
    y0 = cv.h * 2 // 2
    yy = np.arange(y0, cv.h * 2)[:, None]
    xx = np.arange(cv.w)[None, :]
    depth = (yy - cv.h) / max(1, cv.h) + 0.05
    u = (xx - cv.w / 2) / (depth * 40 + 1) + t * 2
    v = (1.0 / depth) + t
    checker = (np.floor(u).astype(np.int32) ^ np.floor(v).astype(np.int32)) & 1
    h = (depth[:, 0] * 0 + (depth + t * 0.1)) % 1.0
    # solid hue by depth row
    hues = ((depth[:, 0] + t * 0.1) % 1.0)
    for i, hue in enumerate(hues):
        base = np.array(rainbow(float(hue), 0.8, 0.25 + 0.6 * energy), dtype=np.float32)
        scale = 0.5 + 0.5 * checker[i]
        cv.px[y0 + i] = np.clip(base * scale[:, None], 0, 255)


def draw_crack(cv: Canvas, t: float) -> None:
    rng = seed_for(int(t * 3), 101)
    cx, cy = cv.w // 2, cv.h
    for _ in range(14):
        angle = rng.random() * math.tau
        length = rng.randint(8, max(9, cv.w // 2))
        x1 = int(cx + math.cos(angle) * length)
        y1 = int(cy + math.sin(angle) * length * 0.8)
        _line_px(cv, cx, cy, x1, y1, WHITE)
        _line_px(cv, cx + 1, cy, x1, y1, HOT_PINK)


def draw_heartbeat(cv: Canvas, t: float, y: int) -> None:
    mid = cv.h * 2 // 2 if y < 0 else y
    for x in range(cv.w):
        phase = (x / cv.w + t * 0.4) % 1.0
        if 0.35 < phase < 0.45:
            amp = 12 * math.sin((phase - 0.35) / 0.1 * math.pi)
        elif 0.45 < phase < 0.55:
            amp = -6 * math.sin((phase - 0.45) / 0.1 * math.pi)
        else:
            amp = math.sin(phase * math.tau) * 1.5
        yy = int(mid - amp)
        cv.add_px(x, yy, HOT_PINK, 1.0)
        cv.add_px(x, yy + 1, mul(PINK, 0.5), 0.7)


def draw_status_bar(cv: Canvas, t: float, section: str, rms: float, flux: float) -> None:
    bar_y = cv.h - 1
    for x in range(cv.w):
        cv.put(x, bar_y, " ", WHITE, rgb(10, 8, 16))
    meter = int(rms * (cv.w // 3))
    for x in range(meter):
        cv.put(2 + x, bar_y, "█", rainbow(x * 0.05 + t * 0.2, 0.9, 0.9), rgb(10, 8, 16))
    mm = int(t // 60)
    ss = int(t % 60)
    cv.text(cv.w - 28, bar_y, f"{mm:02d}:{ss:02d} │ {section[:12]} │†", PC98_CYAN, rgb(10, 8, 16))
