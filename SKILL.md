---
name: code-lyric-cinema
description: >-
  Generate 60fps 3D Cinema Macro VS Code lyric videos (9:16 TikTok/Reels/Shorts, 16:9 YouTube, or 1:1)
  from any local audio file or song title/artist. Features a 240Hz critically-damped spring 3D camera
  with smooth left-right orbital sweeps and virtual editor scrolling, music-adaptive rhythmic FX
  (automatically switches between warm vocal-RMS breathing glow for acoustic/ballad tracks, optical
  shimmer for dreamy/lo-fi tracks, and kick-gated subtle "dug" micro-pulse for bass-driven pop/EDM),
  Reff/Chorus spotlight highlighting with anamorphic light sweeps & optional cinema letterbox, 6 music-matched atmospheres (midnight-neon,
  rainy-galau, warm-golden, crimson-drama, dreamy-aurora, cyber-hyper), shallow depth-of-field blur,
  neon OLED syntax bloom, glass reflection, interactive Error-to-Fix diagnostic gags, and a wide 3D hero
  terminal `git push` outro. Use this skill whenever the user asks to create a cinematic VS Code /
  TypeScript code-lyric motion graphics video at 60fps with full clip lyrics, dramatic reff highlights,
  and smooth beat-synced camera choreography.
---

# Code-Lyric Cinema (60fps 3D Macro VS Code Studio)

Turn any song clip (30–45s highlight or full track) into a **true 60fps, 3D cinema macro VS Code lyric video** where **every sung word in the clip** types as poetic TypeScript, the camera sweeps smoothly left-to-right on a 240Hz spring rig with virtual scrolling, a decoupled subtle beat *"dug"* pulse breathes with the real drum hits, the **Reff / Climax** lights up dramatically to match the song's atmosphere, and the finale pulls out into a wide 3D hero shot running `git add` → `git commit` → `git push`.

## Prerequisites

- **Python 3.10+** with `numpy`, `playwright` (+ `playwright install chromium`), and optionally `yt-dlp` (for auto-search).
- **FFmpeg & FFprobe** available on `PATH`. *(On Windows after a `winget` install, refresh `PATH` from Machine + User env if needed.)*

## End-to-End Workflow

### Step 1: Acquire Audio, Research Viral TikTok Cut & Inspect Synced Lyrics

Use [acquire_track.py](./scripts/acquire_track.py) with either a local audio file (`--input`) or a song query (`--query`):

```bash
python scripts/acquire_track.py --query "Artist - Song Title" --out ./work/media
# Or local audio + optional LRCLIB search:
python scripts/acquire_track.py --input "./song.mp3" --query "Artist - Song Title" --out ./work/media
```

#### Smart TikTok Viral Cut Selection (Flexible Duration — Never Chop Mid-Phrase!)
Unless the user specifies exact timestamps (`clip_start` / `clip_end`) or explicitly asks for the full track:
1. **Identify the viral TikTok / Reels cut first:** Use web search (if needed) plus the printed `.lrc` table to locate the exact verse/pre-chorus/chorus/bridge hook people actually use on TikTok for that song.
2. **Flexible clip length (`25s–55s+`):** Do **NOT** force a rigid 30.0s cap if the iconic TikTok section runs 35s, 45s, or 55s. Always start cleanly right before the first sung word of that viral cut and end naturally after the hook resolves, plus **~3.0–4.5 seconds** (over trailing vocals/instrumental tail) for the wide 3D `git push` pull-out and fade-out.
3. **Zero cut-off sentences:** Every sung lyric line inside `[clip_start, clip_end]` must start cleanly and finish completely.

### Step 2: Interactive Creative Proposal — Ask User to Pick Events & IDE Theme (MANDATORY!)

