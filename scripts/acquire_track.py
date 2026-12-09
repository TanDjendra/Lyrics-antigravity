#!/usr/bin/env python3
"""
acquire_track.py - Acquire audio (local file or yt-dlp/iTunes search) and synced .lrc lyrics from LRCLIB,
then print a parsed timing table to help select the best chorus window.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


LRCLIB_SEARCH_URL = "https://lrclib.net/api/search"
ITUNES_SEARCH_URL = "https://itunes.apple.com/search"
USER_AGENT = "CodeLyricCinema/1.0"
LINE_TS_RE = re.compile(r"\[(\d{1,2}):(\d{2})(?:[.:](\d{1,3}))?\]")


def http_get_json(url: str, timeout: int = 15) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def probe_duration(audio_path: Path) -> float | None:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return None
    try:
        out = subprocess.check_output(
            [
                ffprobe, "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path),
            ],
            text=True, stderr=subprocess.DEVNULL,
        ).strip()
        return float(out) if out else None
    except Exception:
        return None


def download_ytdlp(query: str, out_dir: Path) -> Path | None:
    ytdlp = shutil.which("yt-dlp")
    if not ytdlp:
        return None
    tpl = str(out_dir / "audio.%(ext)s")
    cmd = [
        ytdlp, f"ytsearch1:{query} audio", "-x",
        "--audio-format", "mp3", "--audio-quality", "0",
        "--no-playlist", "-o", tpl,
    ]
    try:
        subprocess.run(cmd, check=True)
        mp3 = out_dir / "audio.mp3"
        return mp3 if mp3.exists() else None
    except Exception as exc:
        print(f"[warn] yt-dlp failed ({exc}); trying iTunes preview fallback.", file=sys.stderr)
        return None


def download_itunes_preview(query: str, out_dir: Path) -> tuple[Path | None, dict[str, Any]]:
    url = f"{ITUNES_SEARCH_URL}?{urllib.parse.urlencode({'term': query, 'media': 'music', 'limit': '1'})}"
    try:
        results = http_get_json(url).get("results", [])
        if not results:
            return None, {}
        item = results[0]
        meta = {
            "title": item.get("trackName"),
            "artist": item.get("artistName"),
            "source": "itunes_preview_30s",
        }
        prev = item.get("previewUrl")
        if not prev:
            return None, meta
        dest = out_dir / "audio_preview.m4a"
        req = urllib.request.Request(prev, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=30) as resp, dest.open("wb") as fh:
            shutil.copyfileobj(resp, fh)
        return dest, meta
    except Exception as exc:
        print(f"[warn] iTunes preview failed: {exc}", file=sys.stderr)
        return None, {}


def fetch_lrclib(query: str, duration_sec: float | None = None) -> dict[str, Any] | None:
    url = f"{LRCLIB_SEARCH_URL}?{urllib.parse.urlencode({'q': query})}"
    try:
        results = http_get_json(url)
    except Exception as exc:
        print(f"[warn] LRCLIB lookup failed: {exc}", file=sys.stderr)
        return None
    if not isinstance(results, list) or not results:
        return None

    def score(item: dict[str, Any]) -> tuple[int, float]:
        has_sync = 1 if item.get("syncedLyrics") else 0
        dur = float(item.get("duration") or 0)
        diff = abs(dur - duration_sec) if duration_sec else 0.0
        return (has_sync, -diff)

    return max(results, key=score)


def parse_lrc(text: str) -> list[dict[str, Any]]:
    raw: list[tuple[float, str]] = []
    for line in text.splitlines():
        line = line.strip()
        matches = list(LINE_TS_RE.finditer(line))
        if not matches:
            continue
        body = line[matches[-1].end():].strip()
        for m in matches:
            mins, secs, frac = int(m.group(1)), int(m.group(2)), m.group(3)
            fval = 0.0
            if frac:
                fval = int(frac) * (0.1 if len(frac) == 1 else 0.01 if len(frac) == 2 else 0.001)
            raw.append((round(mins * 60 + secs + fval, 3), body))
    raw.sort(key=lambda x: x[0])
    out: list[dict[str, Any]] = []
    for idx, (st, txt) in enumerate(raw):
        en = raw[idx + 1][0] if idx + 1 < len(raw) else round(st + 4.0, 3)
        out.append({"index": idx, "start": st, "end": max(st + 0.25, en), "text": txt})
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Acquire audio & synced LRC lyrics for Code-Lyric Cinema.")
    parser.add_argument("--input", type=Path, help="Local audio file (.mp3/.wav/.m4a/.flac).")
    parser.add_argument("--query", type=str, help="Song query, e.g. 'Mingse Akbar Chalay - Kok Masih Rindu'.")
    parser.add_argument("--out", type=Path, default=Path("./work/media"), help="Output directory.")
    args = parser.parse_args()

    if not args.input and not args.query:
        parser.error("Provide --input or --query.")

    args.out.mkdir(parents=True, exist_ok=True)
    meta: dict[str, Any] = {"audio_path": None, "lrc_path": None, "lines": []}

    audio_path: Path | None = None
    if args.input:
        if not args.input.exists():
            print(f"[error] Audio file not found: {args.input}", file=sys.stderr)
            return 1
        dest = args.out / f"audio{args.input.suffix.lower()}"
        if args.input.resolve() != dest.resolve():
            shutil.copy2(args.input, dest)
        audio_path = dest
        meta["source"] = "local_file"
    elif args.query:
        audio_path = download_ytdlp(args.query, args.out)
        if audio_path:
            meta["source"] = "yt-dlp"
        else:
            audio_path, imeta = download_itunes_preview(args.query, args.out)
            meta.update(imeta)

    if audio_path and audio_path.exists():
        meta["audio_path"] = str(audio_path)
        meta["duration_sec"] = probe_duration(audio_path)

    q = args.query or (args.input.stem.replace("_", " ").replace("-", " ") if args.input else "")
    if q:
        lrc = fetch_lrclib(q, meta.get("duration_sec"))
        if lrc:
            meta.setdefault("title", lrc.get("trackName"))
            meta.setdefault("artist", lrc.get("artistName"))
            if lrc.get("syncedLyrics"):
                lrc_path = args.out / "lyrics.lrc"
                lrc_path.write_text(lrc["syncedLyrics"], encoding="utf-8")
                meta["lrc_path"] = str(lrc_path)
                meta["lines"] = parse_lrc(lrc["syncedLyrics"])

    (args.out / "track_meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Track: {meta.get('artist')} - {meta.get('title')} | Duration: {meta.get('duration_sec')}s | Audio: {meta.get('audio_path')}")
    if meta["lines"]:
        print("-" * 78)
        for ln in meta["lines"]:
            print(f"#{ln['index']:02d}  {ln['start']:6.2f}s -> {ln['end']:6.2f}s | {ln['text']}")
    else:
        print("[warn] No synced LRC found on LRCLIB. Supply custom timestamps or transcribe vocals.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
