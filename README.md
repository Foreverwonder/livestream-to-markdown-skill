# livestream-to-markdown-skill（开源通用版 / Open-Source Edition）

> **将数小时的多人直播回放、圆桌播客或分享会（视频 / 原始文稿）整理成「分角色、分要点、可核验」结构化 Markdown 的 AI Agent Skill ＋ Whisper 漏窗补转工具**
>
> *De-branded, generalized open-source AI Agent Skill & Whisper sliding-window gap recovery tool for turning multi-hour livestreams and podcasts into speaker-segmented, structured Markdown.*

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-green.svg)](tools/gapcheck.py)
[![Agent Skill](https://img.shields.io/badge/Agent%20Skill-SKILL.md-orange.svg)](SKILL.md)

本仓库是脱敏泛化后的**开源通用版（Open-Source Edition）**，移除了所有特定社群品牌、场次名称、个人路径与昵称，完整保留经过多场 3–5 小时真实直播验证的转录与整理工程方法论。

---

## 核心能力

- **长视频防漏全流程**：分 P 清点（防漏 P2）、纯视频轨 `.mp4` 检测、3 路错峰并行 Whisper 分段转录（防核显 `bad allocation`）
- **静音/门限漏窗自动检出与补转**（[`tools/gapcheck.py`](tools/gapcheck.py)）：自动扫描合并后 SRT 时间轴断口，定位被能量门限或幻觉过滤吞掉的 30s 窗口，支持 `--detect-only` 纯检出模式与 OpenVINO GPU 强制重转
- **无说话人标注（No Diarization）场景下的说话人分割**：先建「全场地图」，再依话语骨架（点名句 / 自报家门 / 答疑句式）切分角色与要点
- **口语原味保留 + 三维核查**：同音错字语境校正、Whisper 幻觉句清理、关键昵称/数字 ffmpeg 切片定点听音核验、实体一致性/漏段/事实核对
- **社媒单篇精简（<1 万字）方法论**：按优先级砍枝留干（保留原话与关键数字），避免无效拆篇或反复删 Markdown 符号

## 快速开始

### 1. 检测 SRT 漏转窗口（无 GPU 依赖）

```bash
python tools/gapcheck.py audio_16k.wav merged.srt --detect-only
```

### 2. 强制重转丢失窗口（需要 OpenVINO Whisper 环境）

```bash
python tools/gapcheck.py audio_16k.wav merged.srt --model /path/to/whisper-large-v3-openvino --lang zh
```

可选参数：`--keywords "term1,term2"`、`--win 30`、`--stride 27`、`--out ./gapcheck`。

### 3. 接入 AI Agent

将本仓库复制到 `~/.claude/skills/` 或 `~/.gemini/config/skills/`，AI 即可按 [SKILL.md](SKILL.md) 执行完整的分支 A（多人分享会/圆桌）或分支 B（单人讲座/播客）整理流程。

## 隐私与泛化说明

- 本开源版不包含任何真实直播视频、音频、社群名称、参与者昵称或本机绝对路径。
- `tools/gapcheck.py` 通过 `--model` 或 `WHISPER_MODEL_DIR` 环境变量读取模型路径，默认关键词表为空。

## English TL;DR

**`livestream-to-markdown-skill`** is a generalized AI Agent Skill for converting 2–6 hour multi-speaker livestreams, panels, and podcasts into accurate, speaker-segmented Markdown notes. It bundles `tools/gapcheck.py` to detect and recover silently dropped Whisper sliding-window gaps, plus battle-tested workflows for multi-part checks, parallel GPU-safe transcription, discourse-based speaker segmentation (no diarization needed), homophone cleanup, ffmpeg spot-checks, and <10k-char social-media compression.

**License**: MIT © 2026 Foreverwonder