Before authoring `cinema_config.json`, generating any visual backdrop assets, or rendering a single frame (unless the user explicitly says *"auto pilih sendiri semua event & tema, langsung render"*):
1. **Analyze the viral cut's exact synced LRC lines & timestamps** and identify 3–6 concrete, song-specific event opportunities — ALWAYS explaining **which exact lyric line**, **what event type**, and **what will appear/sound**:
   - Long sustained vocal notes (`>= 2.0s` short phrase) → **In-Editor 3D Line Lift + `...` + stereo *whoosh***
   - Vivid imagery / multi-element lists (e.g. *land/sea/sky*, *rain/sunset/stars*) → **Full-Bleed Blurred Visual Backdrop + per-element foley SFX**
   - Emotional twists / contrasts → **Git Diff (red strikethrough → green rewrite)** or **Find & Replace 3D bar**
   - Iconic punchlines / numbers → **Error → Fix (`TS2322`)** or **IntelliSense Autocomplete Popup**
   - Major section transitions / instrumental breaks → **Workspace Tab Switch**, **Terminal Log Burst**, or **Chromatic Glitch Cut**
2. **Ask the user via `ask_question`** with two clear choices:
   - **Question 1 (multi-select):** List the concrete song-matched event proposals (with a `(Recommended)` full-combo option first) so the user can approve, cherry-pick, or add their own creative event idea.
   - **Question 2 (single-select):** Let the user choose the **IDE Theme** (`oled-midnight`, `dracula-pro`, `catppuccin-mocha`, `tokyo-night`, `monokai-warm`, `nord-frost`, `github-light`, `cyber-terminal`) with the best music-matched theme marked `(Recommended)`.

### Step 3: Author `cinema_config.json` (Full Clip Lyrics + Approved Events + Theme & Mood)

Create `./work/cinema_config.json` following [examples/kok-masih-rindu.cinema_config.json](./examples/kok-masih-rindu.cinema_config.json).

#### Mandatory Rules
1. **FULL CLIP LYRICS (Zero Skipped Words):** Every single sung lyric line inside `[clip_start, clip_end]` **must appear completely** — never drop, truncate, or abbreviate half of a sung sentence just to fit one line. If a sung line exceeds ~48 characters in TypeScript, split it cleanly across **2 indented continuation lines** timed to the first half and second half of that phrase! The editor automatically virtual-scrolls smoothly at 240Hz even if the clip has 25–60+ lines.
2. **Reff / Chorus & Climax Highlighting:** Tag each line's emotional arc with `"role"` (`"intro"`, `"verse"`, `"pre"`, `"reff"`, `"break"`, `"climax"`) or `"highlight": true` (and optional `highlight_ranges: [{ "start": ..., "end": ..., "label": "REFF" }]`):
   - `verse` / `intro`: calm ambiance, smooth Cinema-Center framing (`verse_zoom: 1.48x`), gentler beat pulse (`0.58×`).
   - `pre`: gradual camera dolly-in (`~1.65x`) and rising ambiance tension.
   - `reff` / `climax`: smooth cinema **dolly-in zoom** onto the highlighted line (`reff_zoom: 1.82x`, `climax_zoom: 1.94x`) with deeper f/1.4 shallow DOF bokeh, luminous golden/accent spotlight border, top anamorphic light beam & flare, richer decoupled beat *"dug"*, active `REFF`/`CLIMAX` badge in titlebar, and optional cinema letterbox bars (`motion.reff_letterbox: true`). *(Uses Cinema-Center + Predictive Lookahead so the camera NEVER snaps harshly from right to left across line breaks, and eases back automatically on `TS2322` error pills, Git Diff badges, and IntelliSense popups.)*
