<div align="center">

# Code-Lyric Cinema

**60fps 3D Cinema Macro VS Code Lyric Video Studio — usable as an AI Coding Agent Skill or a standalone Python CLI.**

[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-38bdf8?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![60fps BT.709](https://img.shields.io/badge/Output-1080×1920%2060fps%20BT.709-4ade80?style=flat-square)](#ultra-sharp-rendering-pipeline)
[![8 IDE Themes](https://img.shields.io/badge/IDE%20Themes-8%20Presets-c084fc?style=flat-square)](#8-swappable-ide-themes)
[![License: MIT](https://img.shields.io/badge/License-MIT-94a3b8?style=flat-square)](./LICENSE)

Turn any song clip into a **true 60fps, 2× Retina supersampled 3D VS Code motion-graphics lyric video** (9:16 TikTok / Reels / Shorts, 16:9 YouTube, or 1:1) complete with synced TypeScript lyrics, 240Hz Cinema-Center camera choreography, bass-kick adaptive lighting, procedural stereo SFX, and a wide 3D `git push` finale.

</div>

---

## Visual Showcase

<table>
  <tr>
    <td align="center"><img src="./docs/screenshots/01_ts_error.jpg" width="180" alt="TS2322 Error to Fix" /><br/><sub><b>TS2322 Error → Auto-Fix</b></sub></td>
    <td align="center"><img src="./docs/screenshots/02_git_diff.jpg" width="180" alt="Git Diff Rewrite" /><br/><sub><b>Git Diff Strike → Rewrite</b></sub></td>
    <td align="center"><img src="./docs/screenshots/03_find_replace.jpg" width="180" alt="Find and Replace 3D" /><br/><sub><b>3D Find &amp; Replace</b></sub></td>
    <td align="center"><img src="./docs/screenshots/04_3d_lift.jpg" width="180" alt="In-Editor 3D Lift" /><br/><sub><b>In-Editor 3D Lift + Whoosh</b></sub></td>
    <td align="center"><img src="./docs/screenshots/05_outro_git_push.jpg" width="180" alt="Wide 3D Git Push Outro" /><br/><sub><b>Wide 3D <code>git push</code> Outro</b></sub></td>
  </tr>
</table>

---

## Key Features

- **240Hz Cinema-Center 3D Camera Rig:** Critically-damped spring rig with Predictive Lookahead and virtual editor scrolling — zero harsh right-to-left carriage-return snaps, automatic zoom pull-back on diagnostic pills, and shallow f/1.4 depth-of-field bokeh.
- **Music-Adaptive Beat & Bass FX (`extract_beats.py`):** Computes 100Hz Parseval sub-bass band energy and per-beat kick scores (`0..1`) so acoustic ballads get warm vocal-RMS breathing (`breathe`), dreamy tracks get optical lens sweeps (`shimmer`), and pop/hipdut/EDM drops get crisp kick-gated `"dug"` micro-pulses (`subtle` / `medium`) strictly on real drum hits.
- **10 Song-Matched Cinematic IDE Events + Procedural Stereo SFX (`sfx_mixer.py`):**
  | Event | Effect & Sound Design |
  | :--- | :--- |
  | **`line.lift`** | Actual `.code-row` elevates in 3D off the editor with letter-by-letter `...` typing, then snaps back with a stereo cinema *whoosh* |
  | **`visual_sequence`** | Full-bleed blurred artwork backdrops behind frosted-glass VS Code + per-element organic stereo foley (`wind_earth`, `ocean_wave`, `sky_shimmer`, `rain`, `fire`, `thunder`) |
  | **`line.errText`** | Authentic red squiggle + `TS2322` diagnostic pill that self-corrects cleanly on the beat |
  | **`line.diff`** | Git Diff red strikethrough (`− git diff`) transitioning into a green rewrite |
  | **`line.suggest`** | Floating VS Code IntelliSense autocomplete popup with auto-framed camera |
  | **`find_replace` + `line.select`** | 3D Find & Replace card anchored directly above the active code row + blue text selection |
  | **`tab_switch`** | Switches active editor tab, sidebar item, breadcrumb, titlebar, and finale `git add <file>` |
  | **`terminal_burst`** | 3D camera glides down into `>_ TERMINAL` for live build/drop logs, then clears before outro |
  | **`glitch_cut`** | Brief RGB chromatic split + micro-jitter + cinema sub-thud on heavy drops |
  | **`keyclick_sfx`** | Subtle ASMR PBT mechanical keyboard *thock* automatically gated to quiet intro/verse bars (`quiet_only`) |
- **Ultra-Sharp Rendering Pipeline (`render_cinema.py`):**
  - Captures frames internally at **`2×` Retina Supersampling (`2160×3840`)** in **lossless PNG** across parallel Playwright Chromium workers (`--workers 0`).
  - Downscales cleanly via **FFmpeg Lanczos** into TikTok/Reels-native **`1080×1920 @ 60fps`**, **H.264 High@L4.2 (`CRF 15`)**, **BT.709 TV-range (`yuv420p`)**, `+faststart`, with Stereo AAC `48kHz / 256kbps` audio mixed with procedural stereo SFX.

---

## 8 Swappable IDE Themes & 6 Dynamic Moods

Switch the entire VS Code window chrome, borders, terminal, and syntax palette with `--theme <name>` or `motion.theme`:

| Theme | Aesthetic |
| :--- | :--- |
| `oled-midnight` *(default)* | Pitch-dark glossy OLED with full Dynamic Mood Morphing across sections |
| `dracula-pro` | Iconic Dracula purple-slate with neon pink, green, and cyan syntax |
| `catppuccin-mocha` | Cozy dark pastel with mauve, peach, sage, and rose accents |
| `tokyo-night` | Tokyo Night Storm electric blue and indigo late-night palette |
| `monokai-warm` | Warm espresso Monokai Pro with gold and coral highlights |
| `nord-frost` | Calm Arctic Polar Night with glacier cyan tones |
| `github-light` | Clean daylight light mode with crisp dark syntax and ivory studio backdrop |
| `cyber-terminal` | Pitch-black phosphor emerald terminal with subtle CRT scanlines |

Section atmospheres for Dynamic Mood Morphing (`motion.section_moods`): `midnight-neon`, `rainy-galau`, `warm-golden`, `crimson-drama`, `dreamy-aurora`, and `cyber-hyper`.

---

## Prerequisites

- **Python 3.10+**
- **FFmpeg & FFprobe** installed and available on your `PATH`
  - Windows: `winget install Gyan.FFmpeg`
  - macOS: `brew install ffmpeg`
  - Linux: `sudo apt install ffmpeg`

Install Python dependencies and headless Chromium:

```bash
pip install -r requirements.txt
playwright install chromium
```

---

## Option 1: Use as an AI Agent Skill (Recommended)

This repository includes a standard [`SKILL.md`](./SKILL.md) at the root so AI coding agents (**Antigravity**, **Claude Code**, **Cursor**, **Codex**) can run the entire production pipeline for you end-to-end.

### 1. Install the Skill

- **Antigravity:**
  ```bash
  git clone https://github.com/TanDjendra/Lyrics-antigravity.git ~/.gemini/config/skills/code-lyric-cinema
  ```
- **Claude Code / Cursor / Codex (`skills` CLI):**
  ```bash
  npx skills add TanDjendra/Lyrics-antigravity
  ```

### 2. Prompt Your Agent (Examples)

- **Interactive mode (default — agent proposes cut, custom events & IDE theme for you to approve):**
  > *"Create a 60fps 3D VS Code lyric video for Zedd - Clarity"*
- **Using a local audio file with custom theme:**
  > *"Make a 60fps code-lyric video from ./my_song.mp3 using the tokyo-night theme and no particles"*
- **One-shot auto mode (skip approval questions and render immediately):**
  > *"Create a 60fps 3D VS Code lyric video for Taylor Swift - The Fate of Ophelia, auto-pick the best events & theme and render right away"*

### 3. What Happens Automatically

1. **Audio & Synced LRC Acquisition:** Finds or loads your audio and verifies 0.00s lyric alignment + BPM/bass profile.
2. **Creative Event & Theme Proposal:** Proposes concrete song-matched IDE events (e.g., `TS2322` error gag, `git diff` rewrite, 3D sustained-note lift + *whoosh*, `Find & Replace`, blurred backdrop + foley SFX) and lets you pick one of the 8 IDE themes.
3. **Visual QA Check (Zero Clipping):** Renders representative 2× Retina QA keyframes and inspects every frame visually before committing to a full render.
4. **Ultra-Sharp 60fps Render & `ffprobe` Verification:** Renders 2× supersampled lossless PNG frames in parallel and verifies `1080×1920 @ 60fps`, BT.709 `yuv420p`, and stereo AAC + SFX audio.

---

## Recommended AI Models & Hardware

> **Zero AI tokens spent on rendering:** The heavy 60fps frame rendering runs **100% locally on your machine** (Playwright Chromium + FFmpeg). The AI model is only used to sync lyrics, author poetic TypeScript + creative events in `cinema_config.json`, visually inspect QA keyframes, and invoke the CLI scripts.

### Recommended AI Models (for Agent Skill Mode)

| Tier | Recommended Models | Why It Works Best |
| :--- | :--- | :--- |
| **Best (Recommended)** | **Gemini Pro (High)**, **Claude Sonnet 4.5+**, **Claude Opus 4+** | Strong **multimodal vision** to audit 9–12 QA keyframe PNGs for clipping, highly creative song-to-TypeScript event authoring, and exact LRC timestamp math without overlapping events. |
| **Fast & Budget-Friendly** | **Gemini Flash**, **GPT-5 mini**, **Claude Haiku 4.5** | Fast and cost-efficient for straightforward tracks with clean LRC files; double-check QA keyframes when stacking 5+ events. |
| **Not Recommended** | Small or **non-vision** models (e.g. *Flash Lite*, local 7B/8B models) | Cannot visually inspect QA keyframe PNGs and are prone to malformed JSON, truncated lyrics, or overlapping event timestamps. |

### Local PC Requirements (for Rendering)

- **CPU:** 4–6+ cores recommended (~4–5 min for a 45s Ultra-Sharp `--dpr 2.0 --capture-format png` 60fps clip across 6 parallel workers; ~2 min in draft mode `--dpr 1.0 --capture-format jpeg`).
- **RAM:** 8 GB minimum (16 GB recommended when running 6 parallel Chromium workers).
- **GPU (Optional):** If an **NVIDIA GPU** is available, `render_cinema.py` automatically detects and uses `h264_nvenc` for hardware-accelerated encoding.

---

## Option 2: Standalone CLI Quickstart

### 1. Acquire Audio & Synced LRC Lyrics

Provide a local audio file (`--input`) or search by artist & title (`--query`):

```bash
python scripts/acquire_track.py --query "Artist - Song Title" --out ./work/media
# Or with your own local audio file:
python scripts/acquire_track.py --input "./song.mp3" --query "Artist - Song Title" --out ./work/media
```

### 2. Author `cinema_config.json` & Extract Real 100Hz Beats

Start from [`examples/kok-masih-rindu.cinema_config.json`](./examples/kok-masih-rindu.cinema_config.json), customize your clip timestamps, lyrics, theme, and events, then run beat & bass extraction:

```bash
python scripts/extract_beats.py \
  --audio ./work/media/audio.mp3 \
  --config ./work/cinema_config.json
```

### 3. Inspect QA Keyframes (Fast 5–10s Check)

Verify framing, themes, and events before full render:

```bash
python scripts/render_cinema.py \
  --config ./work/cinema_config.json \
  --audio ./work/media/audio.mp3 \
  --out ./work/qa \
  --aspect 9:16 --theme oled-midnight --pulse auto --keyframes-only
```

### 4. Render Final Ultra-Sharp 60fps MP4

```bash
python scripts/render_cinema.py \
  --config ./work/cinema_config.json \
  --audio ./work/media/audio.mp3 \
  --out ./work/final_60fps.mp4 \
  --aspect 9:16 --fps 60 --theme oled-midnight --pulse auto \
  --dpr 2.0 --capture-format png --preset fast --crf 15 --workers 0
```

> **Tip (Faster Draft Renders):** Use `--dpr 1.0 --capture-format jpeg --crf 17` for quick 2× faster previews, then switch back to the default `--dpr 2.0 --capture-format png --crf 15` for final publication quality.

---

## CLI Options (`render_cinema.py`)

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--aspect` | `9:16` | Output aspect ratio: `9:16` (`1080×1920`), `16:9` (`1920×1080`), or `1:1` (`1080×1080`) |
| `--fps` | `60` | Output frame rate |
| `--theme` | `oled-midnight` | Override IDE theme preset (8 themes) |
| `--pulse` | `auto` | Rhythmic FX mode: `auto`, `breathe`, `shimmer`, `subtle`, `medium`, `strong`, `off` |
| `--atmosphere` | *(from config)* | Override atmosphere preset |
| `--dpr` | `2.0` | Chromium `device_scale_factor` (`2.0` = 2× Retina supersampling → Lanczos downscale) |
| `--capture-format` | `png` | Frame capture format: `png` (lossless) or `jpeg` (faster drafts) |
| `--crf` | `15` | H.264 quality factor (lower = higher quality) |
| `--workers` | `0` | Parallel Chromium render workers (`0` = auto up to 6) |
| `--keyframes-only` | `false` | Export representative QA PNG keyframes instead of full MP4 |

---

## Repository Structure

```text
code-lyric-cinema/
├── SKILL.md                           # AI Agent Skill specification & workflow
├── README.md                          # Documentation & quickstart
├── requirements.txt                   # Python dependencies
├── LICENSE                            # MIT License
├── scripts/
│   ├── acquire_track.py               # Audio + synced LRC acquisition
│   ├── extract_beats.py               # 100Hz spectral flux, sub-bass kick score & director timeline
│   ├── sfx_mixer.py                   # Procedural stereo SFX & organic foley synthesizer
│   └── render_cinema.py               # Parallel Playwright + FFmpeg BT.709 60fps renderer
├── resources/cinema-template/
│   ├── index.html                     # 240Hz 3D Cinema VS Code Studio runtime
│   └── styles.css                     # 8 IDE themes, dynamic moods, bokeh DOF & event styling
├── examples/
│   └── kok-masih-rindu.cinema_config.json
└── docs/screenshots/                  # UI showcase frames
```

---

## Copyright Notice

This repository contains **only code, templates, and UI screenshots** — no copyrighted audio tracks or music videos are bundled. Users are responsible for using audio they own or have rights to when rendering videos.

## License

Released under the [MIT License](./LICENSE).
