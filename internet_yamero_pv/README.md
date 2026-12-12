# INTERNET YAMERO — Console PV

纯终端 TrueColor 演出的《INTERNET YAMERO》（NEEDY GIRL OVERDOSE / Aiobahn +81 feat. KOTOKO）PV。

电波 × 地雷 × 匿名版 × PC-98 × Win98 × demoscene：按歌词语义与音频能量逐句换视觉机制，而不是固定频谱/波形。

## 运行

```bash
cd internet_yamero_pv
pip install -r requirements.txt
# 放入音频（或沿用已提取的 media/INTERNET_YAMERO.flac）
python3 run.py
```

```bash
python3 run.py --start 108          # 从「発狂」附近开始
python3 run.py --record /tmp/out.mp4 --preview 20
python3 run.py --record /tmp/full.mp4   # 全曲离线渲染
```

需要：Python 3.10+、FFmpeg/ffplay、支持 ANSI TrueColor 的终端（推荐宽 ≥ 100）。

## 结构感知

| 时间 | 段落 | 情绪 / 视觉 |
|------|------|-------------|
| 0:00 | boot | PC-98 BIOS / 过载启动 |
| 0:04 | angel | 虹色有機電燈、透明账号、慈爱天使 |
| 0:22 | yamero | 伪 3D 地面 + 大字崩坏 |
| 0:35 | lonely | 夜窗、心跳、ループ隧道 |
| 1:33 | hell | 蜘蛛丝 / いいね雨 / 地狱加速 |
| 1:48 | hakkyo | 発狂 plasma、药片融化、头裂 |
| 2:25 | warmth | 毒雪、诊疗对话框、初次 follow |
| 2:56 | saikou | 最高！电子海、Boy/Girl |
| 3:20 | nichan | 2ch 实况板 + 黑话洪水 |
| 3:53 | sacred | 青白监视器光、互联网的天使 |

音频分析：`media/analysis.npz`（RMS / onset flux @50Hz；主拍约 93.75 BPM，双速脉冲 187.5）。

## 文件

- `run.py` — 现场播放 / 离线录制入口
- `yamero/scenes.py` — 分段背景 + 逐句 overlay
- `yamero/fx.py` — plasma / glitch / AA / 2ch / Win98 / braille…
- `media/INTERNET_YAMERO.lrc` — 同步歌词
