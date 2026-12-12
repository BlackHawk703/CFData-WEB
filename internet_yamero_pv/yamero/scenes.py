"""Per-lyric / per-section choreography for INTERNET YAMERO."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, List, Optional

from . import fx
from .audio_sync import LyricLine, beat_phase, on_beat
from .canvas import Canvas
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
    NIGHT,
    NUKUMORI,
    PC98_CYAN,
    PC98_YELLOW,
    PINK,
    POISON,
    SAIKOU,
    SNOW,
    VOID,
    WHITE,
    lerp,
    mood_color,
    mul,
    rainbow,
    rgb,
)


@dataclass
class FrameContext:
    t: float
    rms: float
    flux: float
    lyric: Optional[LyricLine]
    section: str
    local: float  # time since lyric start
    progress: float  # 0-1 within lyric


RenderFn = Callable[[Canvas, FrameContext], None]


def section_at(t: float) -> str:
    if t < 4.0:
        return "boot"
    if t < 22.58:
        return "angel"
    if t < 35.35:
        return "yamero"
    if t < 93.11:
        return "lonely"
    if t < 108.69:
        return "hell"
    if t < 145.27:
        return "hakkyo"
    if t < 176.99:
        return "warmth"
    if t < 200.33:
        return "saikou"
    if t < 233.50:
        return "nichan"
    return "sacred"


# --- section backgrounds -------------------------------------------------


def bg_boot(cv: Canvas, ctx: FrameContext) -> None:
    cv.fill_px(BLACK)
    lines = [
        "PC-9821 Network BIOS",
        "Memory Check ........... OK",
        "LOADING: DENPA.SYS",
        "MOUNT /dev/2chan",
        "INIT internet_angel.exe",
        "",
        "NEEDY GIRL OVERDOSE",
        "Aiobahn +81 feat. KOTOKO",
        "INTERNET YAMERO",
        "",
        "Press any key to overdose_",
    ]
    for i, line in enumerate(lines):
        if ctx.t * 3 > i:
            cv.text(4, 2 + i, line, CRT_GREEN if i < 5 else PINK, BLACK)
    fx.draw_scanlines(cv, ctx.t, 0.25)


def bg_angel(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_plasma(cv, ctx.t, max(0.35, ctx.rms), sat=0.75, speed=0.8)
    fx.draw_particles(cv, ctx.t, 40, [ANGEL, PINK, PC98_CYAN, WHITE], speed=0.6)
    fx.draw_angel(cv, ctx.t, ctx.rms)
    fx.draw_pc98_border(cv, ctx.t)
    fx.draw_account_swarm(cv, ctx.t, 12)


def bg_yamero(cv: Canvas, ctx: FrameContext) -> None:
    cv.fill_px(VOID)
    fx.draw_pseudo3d_plane(cv, ctx.t, ctx.rms)
    fx.draw_glitch_slices(cv, ctx.t, 0.7 + ctx.flux)
    if on_beat(ctx.t):
        cv.px = np_flash(cv.px, HOT_PINK, 0.35)
    fx.draw_noise(cv, ctx.t, 0.08 + ctx.flux * 0.15)


def bg_lonely(cv: Canvas, ctx: FrameContext) -> None:
    cv.fill_px(NIGHT)
    fx.draw_void_stars(cv, ctx.t, 100, MONITOR)
    fx.draw_waves(cv, ctx.t * 0.5, 0.25 + ctx.rms * 0.4, MONITOR, rgb(40, 30, 80))
    fx.draw_scanlines(cv, ctx.t, 0.2)
    # cold room window
    cv.rect(cv.w - 22, 2, 18, 8, rgb(15, 18, 35), MONITOR)
    cv.text(cv.w - 20, 3, "夜の窓", MONITOR, rgb(15, 18, 35))
    for i in range(4):
        cv.text(cv.w - 20, 5 + i, "・" * (3 + i % 2), mul(MONITOR, 0.4), rgb(15, 18, 35))


def bg_hell(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_tunnel(cv, ctx.t, 0.5 + ctx.rms * 0.5, hue_speed=0.5)
    fx.draw_spider_web(cv, ctx.t, ctx.rms)
    fx.draw_iine_rain(cv, ctx.t)
    fx.draw_glitch_slices(cv, ctx.t, ctx.flux)


def bg_hakkyo(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_plasma(cv, ctx.t, 0.7 + ctx.rms * 0.3, sat=1.0, speed=2.2)
    fx.draw_glitch_slices(cv, ctx.t, 0.9)
    fx.draw_noise(cv, ctx.t, 0.12)
    if on_beat(ctx.t, bpm=187.5, phase0=0.205):
        cv.px = np_flash(cv.px, WHITE, 0.25)
    fx.draw_particles(cv, ctx.t, 70, [ECSTASY, SAIKOU, HOT_PINK, MAGENTA], speed=2.5)


def bg_warmth(cv: Canvas, ctx: FrameContext) -> None:
    cv.fill_px(rgb(25, 18, 30))
    fx.draw_snow(cv, ctx.t, 70, poison=True)
    fx.draw_void_stars(cv, ctx.t, 40, SNOW)
    fx.draw_sns_chrome(cv, ctx.t)
    fx.draw_heartbeat(cv, ctx.t, cv.h)


def bg_saikou(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_plasma(cv, ctx.t, 0.85, sat=0.95, speed=1.8)
    fx.draw_braille_field(cv, ctx.t, ctx.rms, mode="sea")
    fx.draw_particles(cv, ctx.t, 90, [SAIKOU, PINK, FOLLOW, WHITE], speed=2.0)
    if on_beat(ctx.t):
        cv.px = np_flash(cv.px, SAIKOU, 0.2)


def bg_nichan(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_nichan_board(cv, ctx.t, ctx.rms, flood=True)


def bg_sacred(cv: Canvas, ctx: FrameContext) -> None:
    cv.fill_px(VOID)
    fx.draw_void_stars(cv, ctx.t, 120, MONITOR)
    # monitor glow gradient
    for y in range(cv.h * 2):
        for x in range(cv.w):
            d = math.hypot(x - cv.w / 2, y - cv.h * 0.7) / (cv.w * 0.6)
            g = max(0.0, 1.0 - d)
            cv.px[y, x] = lerp(VOID, MONITOR, g * (0.35 + 0.4 * ctx.rms))
    fx.draw_angel(cv, ctx.t, 0.4 + ctx.rms * 0.4)
    fx.draw_scanlines(cv, ctx.t, 0.12)


def np_flash(px, color, amount: float):
    import numpy as np

    return np.clip(px * (1 - amount) + np.array(color, dtype=np.float32) * amount, 0, 255)


SECTION_BG = {
    "boot": bg_boot,
    "angel": bg_angel,
    "yamero": bg_yamero,
    "lonely": bg_lonely,
    "hell": bg_hell,
    "hakkyo": bg_hakkyo,
    "warmth": bg_warmth,
    "saikou": bg_saikou,
    "nichan": bg_nichan,
    "sacred": bg_sacred,
}


# --- per-lyric overlays --------------------------------------------------


def lyric_key(text: str) -> str:
    return text[:18]


def overlay_default(cv: Canvas, ctx: FrameContext) -> None:
    if not ctx.lyric:
        return
    mood = {
        "angel": "angel",
        "yamero": "glitch",
        "lonely": "lonely",
        "hell": "hell",
        "hakkyo": "hakkyo",
        "warmth": "warm",
        "saikou": "saikou",
        "nichan": "2chan",
        "sacred": "sacred",
        "boot": "cute",
    }.get(ctx.section, "angel")
    fx.draw_lyric_banner(cv, ctx.lyric.text, ctx.t, ctx.local, ctx.rms, mood)


def ov_rainbow_lighting(cv: Canvas, ctx: FrameContext) -> None:
    # かわいい虹色の照明です ぶいっ
    for x in range(cv.w):
        c = rainbow((x / cv.w + ctx.t * 0.4) % 1.0, 0.9, 1.0)
        cv.put(x, 2, "▀", c, VOID)
        cv.put(x, 3, "█", c, c)
    cv.text(cv.w // 2, cv.h // 2 + 2, "ぶいっ ✦", WHITE, None)
    overlay_default(cv, ctx)


def ov_transparent_accounts(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_account_swarm(cv, ctx.t, 28)
    for i, h in enumerate(fx.HANDLES):
        x = int((math.sin(ctx.t + i) * 0.5 + 0.5) * (cv.w - 16))
        y = 4 + (i * 2) % max(1, cv.h - 8)
        cv.text(x, y, "░" * min(8, len(h)), mul(PC98_CYAN, 0.35))
    overlay_default(cv, ctx)


def ov_kuso_genjitsu(cv: Canvas, ctx: FrameContext) -> None:
    trash = ["クソ", "ゴミ", "カス", "キショ", "現実", "BLOCK", "MUTE", "既読無視"]
    rng = fx.seed_for(ctx.t, 5)
    for i in range(30):
        s = trash[i % len(trash)]
        cv.text(rng.randrange(max(1, cv.w - 6)), rng.randrange(1, cv.h - 2), s, HELL_RED if i % 2 else MAGENTA)
    overlay_default(cv, ctx)


def ov_secret(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_win_dialog(
        cv,
        "秘密です.txt",
        ["大人のみんなにはナイショだぞ", "", "（このウィンドウは記録されません）"],
        ctx.t,
    )
    overlay_default(cv, ctx)


def ov_sea_escape(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_waves(cv, ctx.t, 0.7, FOLLOW, PC98_CYAN)
    cv.merge_px_to_cells()
    cv.text(cv.w // 2, cv.h // 2 - 1, "SNS 抜け出し → 海へ", WHITE, None)
    overlay_default(cv, ctx)


def ov_yamero_smash(cv: Canvas, ctx: FrameContext) -> None:
    words = ["イ", "ン", "タ", "ー", "ネ", "ッ", "ト", "や", "・", "め", "・", "ろ", "～", "！"]
    # explode letters
    for i, ch in enumerate(words):
        ang = i / len(words) * math.tau + ctx.local * 2
        r = 4 + ctx.local * 18 + ctx.rms * 10
        x = int(cv.w / 2 + math.cos(ang) * r)
        y = int(cv.h / 2 + math.sin(ang) * r * 0.45)
        cv.put(x, y, ch, rainbow((i * 0.08 + ctx.t) % 1.0, 1.0, 1.0), VOID)
    fx.draw_big_chars(cv, "INTERNET YAMERO", ctx.t, ctx.rms, y=cv.h // 2, jitter=1.5)
    overlay_default(cv, ctx)


def ov_anata(cv: Canvas, ctx: FrameContext) -> None:
    # わかる真似をして…
    mirror = "アナタ"
    for i in range(5):
        y = 4 + i * 2
        scale = 1 + i * 0.15
        s = (" " * i) + mirror
        cv.text((cv.w - len(s) * 2) // 2, y, s, mul(MONITOR, 1 - i * 0.15), VOID)
    fx.draw_typewriter(cv, ctx.lyric.text if ctx.lyric else "", min(1, ctx.progress * 1.4), 4, cv.h - 4, PINK)
    overlay_default(cv, ctx)


def ov_kanashii(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_heartbeat(cv, ctx.t, cv.h)
    cv.merge_px_to_cells()
    q = ["なにが悲しいの", "なにが寂しいの", "聴こえてる？"]
    for i, line in enumerate(q):
        if ctx.local > i * 0.7:
            cv.text(6, 5 + i * 2, line, lerp(MONITOR, PINK, i / 3), VOID)
    overlay_default(cv, ctx)


def ov_loop(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_tunnel(cv, ctx.t * 0.7, 0.4 + ctx.rms * 0.4)
    cv.merge_px_to_cells()
    for i in range(8):
        cv.text(cv.w // 2 - 4, (int(ctx.t * 4) + i * 3) % (cv.h - 2), "ループ", rainbow(i * 0.1, 0.8, 0.8))
    overlay_default(cv, ctx)


def ov_tremble(cv: Canvas, ctx: FrameContext) -> None:
    shake = int(math.sin(ctx.t * 40) * (2 + ctx.rms * 3))
    if ctx.lyric:
        cv.text(cv.w // 2 + shake, cv.h // 2, ctx.lyric.text, SNOW, VOID)
    for _ in range(20):
        pass
    fx.draw_noise(cv, ctx.t, 0.05)
    overlay_default(cv, ctx)


def ov_fukou_fake(cv: Canvas, ctx: FrameContext) -> None:
    cv.rect(4, 4, cv.w - 8, cv.h - 8, rgb(20, 10, 20), PINK)
    cv.text(6, 5, "status: 不幸なフリ.exe", HOT_PINK, rgb(20, 10, 20))
    cv.text(6, 7, "happiness.dll  .... loaded", CRT_GREEN, rgb(20, 10, 20))
    cv.text(6, 8, "mask .................... ON", SAIKOU, rgb(20, 10, 20))
    bar = int(ctx.progress * (cv.w - 14))
    cv.text(6, 10, "[" + "█" * bar + "░" * max(0, cv.w - 14 - bar) + "]", PINK, rgb(20, 10, 20))
    overlay_default(cv, ctx)


def ov_hell_rapid(cv: Canvas, ctx: FrameContext) -> None:
    stamps = ["アンチ", "信者", "地獄", "冥府", "いいね", "偽善", "蜘蛛", "糸"]
    for i, s in enumerate(stamps):
        if ctx.lyric and s in ctx.lyric.text or ctx.local * 10 > i:
            x = 3 + (i * 9) % max(1, cv.w - 8)
            y = 3 + (i * 2) % max(1, cv.h - 5)
            cv.text(x, y, s, rainbow((i + ctx.t) % 1.0, 1.0, 1.0), VOID)
    overlay_default(cv, ctx)


def ov_yamerarenai(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_matrix_rain(cv, ctx.t, list("やめられないインターネット依存†愛憎"))
    overlay_default(cv, ctx)


def ov_hakkyo(cv: Canvas, ctx: FrameContext) -> None:
    for i in range(12):
        s = "発狂！" * (1 + i % 3)
        cv.text(
            int((math.sin(ctx.t * 8 + i) * 0.5 + 0.5) * (cv.w - 12)),
            2 + i % (cv.h - 3),
            s,
            rainbow((ctx.t * 3 + i * 0.05) % 1.0, 1.0, 1.0),
            VOID,
        )
    fx.draw_big_chars(cv, "発狂！", ctx.t, 1.0, jitter=2.0)
    overlay_default(cv, ctx)


def ov_ecstasy(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_particles(cv, ctx.t, 100, [ECSTASY, HOT_PINK, SAIKOU], 3.0)
    cv.merge_px_to_cells()
    overlay_default(cv, ctx)


def ov_myslee(cv: Canvas, ctx: FrameContext) -> None:
    # melting pills
    for i in range(8):
        x = 6 + i * (cv.w // 9)
        melt = int(ctx.local * 6 + i)
        cv.text(x, 4, "💊", FOLLOW)
        for m in range(melt):
            if 5 + m < cv.h - 2:
                cv.put(x, 5 + m, "░", mul(FOLLOW, 1 - m * 0.1), VOID)
    overlay_default(cv, ctx)


def ov_screen_glow(cv: Canvas, ctx: FrameContext) -> None:
    for y in range(cv.h * 2):
        for x in range(cv.w):
            g = abs(math.sin(x * 0.05 + ctx.t * 4)) * abs(math.cos(y * 0.08))
            cv.px[y, x] = lerp(VOID, MONITOR, g * (0.4 + ctx.rms))
    cv.merge_px_to_cells()
    overlay_default(cv, ctx)


def ov_anxiety(cv: Canvas, ctx: FrameContext) -> None:
    msgs = ["不安", "不安", "不安", "止まらない", "WARNING", "心拍↑", "通知(99+)"]
    rng = fx.seed_for(ctx.t * 5, 9)
    for i in range(40):
        cv.text(rng.randrange(max(1, cv.w - 8)), rng.randrange(1, cv.h - 2), msgs[i % len(msgs)], HELL_RED)
    overlay_default(cv, ctx)


def ov_death_life(cv: Canvas, ctx: FrameContext) -> None:
    left = "誰か殺してくれ"
    right = "イヤだ死にたくない"
    cv.text(4, cv.h // 2 - 1, left, HELL_RED, VOID)
    cv.text(cv.w - 4, cv.h // 2 + 1, right, FOLLOW, VOID)
    cv.text(cv.w // 2, cv.h // 2, "†", WHITE, VOID)
    overlay_default(cv, ctx)


def ov_no_morning(cv: Canvas, ctx: FrameContext) -> None:
    # blinds / morning rejected
    for y in range(cv.h * 2):
        stripe = (y // 3 + int(ctx.t * 2)) % 2
        col = rgb(255, 220, 160) if stripe else VOID
        cv.px[y, :] = lerp(VOID, col, 0.15 if stripe else 0.0)
    cv.merge_px_to_cells()
    cv.text(cv.w // 2, cv.h // 2, "朝は見たくないの", PINK, VOID)
    overlay_default(cv, ctx)


def ov_head_crack(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_crack(cv, ctx.t)
    cv.merge_px_to_cells()
    fx.draw_big_chars(cv, "ムリだ！死ぬ！", ctx.t, 1.0, y=cv.h // 2 - 1, jitter=2.0)
    fx.draw_big_chars(cv, "頭が割れてく！", ctx.t, 1.0, y=cv.h // 2 + 1, jitter=2.0)
    overlay_default(cv, ctx)


def ov_otaku_walk(cv: Canvas, ctx: FrameContext) -> None:
    path = "オタクと歩むカオス"
    for i, ch in enumerate(path):
        x = 4 + i * 2 + int(math.sin(ctx.t * 2 + i) * 1)
        y = cv.h // 2 + int(math.sin(ctx.t + i * 0.4) * 2)
        cv.put(x, y, ch, rainbow(i * 0.08 + ctx.t * 0.1, 0.8, 0.9), VOID)
    overlay_default(cv, ctx)


def ov_poison_snow(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_snow(cv, ctx.t, 120, poison=True)
    cv.merge_px_to_cells()
    cv.text(cv.w // 2, 4, "毒電波", POISON, VOID)
    overlay_default(cv, ctx)


def ov_counseling(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_win_dialog(
        cv,
        "カウンセリング - Microsoft Doctor",
        [
            "先生：「ネットをやめろ」",
            "",
            "あなた：……",
            "胸が苦しい.gif を再生中",
        ],
        ctx.t,
    )
    overlay_default(cv, ctx)


def ov_first_follow(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_sns_chrome(cv, ctx.t, notif="＠??? がフォローしました")
    cv.rect(cv.w // 2 - 18, cv.h // 2 - 3, 36, 7, rgb(28, 24, 40), FOLLOW)
    cv.text(cv.w // 2, cv.h // 2 - 1, "初めてフォローされた日", NUKUMORI, rgb(28, 24, 40))
    cv.text(cv.w // 2, cv.h // 2 + 1, "ヌクモリティ +1", FOLLOW, rgb(28, 24, 40))
    overlay_default(cv, ctx)


def ov_saikou(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_big_chars(cv, "インターネット最高！", ctx.t, 1.0, jitter=1.2, color=SAIKOU)
    for i in range(20):
        cv.text(
            int(math.sin(ctx.t * 5 + i) * cv.w / 2 + cv.w / 2),
            int(math.cos(ctx.t * 3 + i) * cv.h / 3 + cv.h / 2),
            "★",
            rainbow(i * 0.05 + ctx.t, 1.0, 1.0),
        )
    overlay_default(cv, ctx)


def ov_net_boy(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_braille_field(cv, ctx.t, 0.8, "sea")
    cv.text(cv.w // 2, cv.h // 2, "インターネット・ボーイ", FOLLOW, VOID)
    overlay_default(cv, ctx)


def ov_net_girl(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_angel(cv, ctx.t, 0.8)
    cv.text(cv.w // 2, cv.h - 5, "インターネット・ガール きっと", PINK, VOID)
    overlay_default(cv, ctx)


def ov_nichan_line(cv: Canvas, ctx: FrameContext) -> None:
    # lyric already on board background; stamp current line hard
    if ctx.lyric:
        cv.rect(2, cv.h - 5, cv.w - 4, 3, rgb(255, 255, 200), HELL_RED)
        cv.text(4, cv.h - 4, ctx.lyric.text[: cv.w - 8], BLACK, rgb(255, 255, 200))


def ov_sacred_final(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_angel(cv, ctx.t, 0.6)
    lines = [
        "青白いモニター越しの光を通し",
        "オタクの孤独を癒やして回る",
        "わたしはインターネットの天使なのだ",
    ]
    for i, line in enumerate(lines):
        if ctx.t >= [233.5, 236.19, 238.48][i]:
            cv.text(cv.w // 2, cv.h // 2 + 4 + i, line, ANGEL, VOID)
    overlay_default(cv, ctx)


def ov_organic_lamp(cv: Canvas, ctx: FrameContext) -> None:
    # 仮定された有機交流電燈の — Miyazawa Kenji × denpa
    cx, cy = cv.w // 2, cv.h // 2
    for r in range(1, 14):
        col = rainbow((r * 0.05 + ctx.t * 0.2) % 1.0, 0.6, 0.9 - r * 0.05)
        for a in range(0, 360, 12):
            import math as _m

            x = int(cx + _m.cos(a * _m.pi / 180 + ctx.t) * r * 1.6)
            y = int(cy + _m.sin(a * _m.pi / 180 + ctx.t) * r * 0.7)
            cv.put(x, y, "・" if r > 8 else "●", col, VOID)
    cv.text(cv.w // 2, 2, "有機交流電燈", ANGEL, VOID)
    overlay_default(cv, ctx)


def ov_angel_phenomenon(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_angel(cv, ctx.t, ctx.rms)
    cv.text(cv.w // 2, 3, "現象：インターネット・エンジェル", PINK, VOID)
    for i, s in enumerate(["仮定", "複合体", "慈愛", "透明"]):
        cv.text(3 + i * (cv.w // 5), cv.h - 6, s, rainbow(i * 0.2 + ctx.t * 0.1, 0.8, 0.9))
    overlay_default(cv, ctx)


def ov_jiai(cv: Canvas, ctx: FrameContext) -> None:
    wings = "✧･ﾟ: *✧･ﾟ:* 慈愛の天使 *:･ﾟ✧*:･ﾟ✧"
    cv.text(cv.w // 2, cv.h // 2 - 2, wings[: cv.w - 4], ANGEL, VOID)
    fx.draw_particles(cv, ctx.t, 50, [ANGEL, PINK, WHITE], 0.8)
    cv.merge_px_to_cells()
    overlay_default(cv, ctx)


def ov_daijoubu(cv: Canvas, ctx: FrameContext) -> None:
    msg = "大丈夫もうなにも怖くないから"
    for i in range(6):
        cv.text(4 + i, 4 + i, msg, mul(MONITOR, 1 - i * 0.12), VOID)
    overlay_default(cv, ctx)


def ov_seeno(cv: Canvas, ctx: FrameContext) -> None:
    cv.text(cv.w // 2, cv.h // 2 - 2, "せーのっ", WHITE, VOID)
    bar = int(min(1.0, ctx.progress * 1.2) * (cv.w - 10))
    cv.text(5, cv.h // 2, "【" + "■" * bar + "】", SAIKOU, VOID)
    overlay_default(cv, ctx)


def ov_hotobashiru(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_particles(cv, ctx.t, 120, [ECSTASY, SAIKOU, HOT_PINK, WHITE], 4.0)
    cv.merge_px_to_cells()
    fx.draw_big_chars(cv, "ほとばしる", ctx.t, 1.0, jitter=1.0)
    overlay_default(cv, ctx)


def ov_sweet_dream(cv: Canvas, ctx: FrameContext) -> None:
    for y in range(cv.h * 2):
        cv.px[y] = lerp(rgb(40, 30, 80), FOLLOW, (math.sin(y * 0.1 + ctx.t) + 1) * 0.25)
    cv.merge_px_to_cells()
    cv.text(cv.w // 2, cv.h // 2, "甘い夢をみせてマイスリー", FOLLOW, VOID)
    overlay_default(cv, ctx)


def ov_fingertips(cv: Canvas, ctx: FrameContext) -> None:
    # touch UI ripples
    for k in range(5):
        r = int(ctx.local * 20 + k * 4)
        for a in range(0, 360, 20):
            x = int(cv.w / 2 + math.cos(a * math.pi / 180) * r * 0.5)
            y = int(cv.h / 2 + math.sin(a * math.pi / 180) * r * 0.25)
            cv.put(x, y, "·", PINK, VOID)
    overlay_default(cv, ctx)


def ov_kanashimi_scatter(cv: Canvas, ctx: FrameContext) -> None:
    glyphs = list("悲しみ舞い散る†涙･ﾟ")
    rng = fx.seed_for(ctx.t * 3, 17)
    for i in range(50):
        cv.put(rng.randrange(cv.w), rng.randrange(cv.h), glyphs[i % len(glyphs)], MONITOR if i % 2 else PINK)
    overlay_default(cv, ctx)


def ov_dark_game(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_matrix_rain(cv, ctx.t, list("GAME OVER CONTINUE?インターネット闇"))
    cv.text(cv.w // 2, cv.h // 2, "インターネット・ゲーム", MAGENTA, VOID)
    overlay_default(cv, ctx)


def ov_smile_beside(cv: Canvas, ctx: FrameContext) -> None:
    cv.text(cv.w // 2 - 10, cv.h // 2, "アナタ", FOLLOW, VOID)
    cv.text(cv.w // 2 + 4, cv.h // 2, "(´▽｀)", PINK, VOID)
    cv.text(cv.w // 2, cv.h // 2 + 2, "のとなり微笑む", ANGEL, VOID)
    overlay_default(cv, ctx)


def ov_realtime_break(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_glitch_slices(cv, ctx.t, 1.0)
    cv.merge_px_to_cells()
    cv.text(cv.w // 2, cv.h // 2, "リアルが壊れてもココが良い", HOT_PINK, VOID)
    overlay_default(cv, ctx)


def ov_unique_sight(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_pc98_border(cv, ctx.t)
    cv.text(cv.w // 2, cv.h // 2, "ここにしかない光景", PC98_YELLOW, VOID)
    overlay_default(cv, ctx)


def ov_scary_net(cv: Canvas, ctx: FrameContext) -> None:
    fx.draw_noise(cv, ctx.t, 0.2)
    fx.draw_glitch_slices(cv, ctx.t, 0.8)
    cv.merge_px_to_cells()
    overlay_default(cv, ctx)


LYRIC_OVERLAYS = {
    "インターネット・エンジェルという現象は": ov_angel_phenomenon,
    "仮定された有機交流電燈の": ov_organic_lamp,
    "かわいい虹色の照明です": ov_rainbow_lighting,
    "あらゆる透明なアカウント": ov_transparent_accounts,
    "このクソゴミカスキショ": ov_kuso_genjitsu,
    "忘れさせてあげる": ov_jiai,
    "大人のみんなにはナイショ": ov_secret,
    "大丈夫もうなにも怖くないから": ov_daijoubu,
    "こんなSNS抜けだして": ov_sea_escape,
    "インターネットや・め・ろ": ov_yamero_smash,
    "わかる真似をして": ov_anata,
    "なにが悲しいの": ov_kanashii,
    "人が恋しくて": ov_loop,
    "夜が好きなのに": ov_tremble,
    "ほんとうは幸せを知っている": ov_fukou_fake,
    "不幸なフリやめられない": ov_fukou_fake,
    "アンチに負けず": ov_hell_rapid,
    "どんなに努力を重ねても": ov_hell_rapid,
    "一寸先は地獄行き": ov_hell_rapid,
    "いやもうすでに冥府魔道": ov_hell_rapid,
    "地獄の沙汰もいいね次第": ov_hell_rapid,
    "偽善者トラップ蜘蛛の糸": ov_hell_rapid,
    "こんなに苦しい筈なのに": ov_hell_rapid,
    "インターネットがやめられない": ov_yamerarenai,
    "発狂！": ov_hakkyo,
    "かけめぐるエクスタシー": ov_ecstasy,
    "融けるマイスリー": ov_myslee,
    "画面光りだすの": ov_screen_glow,
    "不安止まらないよ": ov_anxiety,
    "誰か殺してくれ": ov_death_life,
    "イヤだ死にたくない": ov_death_life,
    "朝は見たくないの": ov_no_morning,
    "ムリだ！死ぬ！頭が割れてく": ov_head_crack,
    "それでもわたしはこのカオス": ov_otaku_walk,
    "ここにしかない光景を": ov_unique_sight,
    "あんなにおそろしい乱れた": ov_scary_net,
    "この雪みたいに美しい毒電波": ov_poison_snow,
    "カウンセリングを受けたの": ov_counseling,
    "先生から「ネットをやめろ」": ov_counseling,
    "もうおまえらと会えない": ov_counseling,
    "リアルが壊れてもココが良い": ov_realtime_break,
    "初めてフォローされた日": ov_first_follow,
    "こんなわたしを見て・承認": ov_first_follow,
    "もう細かいことはどうでもいい": ov_seeno,
    "インターネット最高！": ov_saikou,
    "ほとばしるエクスタシー": ov_hotobashiru,
    "甘い夢をみせてマイスリー": ov_sweet_dream,
    "指先で感じる": ov_fingertips,
    "泳ぐ電子の海 インターネット・ボーイ": ov_net_boy,
    "悲しみ舞い散る": ov_kanashimi_scatter,
    "暗い闇の中インターネット・ゲーム": ov_dark_game,
    "アナタのとなり微笑む": ov_smile_beside,
    "忘れないでいてねインターネット・ガール": ov_net_girl,
    "キボンヌ！": ov_nichan_line,
    "漏れ！": ov_nichan_line,
    "ぽまいら！": ov_nichan_line,
    "フヒヒ！": ov_nichan_line,
    "無理ぽ！": ov_nichan_line,
    "日本語でおｋ！": ov_nichan_line,
    "青白いモニター越しの光を通し": ov_sacred_final,
    "オタクの孤独を癒やして回る": ov_sacred_final,
    "わたしはインターネットの天使なのだ": ov_sacred_final,
}


def pick_overlay(text: str) -> RenderFn:
    for key, fn in LYRIC_OVERLAYS.items():
        if text.startswith(key) or key in text:
            return fn
    return overlay_default


def render_frame(cv: Canvas, ctx: FrameContext) -> None:
    cv.use_px = True
    bg = SECTION_BG.get(ctx.section, bg_angel)
    if ctx.section == "nichan":
        bg(cv, ctx)
        # nichan draws cells directly
    else:
        bg(cv, ctx)
        cv.merge_px_to_cells()

    if ctx.lyric:
        pick_overlay(ctx.lyric.text)(cv, ctx)
    elif ctx.section == "boot":
        pass
    else:
        overlay_default(cv, ctx)

    if ctx.section != "nichan":
        fx.draw_status_bar(cv, ctx.t, ctx.section, ctx.rms, ctx.flux)
    # title watermark
    if ctx.section in ("angel", "sacred"):
        cv.text(2, 1, "† INTERNET YAMERO †", mul(PINK, 0.7), None)
