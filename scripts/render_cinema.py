#!/usr/bin/env python3
"""
render_cinema.py - Parallel 60fps Playwright CDP + FFmpeg renderer for the code-lyric-cinema skill.

Automatically stages `resources/cinema-template/*` alongside `cinema_config.json` and audio,
captures deterministic frames via `window.__LYRIC_STUDIO__.seekTo(t)` across parallel Chromium shards,
and muxes H.264 + AAC MP4 cleanly via FFmpeg.
"""

from __future__ import annotations

import argparse
import base64
import http.server
import json
import os
import shutil
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any


SKILL_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_DIR = SKILL_ROOT / "resources" / "cinema-template"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sfx_mixer import build_sfx_track  # noqa: E402


def start_static_server(directory: Path) -> tuple[socketserver.TCPServer, int]:
    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(directory), **kwargs)

        def log_message(self, format, *args):
            pass

    server = socketserver.TCPServer(("127.0.0.1", 0), QuietHandler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, port


def detect_video_codec(preset: str, crf: int) -> tuple[list[str], str]:
    for nv_preset in ("p3", "fast"):
        try:
            res = subprocess.run(
                [
                    "ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=black:s=256x256:d=0.05",
                    "-c:v", "h264_nvenc", "-preset", nv_preset, "-pix_fmt", "yuv420p", "-f", "null", "-",
                ],
                capture_output=True, timeout=6,
            )
            if res.returncode == 0:
                chosen = {"veryfast": "p1", "fast": "p3", "medium": "p4"}.get(preset, "p3") if nv_preset == "p3" else preset
                return ["-c:v", "h264_nvenc", "-preset", chosen, "-cq", str(crf)], f"h264_nvenc ({chosen})"
        except Exception:
            continue
    return ["-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-profile:v", "high", "-level:v", "4.2"], f"libx264 ({preset})"


def resolve_workers(requested: int, total_frames: int) -> int:
    if total_frames < 90:
        return 1
    if requested > 0:
        return min(requested, max(1, total_frames // 30))
    cpus = os.cpu_count() or 2
    return min(6, cpus) if cpus >= 6 and total_frames >= 600 else max(2, min(4, cpus))


def render_slice(
    playwright_obj: Any,
    url: str,
    width: int,
    height: int,
    fps: int,
    clip_start: float,
    start_frame: int,
    end_frame: int,
    ffmpeg_cmd: list[str],
    jpeg_quality: int,
    dpr: float = 2.0,
    capture_fmt: str = "png",
    progress_cb: Any = None,
) -> None:
    launch_args = ["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage"] if sys.platform != "win32" else []
    browser = playwright_obj.chromium.launch(headless=True, args=launch_args)
    try:
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=dpr)
        page.goto(url, wait_until="domcontentloaded")
        page.wait_for_function("() => window.__LYRIC_STUDIO__ && window.__LYRIC_STUDIO__.ready === true")
        page.evaluate("() => document.fonts.ready")

        cdp = page.context.new_cdp_session(page)
        proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        assert proc.stdin is not None
        tick_every = max(1, min(fps, 15))
        since = 0
        shot_params: dict[str, Any] = {"format": "png"} if capture_fmt == "png" else {"format": "jpeg", "quality": jpeg_quality}
        for idx in range(start_frame, end_frame):
            t = clip_start + (idx / fps)
            page.evaluate("t => window.__LYRIC_STUDIO__.seekTo(t)", t)
            res = cdp.send("Page.captureScreenshot", shot_params)
            proc.stdin.write(base64.b64decode(res["data"]))
            since += 1
            if since >= tick_every:
                if progress_cb:
                    progress_cb(since)
                since = 0
        if since > 0 and progress_cb:
            progress_cb(since)
        proc.stdin.close()
        err = proc.stderr.read() if proc.stderr else b""
        if proc.wait() != 0:
            raise RuntimeError(f"FFmpeg pipe failed: {err.decode('utf-8', 'ignore')[-500:]}")
    finally:
        browser.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Render Cinema 3D VS Code lyric video (QA keyframes or 60fps MP4).")
    parser.add_argument("--config", type=Path, required=True, help="Path to cinema_config.json.")
    parser.add_argument("--audio", type=Path, required=True, help="Path to audio file.")
    parser.add_argument("--out", type=Path, required=True, help="Output MP4 path (or directory if --keyframes-only).")
    parser.add_argument("--aspect", type=str, default="9:16", choices=["9:16", "16:9", "1:1"])
    parser.add_argument("--width", type=int, default=0, help="Override width (0 = infer from --aspect).")
    parser.add_argument("--height", type=int, default=0, help="Override height (0 = infer from --aspect).")
    parser.add_argument("--fps", type=int, default=60, help="Target FPS (default: 60).")
    parser.add_argument("--pulse", type=str, default="", choices=["", "auto", "breathe", "shimmer", "subtle", "medium", "strong", "off"], help="Override rhythmic FX mode (auto = bass-kick adaptive).")
    parser.add_argument("--theme", type=str, default="", choices=["", "oled-midnight", "dracula-pro", "catppuccin-mocha", "tokyo-night", "monokai-warm", "nord-frost", "github-light", "cyber-terminal"], help="Override full IDE theme preset.")
    parser.add_argument("--atmosphere", type=str, default="", choices=["", "midnight-neon", "rainy-galau", "warm-golden", "crimson-drama", "dreamy-aurora", "cyber-hyper"], help="Override visual atmosphere preset.")
    parser.add_argument("--no-letterbox", action="store_true", help="Disable cinematic letterbox bars during reff/climax.")
    parser.add_argument("--preset", type=str, default="fast", help="FFmpeg preset (veryfast/fast/medium).")
    parser.add_argument("--crf", type=int, default=15, help="Video quality CRF/CQ (default: 15).")
    parser.add_argument("--jpeg-quality", type=int, default=95, help="CDP JPEG quality when --capture-format jpeg (default: 95).")
    parser.add_argument("--dpr", type=float, default=2.0, help="Chromium device_scale_factor for crisp 2x supersampled 3D text (default: 2.0).")
    parser.add_argument("--capture-format", type=str, default="png", choices=["png", "jpeg"], help="CDP capture format (default: png lossless for razor-sharp neon text).")
    parser.add_argument("--workers", type=int, default=0, help="Parallel Chromium workers (0 = auto).")
    parser.add_argument("--keyframes-only", action="store_true", help="Capture 5 representative QA PNG frames.")
    parser.add_argument("--shard-url", type=str, default="", help=argparse.SUPPRESS)
    parser.add_argument("--shard-start", type=int, default=-1, help=argparse.SUPPRESS)
    parser.add_argument("--shard-end", type=int, default=-1, help=argparse.SUPPRESS)
    parser.add_argument("--shard-out", type=Path, default=None, help=argparse.SUPPRESS)
    parser.add_argument("--shard-clip-start", type=float, default=0.0, help=argparse.SUPPRESS)
    args = parser.parse_args()

    from playwright.sync_api import sync_playwright  # type: ignore

    dims = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080)}
    w = args.width or dims[args.aspect][0]
    h = args.height or dims[args.aspect][1]

    in_vcodec = "png" if args.capture_format == "png" else "mjpeg"
    scale_vf = (
        f"scale={w}:{h}:flags=lanczos:in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p"
        if args.dpr != 1.0
        else "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p"
    )
    color_flags = [
        "-color_range", "tv",
        "-colorspace", "bt709",
        "-color_primaries", "bt709",
        "-color_trc", "bt709",
        "-movflags", "+faststart",
    ]

    if args.shard_out is not None and args.shard_url:
        # Encode each shard cleanly into high-precision H.264 BT.709 (fast lossless-like intermediate)
        # or directly downscale 2x supersampled PNG -> target WxH inside the worker so mux is instant stream-copy!
        vcodec_args, _ = detect_video_codec(args.preset, args.crf)
        ff_cmd = [
            "ffmpeg", "-y", "-f", "image2pipe", "-vcodec", in_vcodec,
            "-framerate", str(args.fps), "-i", "-",
            "-vf", scale_vf,
            *vcodec_args, "-pix_fmt", "yuv420p", "-video_track_timescale", "60000", *color_flags,
            str(args.shard_out),
        ]
        with sync_playwright() as p:
            render_slice(
                p, args.shard_url, w, h, args.fps, args.shard_clip_start,
                args.shard_start, args.shard_end, ff_cmd, args.jpeg_quality,
                dpr=args.dpr, capture_fmt=args.capture_format,
                progress_cb=lambda n: print(f"[tick] {n}", flush=True),
            )
        return 0

    if not args.keyframes_only and not shutil.which("ffmpeg"):
        print("[error] FFmpeg not found on PATH.", file=sys.stderr)
        return 1

    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    track = cfg.get("track", {})
    clip_start = float(track.get("clip_start", 0.0))
    clip_end = float(track.get("clip_end", clip_start + 30.0))
    clip_dur = max(0.5, clip_end - clip_start)

    with tempfile.TemporaryDirectory(prefix="cinema_stage_") as stage_tmp:
        stage_dir = Path(stage_tmp)
        for f in TEMPLATE_DIR.glob("*"):
            if f.is_file():
                shutil.copy2(f, stage_dir / f.name)
        shutil.copy2(args.config, stage_dir / "cinema_config.json")
        # Stage any generated visual assets directory alongside cinema_config.json
        src_assets = args.config.parent / "assets"
        if src_assets.is_dir():
            shutil.copytree(src_assets, stage_dir / "assets", dirs_exist_ok=True)

        server, port = start_static_server(stage_dir)
        q = ["render=1"]
        if args.theme:
            q.append(f"theme={args.theme}")
        if args.pulse:
            q.append(f"pulse={args.pulse}")
        if args.atmosphere:
            q.append(f"atmosphere={args.atmosphere}")
        if args.no_letterbox:
            q.append("letterbox=0")
        url = f"http://127.0.0.1:{port}/index.html?{'&'.join(q)}"

        try:
            t0 = time.perf_counter()
            if args.keyframes_only:
                out_dir = args.out if args.out.suffix == "" else args.out.parent / "keyframes"
                out_dir.mkdir(parents=True, exist_ok=True)
                outro_start = float(track.get("outro_start", max(clip_start + 2.0, clip_end - 4.4)))
                err_line = next((ln for ln in cfg.get("lines", []) if ln.get("errAt")), None)
                sug_line = next((ln for ln in cfg.get("lines", []) if ln.get("suggest")), None)
                mid_t = float(err_line["errAt"]) + 0.35 if err_line else (clip_start + clip_dur * 0.50)
                samples = [
                    ("01_intro", clip_start + min(0.7, clip_dur * 0.04)),
                    ("02_macro_early", clip_start + clip_dur * 0.22),
                    ("03_mid_highlight", mid_t),
                    ("04_macro_late", clip_start + clip_dur * 0.78),
                    ("05_outro_wide", min(clip_end - 1.0, outro_start + 3.4)),
                ]
                diff_line = next((ln for ln in cfg.get("lines", []) if ln.get("diff")), None)
                if diff_line:
                    df = diff_line["diff"]
                    samples.insert(2, ("02a_git_diff", 0.5 * (float(df["strikeAt"]) + float(df["replaceAt"]))))
                if sug_line:
                    sg = sug_line["suggest"]
                    samples.insert(2, ("02b_intellisense", 0.5 * (float(sg["at"]) + float(sg["acceptAt"]))))
                lift_line = next((ln for ln in cfg.get("lines", []) if ln.get("lift")), None)
                if lift_line:
                    lf = lift_line["lift"]
                    samples.append(("03a_editor_lift", float(lf.get("peakAt", 0.5 * (float(lf["at"]) + float(lf["end"]))))))
                for ev in cfg.get("events", []):
                    et = str(ev.get("type", "")).lower()
                    if et == "terminal_burst":
                        samples.append(("02c_terminal_burst", 0.5 * (float(ev["at"]) + float(ev["end"]))))
                        break
                for ev in cfg.get("events", []):
                    et = str(ev.get("type", "")).lower()
                    if et == "find_replace":
                        samples.append(("03c_find_replace", float(ev.get("replaceAt", ev["at"])) + 0.25))
                        break
                for ev in cfg.get("events", []):
                    et = str(ev.get("type", "")).lower()
                    if et == "visual_sequence":
                        its = ev.get("items") or []
                        for j, it in enumerate(its):
                            t_end = float(its[j + 1]["at"]) if j + 1 < len(its) else float(ev["end"])
                            t_mid = min(t_end - 0.15, float(it["at"]) + 0.35)
                            samples.append((f"03b_visual_{j + 1}", t_mid))
                        break
                with sync_playwright() as p:
                    b = p.chromium.launch(headless=True)
                    page = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=args.dpr)
                    page.goto(url, wait_until="domcontentloaded")
                    page.wait_for_function("() => window.__LYRIC_STUDIO__ && window.__LYRIC_STUDIO__.ready === true")
                    page.evaluate("() => document.fonts.ready")
                    for lbl, ts in samples:
                        page.evaluate("t => window.__LYRIC_STUDIO__.seekTo(t)", ts)
                        page.screenshot(path=str(out_dir / f"{lbl}.png"))
                    b.close()
                print(f"[ok] Exported {len(samples)} QA keyframes in {time.perf_counter() - t0:.2f}s -> {out_dir}")
                return 0

            total_frames = int(round(clip_dur * args.fps))
            workers = resolve_workers(args.workers, total_frames)
            args.out.parent.mkdir(parents=True, exist_ok=True)
            vcodec_args, vcodec_lbl = detect_video_codec(args.preset, args.crf)
            sfx_wav = stage_dir / "sfx_events.wav"
            has_sfx = build_sfx_track(cfg, clip_start, clip_dur, sfx_wav)
            print(
                f"[cinema] {total_frames} frames @ {w}x{h} (dpr={args.dpr:g}x, {args.capture_format}) {args.fps}fps | workers={workers} | {vcodec_lbl}"
                + (" | +SFX mix" if has_sfx else ""),
                flush=True,
            )

            if workers <= 1:
                if has_sfx:
                    ff_cmd = [
                        "ffmpeg", "-y", "-f", "image2pipe", "-vcodec", in_vcodec, "-framerate", str(args.fps), "-i", "-",
                        "-ss", f"{clip_start:.3f}", "-t", f"{clip_dur:.3f}", "-i", str(args.audio),
                        "-i", str(sfx_wav),
                        "-filter_complex", f"[0:v]{scale_vf}[vout];[1:a][2:a]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[aout]",
                        "-map", "[vout]", "-map", "[aout]",
                        *vcodec_args, "-pix_fmt", "yuv420p", *color_flags, "-c:a", "aac", "-b:a", "256k", "-shortest", str(args.out),
                    ]
                else:
                    ff_cmd = [
                        "ffmpeg", "-y", "-f", "image2pipe", "-vcodec", in_vcodec, "-framerate", str(args.fps), "-i", "-",
                        "-ss", f"{clip_start:.3f}", "-t", f"{clip_dur:.3f}", "-i", str(args.audio),
                        "-vf", scale_vf,
                        *vcodec_args, "-pix_fmt", "yuv420p", *color_flags, "-c:a", "aac", "-b:a", "256k", "-shortest", str(args.out),
                    ]
                done = [0]
                with sync_playwright() as p:
                    render_slice(
                        p, url, w, h, args.fps, clip_start, 0, total_frames, ff_cmd, args.jpeg_quality,
                        dpr=args.dpr, capture_fmt=args.capture_format,
                        progress_cb=lambda n: (done.__setitem__(0, done[0] + n), print(f"[render] {done[0]}/{total_frames} ({done[0]/total_frames*100:.1f}%)", flush=True)),
                    )
            else:
                with tempfile.TemporaryDirectory(prefix="cinema_shards_") as shard_tmp:
                    shard_root = Path(shard_tmp)
                    chunk = (total_frames + workers - 1) // workers
                    specs = []
                    for sid in range(workers):
                        s0, s1 = sid * chunk, min(total_frames, (sid + 1) * chunk)
                        if s0 < s1:
                            specs.append((sid, s0, s1, shard_root / f"shard_{sid:02d}.mp4"))

                    procs = []
                    for sid, s0, s1, sout in specs:
                        cmd = [
                            sys.executable, str(Path(__file__).resolve()),
                            "--config", str(args.config), "--audio", str(args.audio), "--out", str(args.out),
                            "--width", str(w), "--height", str(h), "--fps", str(args.fps),
                            "--preset", str(args.preset), "--crf", str(args.crf),
                            "--jpeg-quality", str(args.jpeg_quality),
                            "--dpr", str(args.dpr), "--capture-format", str(args.capture_format),
                            "--shard-url", url, "--shard-clip-start", f"{clip_start:.6f}",
                            "--shard-start", str(s0), "--shard-end", str(s1), "--shard-out", str(sout),
                        ]
                        procs.append((sid, subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)))

                    lock = threading.Lock()
                    done_cnt, last_rep = [0], [0.0]

                    def _pump(pr):
                        assert pr.stdout is not None
                        for raw in pr.stdout:
                            if raw.startswith("[tick]"):
                                n = int(raw.split()[1])
                                with lock:
                                    done_cnt[0] += n
                                    now = time.perf_counter()
                                    if now - last_rep[0] >= 1.0 or done_cnt[0] >= total_frames:
                                        last_rep[0] = now
                                        print(f"[render] {done_cnt[0]}/{total_frames} ({done_cnt[0]/total_frames*100:.1f}%)", flush=True)

                    threads = [threading.Thread(target=_pump, args=(pr,), daemon=True) for _, pr in procs]
                    for th in threads:
                        th.start()
                    failed = []
                    for sid, pr in procs:
                        err = pr.stderr.read() if pr.stderr else ""
                        if pr.wait() != 0:
                            failed.append(f"shard {sid}: {err[-400:]}")
                    for th in threads:
                        th.join(timeout=2)
                    if failed:
                        raise RuntimeError("Worker failed:\n" + "\n".join(failed))

                    concat_txt = shard_root / "concat.txt"
                    concat_txt.write_text("\n".join(f"file '{s.as_posix()}'" for _, _, _, s in specs), encoding="utf-8")
                    print(f"[mux] Stream-copying {len(specs)} pre-encoded {vcodec_lbl} shards{' (+SFX mix)' if has_sfx else ''}...", flush=True)
                    if has_sfx:
                        mux_cmd = [
                            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                            "-ss", f"{clip_start:.3f}", "-t", f"{clip_dur:.3f}", "-i", str(args.audio),
                            "-i", str(sfx_wav),
                            "-filter_complex", "[1:a][2:a]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[aout]",
                            "-map", "0:v:0", "-map", "[aout]",
                            "-c:v", "copy", "-movflags", "+faststart",
                            "-c:a", "aac", "-b:a", "256k", "-shortest", str(args.out),
                        ]
                    else:
                        mux_cmd = [
                            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                            "-ss", f"{clip_start:.3f}", "-t", f"{clip_dur:.3f}", "-i", str(args.audio),
                            "-map", "0:v:0", "-map", "1:a:0",
                            "-c:v", "copy", "-movflags", "+faststart",
                            "-c:a", "aac", "-b:a", "256k", "-shortest", str(args.out),
                        ]
                    mux = subprocess.run(mux_cmd, capture_output=True, text=True)
                    if mux.returncode != 0:
                        raise RuntimeError(f"FFmpeg mux failed:\n{mux.stderr[-800:]}")

            elapsed = max(0.001, time.perf_counter() - t0)
            print(f"[ok] Rendered {total_frames} frames in {elapsed:.2f}s ({total_frames/elapsed:.1f} fps) -> {args.out}")
        finally:
            server.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
