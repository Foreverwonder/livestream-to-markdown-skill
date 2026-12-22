---
name: livestream-to-markdown
description: Generic AI Agent Skill for converting multi-hour livestream/podcast/panel replays (video files or raw transcripts) into clean, speaker-segmented, structured Markdown documents, plus compact single-post social media exports and Whisper sliding-window gap recovery.
---

# livestream-to-markdown

A generalized, battle-tested pipeline for turning 2–6 hour livestream replays, panel discussions, community sharing sessions, or podcasts into high-accuracy, speaker-segmented Markdown documents—without dropping half the video, losing speakers, or rewriting speakers' authentic voices into generic AI essays.

## Step 0: Identify Input & Session Type (Always First)

1. **Inventory ALL parts (P1 / P2 / P3)**: Long replays are frequently split into multiple video parts. Verify total runtime matches metadata before touching anything—processing only P1 silently drops the second half.
2. **Check audio tracks before extraction**: Some downloaded `.mp4` parts contain video only, with audio stored in a sibling `.m4a`. Inspect streams (`ffprobe` or `ls`) before calling audio extraction.
3. **Classify session format**:
   - **Branch A (Multi-speaker / panel / sharing session)**: host + rotating speakers + Q&A → produce per-speaker structured Markdown.
   - **Branch B (Single-host lecture / monologue)**: single speaker → timestamp-anchored oral proofreading + optional HTML reader.
   - **Transcript already exists?** Skip transcription entirely and jump straight to Step A3.

## Branch A: Multi-Speaker Replay Pipeline

### A1. Parallel Segmented Transcription (Videos > 30 min)

Do not transcribe a 4–5 hour replay single-threaded. Split into ~30–40 min WAV segments (16kHz, mono, 16-bit PCM) and run 2–3 concurrent Whisper workers:

- **Stagger worker startup** (e.g., 10–15 s apart) to avoid GPU/iGPU shared-memory allocation spikes (`bad allocation`) crashing segment 0.
- **Require streaming flush & resume**: write each 30 s window immediately so crashes never discard prior work.
- **Verify outputs per segment** before re-running the whole batch—often only 1 segment failed and needs a solo retry.
- On Windows PowerShell / Git Bash, pass native drive-letter paths (e.g. `D:/work/seg00.wav`) to `ffmpeg.exe`, not MSYS paths (`/d/...`).

### A2. Merge & Run Gap Recovery (`tools/gapcheck.py`)

Sliding-window Whisper scripts silently drop whole windows due to energy/VAD gating or empty/filtered outputs. Check the merged SRT timeline:

```bash
# Step 1: fast gap scan (no GPU model needed)
python tools/gapcheck.py audio_16k.wav merged.srt --detect-only

# Step 2: force-retranscribe dropped windows with OpenVINO Whisper
python tools/gapcheck.py audio_16k.wav merged.srt --model /path/to/whisper-openvino --lang zh
```

Review `gapcheck/gapcheck_report.txt` and patch any real missed lines back into the transcript before structuring.

### A3. Homophone Proofreading & Hallucination Cleanup

1. **Build a domain glossary / homophone map** first (project names, acronyms, recurring terms) and review matches in context rather than blindly replacing everything.
2. **Delete known Whisper silence hallucinations** triggered by BGM or noise at 30 s window boundaries (e.g., repeated laughter loops or boilerplate video-outro phrases).
3. **Preserve authentic oral wording**—fix transcription errors, do not rewrite spoken ideas into stiff written prose.

### A4. Full-Session Map & Speaker Segmentation (No Diarization Required)

1. **Read through once to build a "Session Map"** before writing any section: host transitions, ordered speaker list, Q&A boundaries, and topic shifts. Writing sequentially on the first pass breaks consistency by the second half.
2. **Segment by discourse skeleton rather than raw timestamps**:
   - Host cue phrases ("next up", "welcome X", "who's ready?") → strongest source of speaker names/handles.
   - Self-introduction cues ("hi everyone", "I've been working on...") → start of speaker block.
   - Q&A cues (question → follow-up advice) → separate host/mentor response inside the block.
3. **Use structured bullets inside every speaker section** (Goal / Process / Key Takeaway / Blocker / Response) so details never get flattened into vague summaries.

### A5. Audio Spot-Check for Uncertain Names & Numbers

When a speaker handle, brand name, or key number looks suspicious in text, cut a 10–15 s audio snippet around that exact timestamp with `ffmpeg` and re-listen / re-transcribe with higher precision:

```bash
ffmpeg -ss 01:12:40 -t 15 -i audio_16k.wav -c copy spot_check.wav
```

For pure homophones that sound identical even on re-listen, pick the natural wording or ask the user to confirm before final export.

### A6. Multi-Round QA (Optional for High-Stakes Transcripts)

Run parallel reviewer passes across **three dimensions beyond typos**:
1. **Homophone & entity consistency** (same person spelled the same way everywhere, using a domain allowlist to avoid false positives).
2. **Omission / boundary check** (compare section coverage against the raw transcript timeline and confirm no P2/Q&A segments were dropped).
3. **Factual fidelity check** (verify numbers, percentages, and timelines match what speakers actually said).

### A7. Markdown Output Template

```markdown
# <Event / Session Title> (<YYYY-MM-DD>) — Structured Notes

> Input: <duration / parts> | Speakers: <count> | Proofread notes: <summary>

## Session Overview & Highlights
- ...

## Per-Speaker Breakdown

### 1. <Speaker Name / Handle> (`HH:MM`)
- **Context / Goal**: ...
- **Actions / Process**: ...
- **Result / Key Numbers**: ...
- **Takeaway / Q&A**: ...

## Recurring Themes & Memorable Quotes
- "..."
```

### A8. Compact Single-Post Social Export (<10,000 Chars)

When publishing long notes to platforms with a hard 10,000-character limit (e.g., Xiaohongshu / social notes):
- **Confirm counting method**: visible characters vs. total characters including spaces/newlines (when close to the limit, optimize against the stricter total-character count).
- **Stripping Markdown formatting saves only ~5%**: if the draft is >15k chars, formatting removal alone will never reach 10k.
- **Compress into one post by priority instead of splitting** (splitting often hurts engagement): cut filler banter, admin details, duplicate explanations, and raw timestamps; preserve concrete outcomes, core insights, frameworks, exact memorable quotes, and key numbers.

## Branch B: Single-Host Lecture / Podcast Pipeline

1. Anchor transcript lines to timestamps (`[HH:MM:SS]`).
2. Deduplicate overlapping 3 s window edges from sliding-window segmentation.
3. Run chunked oral proofreading (preserve first-person tone, remove filler stutters only).
4. Merge into structured sections with clear headings and export Markdown (plus optional standalone HTML reader).