3. **Full Swappable IDE Themes (`motion.theme` / `--theme`) & Dynamic Mood Morphing:**
   - Choose from **8 complete IDE Themes** (each transforms the entire VS Code window chrome, sidebar, tabs, terminal, statusbar, borders, and syntax palette):
     - `oled-midnight` *(default)* — Pitch-dark glassy OLED with full Dynamic Mood Morphing across sections.
     - `dracula-pro` — Iconic Dracula purple-slate (`#282a36`) with pink/green/cyan syntax.
     - `catppuccin-mocha` — Cozy pastel dark (`#1e1e2e`) with mauve/peach/sage/rose tones.
     - `tokyo-night` — Tokyo Night Storm (`#1a1b26`) with electric blue & indigo accents.
     - `monokai-warm` — Warm espresso Monokai Pro (`#2d2a2e`) with warm gold & coral syntax.
     - `nord-frost` — Calm Arctic Polar Night (`#2e3440`) with frost-cyan & glacier blue tones.
     - `github-light` — **Clean Daylight Light Mode** (`#ffffff`) with crisp dark syntax & soft studio ivory backdrop (great for bright/happy/indie tracks!).
     - `cyber-terminal` — Pitch-black phosphor emerald terminal (`#050b07`) with subtle retro CRT scanlines & sharp square corners.
   - For `oled-midnight` (and ambient washes on other themes), keep `motion.dynamic_mood: true` and `motion.particles: false` by default so colors and ambient lighting cross-fade smoothly over `1.4s` across sections (`intro`/`verse` → `pre` → `reff` → `climax` → `break` → `outro`) using `motion.section_moods` without distracting particles.
   - Available atmospheres:
     - `midnight-neon` — Indie pop / late-night coding (midnight navy, cyan/pink OLED bloom, soft bokeh).
     - `rainy-galau` — Galau / ballad / melancholic verse (indigo mist, falling diagonal bokeh rain, warm gold reff highlight).
     - `warm-golden` — Romantic / triumphant climax / sunset (warm charcoal, amber/rose wash, rising golden embers).
     - `crimson-drama` — Heartbreak / rock / epic drop (obsidian-noir, crimson backlight, rising ember sparks, high drama).
     - `dreamy-aurora` — Dream pop / R&B / aesthetic (midnight teal, drifting aurora ribbons, stardust bokeh).
     - `cyber-hyper` — Phonk / EDM / hyperpop / upbeat drop (electric-violet black, cyan/magenta dual-flare).
   - Per-section camera choreography runs automatically: calm orbital pan on `verse`, rising Dutch-tilt + dolly-in on `pre` (`BUILD`), wide breathing pullback on `break`/`bridge`, hero macro spotlight on `reff`/`climax`, and wide 3D hero `git push` on `outro`.
