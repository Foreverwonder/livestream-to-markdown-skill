<p align="center">
  <img src="docs/banner.svg" width="100%" alt="livestream-to-markdown-skill banner"/>
</p>

# livestream-to-markdown-skill（开源通用版 / Open-Source Edition）

> **把 2–6 小时多人直播回放、圆桌播客或分享会（视频 / 原始文稿）整理成「分角色、分要点、可核验」结构化 Markdown 的 AI Agent Skill ＋ Whisper 漏窗补转工具**
>
> *De-branded, battle-tested AI Agent Skill & Whisper sliding-window gap recovery tool for turning multi-hour livestreams and podcasts into speaker-segmented, structured Markdown—without silently losing audio or flattening voices into AI essays.*

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-green.svg?style=flat-square)](tools/gapcheck.py)
[![Agent Skill](https://img.shields.io/badge/Agent%20Skill-SKILL.md-orange.svg?style=flat-square)](SKILL.md)
[![Edition](https://img.shields.io/badge/Edition-Open--Source%20Generic-teal.svg?style=flat-square)](#)

<p align="center">
  <img src="docs/preview.svg" width="100%" alt="livestream-to-markdown-skill gapcheck.py preview"/>
</p>

本仓库是彻底去品牌泛化后的**开源通用版（Open-Source Edition）**：移除了所有特定社群名、场次日期、参与者昵称与本机路径，完整保留经过多场 **3–5 小时真实直播**实测打磨出的防漏、分割、校对与压缩工程规范。

---

## 写给普通人、播客爱好者与社群整理者：把 5 小时录音变成人人爱读的干货

一场 **3～5 小时的多人直播连麦或圆桌播客**，重听要耗掉一整天；丢给普通转文字工具，吐出来的是四万字密密麻麻的流水账——**谁在说话分不清、后半场 P2 容易漏、轻声讲的话被偷偷吞掉、人名全是同音错字**。

这套方法让 AI 像一位**靠谱的速记员 ＋ 资深编辑**一样干活：先把所有分段清点清楚、用工具把被静音门限吞掉的碎片捞回来、按「主持人 / 每位分享者 / 答疑」逐人拆出要点，还能在不丢原话金句和关键数字的前提下，帮你压成一篇 **1 万字以内可直接发小红书或公众号**的精华笔记。

> **不懂代码怎么用？直接把这句话复制发给你的 AI 助手：**
>
> `请按照 https://github.com/Foreverwonder/livestream-to-markdown-skill 的流程，帮我把这份长直播/播客文字稿（或音视频）先建全场地图，再按说话人分要点整理成清晰的 Markdown 笔记，保留原话金句和关键数字，不要擅自改写成书面总结。`

---

## 为什么和普通「Whisper 一把梭 + 大模型总结」完全不一样？

| 常见翻车现场（普通脚本 / Prompt） | `livestream-to-markdown-skill`（本仓库的工程解法） |
| :--- | :--- |
| **漏掉整个 P2 后半场**（2 小时回放直接没处理） | **Step 0 强制分 P 清点**＋与元数据总时长核对，先盘清再开工 |
| **下载的 `.mp4` 是纯视频轨**，提取音频直接报错 | 提取前检查音视频流（分离式 `.m4a` 音轨识别） |
| **Whisper 能量门限静默吞掉轻声片段**（正文看不出来，一小时丢好几分钟） | 内置 **`tools/gapcheck.py`**：扫描合并后 SRT 时间轴断口，精确计算丢失窗口并支持 OpenVINO GPU 强制重转 |
| **多路并发抢爆核显显存 (`bad allocation`)**，第 0 段崩成 0 字节 | **3 路错峰启动 + 30s 流式落盘 + 断点续传 + 单段补跑** |
| **没有 speaker diarization**，把 30 位分享者搅成一锅粥 | **先建「全场地图」再动笔**，用话语骨架（点名句 / 自报家门 / 答疑句式）可靠切分角色 |
| **同音错字和幻觉句泛滥**，昵称全靠模型瞎猜 | 领域词汇白名单校对 + 静音幻觉句清理 + **ffmpeg 切片 15 秒定点重听核验** |
| **大模型改写成议论文**，丢掉原话与数字 | **三维事实核查**（实体一致 / 漏段边界 / 关键数字）+ **<1 万字社媒单篇精简法则**（不无效删符号、不拆篇） |

---

## 给 AI Agent 的能力说明书（For AI Agents）

- **什么时候调用本 Skill**：用户发来长视频/播客/多人分享会的 MP4 或原始文字稿，要求「转成逐人整理 Markdown」「检查有没有漏转片段」「把 2 万字整理稿压到 1 万字以内发小红书/图文」。
- **内置工具 `tools/gapcheck.py` 契约**：
  - 滑窗断口数学判据：对于默认 `win=30s / stride=27s`，SRT 中约 `24s` 断口 = 丢 **1 个窗口**，`51s` = 丢 **2 个**，`78s` = 丢 **3 个**。
  - 纯检测模式（无需 GPU / Whisper）：
    ```bash
    python tools/gapcheck.py audio_16k.wav merged.srt --detect-only
    ```
    真实运行输出示例：
    ```text
    Subtitle cues: 2 -> missed windows: 1 (0.5 min)
      gap#00: 00:00:27 -> 00:00:57
    ```
  - 强制补转模式（读取 `--model` 或 `WHISPER_MODEL_DIR`）：
    ```bash
    python tools/gapcheck.py audio_16k.wav merged.srt --model /path/to/whisper-large-v3-openvino --lang zh --keywords "关键人名,核心数字"
    ```
    产出 `gapcheck/gapXX_XXs.wav` 切片与 `gapcheck/gapcheck_report.txt`。
- **接入方式**：复制到 `~/.claude/skills/` 或 `~/.gemini/config/skills/`，按 [`SKILL.md`](SKILL.md) 的分支 A（多人圆桌/分享会）或分支 B（单人讲座/播客）自动执行。

---

## 流水线总览（Mermaid）

```mermaid
flowchart TD
  IN["Input: Video Parts (P1/P2/...) or Raw Transcript"] --> S0["Step 0: Part Inventory + Audio Stream Check"]
  S0 -->|"Has Video"| A1["A1: Staggered 3-Way Parallel Whisper\n(streaming + resume)"]
  A1 --> A2["A2: Merge SRT + tools/gapcheck.py\n(recover silent dropped windows)"]
  S0 -->|"Raw Transcript"| A3
  A2 --> A3["A3: Homophone Glossary + Hallucination Cleanup"]
  A3 --> A4["A4: Full-Session Map + Discourse Speaker Split"]
  A4 --> A5["A5: ffmpeg 15s Audio Spot-Check\n(names / key metrics)"]
  A5 --> A6["A6: 3-Dimension QA\n(consistency / omissions / facts)"]
  A6 --> A7["A7: Structured Per-Speaker Markdown"]
  A7 -->|"Optional"| A8["A8: <10k-Char Single-Post Social Export"]
```

---

## 社媒单篇精简（<1 万字）的 3 条硬结论

1. **先对齐字符口径**：口语字数常不含换行/空格/Markdown 符号，卡线发布请按最保守的「含换行空格总字符数」衡量。
2. **光删 `#` / `**` / `-` 最多只能省 ~5%**：原稿超过 1.5 万字时，绝不要在删符号上反复内耗。
3. **不要拆篇，直接按重要度砍枝留干**：删寒暄插曲、规则细节与重复解释；保留具体结果、洞见、原始金句与关键数字，**只删不改写**。

---

## 相关开源矩阵（Foreverwonder AI Agent Open-Source Suite）

| 仓库 | 解决的核心痛点 |
| :--- | :--- |
| [`liuyao-dualring-skills`](https://github.com/Foreverwonder/liuyao-dualring-skills) | 多流派六爻与四派合参 Agent 技能套件 ＋ 零依赖交互双环 SVG 看板 |
| [`bili-dl-oss`](https://github.com/Foreverwonder/bili-dl-oss) | Python 净室复刻 B 站视频与字幕下载 CLI ＋ `--audio-only`（可直接喂给本仓库） |
| [`ai-finance-digest-skill`](https://github.com/Foreverwonder/ai-finance-digest-skill) | 零 API Key 全球财经与 AI 要闻抓取、双语客观标注与卡片式 HTML 摘要 Skill |
| **`livestream-to-markdown-skill`**（本仓库） | 2–6 小时多人直播/播客转逐人结构化 Markdown Skill ＋ Whisper 漏窗补转工具 |
| [`style-distill-kit`](https://github.com/Foreverwonder/style-distill-kit) | 改稿对照风格蒸馏、L3 零编造槽位、可配置 Linter 与零泄漏 A/B 双盲评测框架 |
| [`akshare-quant-oss`](https://github.com/Foreverwonder/akshare-quant-oss) | AKShare A 股量化选股、回测、风控与模拟盘框架 ＋ Agent Skill |

---

## 隐私说明 & English TL;DR

本开源版不包含任何真实直播音视频、社群品牌、参与者昵称或本机路径；`tools/gapcheck.py` 默认关键词表为空，模型路径通过 `--model` 或 `WHISPER_MODEL_DIR` 传入。

**English TL;DR**: **`livestream-to-markdown-skill`** is a generalized, de-branded AI Agent Skill for converting 2–6 hour multi-speaker livestreams, panels, and podcasts into structured, speaker-segmented Markdown. It includes `tools/gapcheck.py` (`--detect-only` or OpenVINO Whisper re-transcription) to recover silently dropped sliding-window gaps, plus tested workflows for P1/P2 inventories, VRAM-safe parallel transcription, discourse-based speaker splitting without diarization, ffmpeg 15s spot-checks, 3-dimension factual QA, and <10k-char social compression.

**License**: MIT © 2026 Foreverwonder