4. **Signature Song-Matched IDE Micro-Events (Pick 2–3 Organic Moments per Clip):**
   - Include blank spacer lines (`{ "blank": true, "text": "" }`) between stanza blocks.
   - **Hero Words (`track.hero_words` / `line.heroWords`):** Mark 2–4 iconic song keywords (e.g. `["Ophelia", "100", "mine"]`) so they render with radiant `.hero-word` bloom.
   - **Error → Fix Gag (`errText`, `errAt`, `fixAt`, `errWord`, `errCaretCol`, `errMsg`, `okMsg`):** 1 punchy `TS2322` error that self-corrects on the beat.
   - **IntelliSense Autocomplete Popup (`line.suggest`):** `{ "at": ..., "acceptAt": ..., "items": [{ "label": "...", "detail": "...", "kind": "✦", "selected": true }, ...] }` on an iconic choice/lyric line (camera eases back automatically so the popup stays 100% readable).
   - **Git Diff Delete → Rewrite (`line.diff`):** `{ "oldText": "...", "strikeAt": ..., "replaceAt": ..., "delBadge": "− git diff", "addBadge": "+ rewritten" }` for contrast/transformation lyrics (old line strikes out crimson, replaced by new green line).
   - **In-Editor 3D Sustained-Note Line Lift + Letter-by-Letter `...` + Real Audio Whoosh (`line.lift`):** Whenever a song holds a long emotional vocal note (`>= 2.2s` on a single/short phrase like *"Opheeliaaa..."*, *"foreveerrr..."*, *"merindukaaanmu..."*), include trailing `...` in the lyric string (e.g. `    "Ophelia..."));`) and attach `"lift": { "at": ..., "peakAt": ..., "end": ..., "scale": 1.62, "whoosh_sfx": true }` directly onto that lyric line in `lines[]`. The **actual `.code-row` inside VS Code** elevates in 3D right off the editor plane while typing the word letter-by-letter and pulsing the trailing `.` → `..` → `...` dots across the vocal hold, as surrounding code lines dim & blur into bokeh behind it — then on `peakAt -> end` it snaps cleanly back down into its editor slot accompanied by a **real synthesized stereo WHOOSH SFX** mixed automatically by `sfx_mixer.py`!
   - **Real Generated Visual Backdrop Sequence + Per-Element Foley SFX (`events[]` `type: "visual_sequence"`):** Whenever a song has vivid imagery or a 2–4 part lyrical montage (e.g. *"the land, the sea, the sky"*, *"fire, rain, stars"*), **generate real 16:9 dark-aesthetic artwork assets** (saved into `<work_dir>/assets/*.jpg|png`, matching the video's moody OLED palette, zero text/watermarks) and wire them in `events[]` with `mode: "backdrop"` (default): `{ "type": "visual_sequence", "mode": "backdrop", "blurPx": 11, "at": ..., "end": ..., "items": [{ "at": ..., "src": "assets/land.jpg", "accent": "#4ade80", "sfx": "wind_earth" }, { "at": ..., "src": "assets/sea.jpg", "accent": "#38bdf8", "sfx": "ocean_wave" }, { "at": ..., "src": "assets/sky.jpg", "accent": "#fbbf24", "sfx": "sky_shimmer" }] }`. The artworks fill the **entire blurred full-bleed background** behind a sleek frosted-glass VS Code window (zero cluttered foreground boxes!) with smooth cross-dissolves, Ken Burns zoom, and matching procedural stereo foley SFX (`wind_earth`, `ocean_wave`, `sky_shimmer`, `rain`, `fire`, `thunder`) mixed automatically into the MP4!
   - **Workspace Tab Switch (`events[]` `type: "tab_switch"`):** `{ "type": "tab_switch", "at": ..., "file": "chorus.ts", "fn": "nextToYou", "whoosh_sfx": true }` — switches the active VS Code file tab, explorer item, breadcrumb, and titlebar with a crisp slide transition + subtle click/whoosh SFX right when entering a new song chapter (e.g. Verse → Chorus)!
   - **Terminal Log Burst (`events[]` `type: "terminal_burst"`):** `{ "type": "terminal_burst", "at": ..., "end": ..., "focus_camera": true, "lines": [{ "at": ..., "level": "info|warn|err|ok|cmd", "text": "..." }] }` — smoothly pans the 3D camera down into `>_ TERMINAL` for fast spoken/build-up/rap/compiling beats, then glides back up into the editor on the drop!
   - **Selection Highlight & Find-Replace (`line.select` + `events[]` `type: "find_replace"`):** Highlight repeated/key phrases with authentic VS Code blue selection (`"select": { "word": "next to you", "at": ..., "end": ... }`) or dock an authentic VS Code Find & Replace bar inside the editor (`{ "type": "find_replace", "at": ..., "replaceAt": ..., "end": ..., "find": "goodbye", "replace": "next to you" }`).
   - **Subtle Chromatic Glitch Cut (`events[]` `type: "glitch_cut"`):** `{ "type": "glitch_cut", "at": ..., "dur": 0.24, "intensity": 0.85, "sfx": true }` — brief RGB chromatic split + micro-jitter + cinema sub-thud SFX right on heavy drops or heartbreak twists.
   - **Soft Mechanical Keyclick SFX (`motion.keyclick_sfx`):** Defaults to `"quiet_only"` — synthesizes subtle ASMR mechanical keyboard *thock* keyclicks (-19dB) ONLY during quiet intro/verse/pre bars automatically!
   - **Live VS Code Minimap & Audio-Reactive Status Bar Waveform:** Built in automatically — blurred live syntax minimap tracks scroll on the right edge while 7 tiny audio-reactive equalizer bars pulse in `.ide-statusbar`.
   - **Avoid clutter:** Keep the VS Code IDE authentic and cinema-clean — skip generic HUD toast popups unless specifically requested, and keep `motion.particles: false` by default.
   - Include 1 italic rose comment (`// ...`) + final `return ...;` with `finalOk: "✓ 0 errors · resolved: ..."` before closing `}`.
   - Set `motion.beat_pulse_mode` to `"auto"` by default so the engine inspects the song's real sub-bass kick profile (`audio_analysis.music_profile.recommended_fx_mode`) and **never forces jedag-jedug on low-bass/acoustic songs**:
     - `breathe` — **Acoustic / piano ballad / slow galau / minimal bass**: ZERO jedag-jedug; warm cinematic breathing light-leak bloom & vocal-RMS glow swell.
     - `shimmer` — **Dreamy / lo-fi / melodic soft groove**: no harsh zoom punch; diagonal optical lens shimmer sweep & bokeh twinkle synced to melody/RMS.
     - `subtle` — **Pop / synth-pop / groovy kick**: decoupled `~3.6–5%` centered `"dug"` micro-pulse **strictly gated by per-beat real bass kicks** (quiet/drumless verses stay silky smooth without fake pulses).
     - `medium` / `strong` — **EDM / phonk / heavy bass drops**: crisper kick-gated `"dug"` punch on real drops.
     - `off` — completely static lighting/scale.
   - Set `terminal.user`, `terminal.commit_msg`, `terminal.repo`, and `terminal.pushed_note`.

### Step 3: Extract Real 100Hz Drum Beats & Auto-Reff Peak

Run [extract_beats.py](./scripts/extract_beats.py) to compute exact tempo (100Hz sub-bass/mid spectral flux with log-Gaussian tempo prior), snap beats within `±35ms` to real drum hits, compute the 60Hz bass/RMS curve, and auto-detect the peak `auto_reff` window inside `[clip_start, clip_end]`:

```bash
python scripts/extract_beats.py \
  --audio ./work/media/audio.mp3 \
  --config ./work/cinema_config.json
```

### Step 4: Visual QA (5 Keyframes) Before Full Render

Capture 5 representative frames with [render_cinema.py](./scripts/render_cinema.py) and visually inspect them (intro, verse/macro, mid/error or reff highlight, late macro, wide 3D outro):

```bash
python scripts/render_cinema.py \
  --config ./work/cinema_config.json \
  --audio ./work/media/audio.mp3 \
  --out ./work/qa_keyframes \
  --aspect 9:16 --keyframes-only
```

Verify:
1. Proper monospace spacing and indentation (never collapsed) and all sung words in the clip are present.
2. Reff highlight glow, atmosphere particles, and diagnostic pills (`TS2322` / `✓`) fit cleanly with zero horizontal clipping.
3. Wide outro cleanly displays the final block + integrated `TERMINAL` `git push`.

### Step 5: Render True 60fps MP4 & Verify Output

```bash
python scripts/render_cinema.py \
  --config ./work/cinema_config.json \
  --audio ./work/media/audio.mp3 \
  --out ./work/final_cinema_60fps.mp4 \
  --aspect 9:16 --fps 60 --theme oled-midnight --pulse auto \
  --dpr 2.0 --capture-format png --preset fast --crf 15 --workers 0
```

Outputs a **2× Retina supersampled** (`2160×3840` internal → Lanczos downscale to `1080×1920`), **lossless PNG piped**, **BT.709 TV-range (`yuv420p`) H.264 High@L4.2** MP4 with `+faststart` and Stereo AAC `48kHz / 256kbps` audio. Verify the final MP4 with `ffprobe` to confirm `r_frame_rate=60/1`, `avg_frame_rate=60/1`, `pix_fmt=yuv420p`, `color_space=bt709`, expected `duration`, and both `h264` + `aac` streams.
