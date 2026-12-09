#!/usr/bin/env python3
"""
extract_beats.py - High-precision 100Hz sub-bass kick/snare beat detector and 60Hz bass/RMS envelope extractor.

Computes exact tempo via parabolic-interpolated autocorrelation on sub-bass (35-160Hz) + mid (160-3200Hz)
spectral flux, phase-locks to real drum hits, snaps beats within +-35ms to actual local transients,
and writes `audio_analysis` into `cinema_config.json` (or standalone JSON).
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np


def extract_audio_analysis(audio_path: Path, clip_start: float, clip_end: float) -> dict[str, Any]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg binary not found on PATH.")

    res = subprocess.run(
        [
            ffmpeg, "-v", "error", "-nostdin", "-err_detect", "ignore_err",
            "-i", str(audio_path), "-vn", "-sn", "-dn",
            "-f", "f32le", "-ac", "1", "-acodec", "pcm_f32le", "-ar", "22050", "-",
        ],
        capture_output=True,
    )
    raw_len = len(res.stdout) - (len(res.stdout) % 4)
    if raw_len <= 0:
        raise RuntimeError(f"FFmpeg decode returned empty PCM: {res.stderr.decode('utf-8', 'ignore')[-300:]}")

    y = np.nan_to_num(np.frombuffer(res.stdout[:raw_len], dtype=np.float32).copy())
    sr = 22050
    duration = len(y) / float(sr)
    c0 = max(0.0, clip_start)
    c1 = min(duration, clip_end if clip_end > c0 else duration)

    hop = 220  # ~10ms (100.227 Hz)
    win = 1024
    n_frames = max(1, (len(y) - win) // hop)
    freqs = np.fft.rfftfreq(win, 1.0 / sr)
    bass_mask = (freqs >= 35) & (freqs <= 160)
    mid_mask = (freqs >= 160) & (freqs <= 3200)
    hann = np.hanning(win)

    bass_e = np.zeros(n_frames, dtype=np.float32)
    mid_e = np.zeros(n_frames, dtype=np.float32)
    bass_band_e = np.zeros(n_frames, dtype=np.float32)
    mid_band_e = np.zeros(n_frames, dtype=np.float32)
    rms_e = np.zeros(n_frames, dtype=np.float32)
    for i in range(n_frames):
        seg = y[i * hop : i * hop + win] * hann
        rms_e[i] = float(np.sqrt(np.mean(seg * seg)))
        mag = np.abs(np.fft.rfft(seg))
        b_sq = mag[bass_mask] ** 2
        m_sq = mag[mid_mask] ** 2
        bass_e[i] = float(np.sqrt(np.mean(b_sq)))
        mid_e[i] = float(np.sqrt(np.mean(m_sq)))
        # Parseval band energy (total energy in band, not per-bin average) for true acoustic bass share
        bass_band_e[i] = float(np.sqrt(np.sum(b_sq)))
        mid_band_e[i] = float(np.sqrt(np.sum(m_sq)))

    hz = sr / float(hop)
    times = np.arange(n_frames) / hz

    bass_flux = np.maximum(0.0, np.diff(bass_e, prepend=bass_e[0]))
    mid_flux = np.maximum(0.0, np.diff(mid_e, prepend=mid_e[0]))
    bf_n = bass_flux / (float(np.percentile(bass_flux, 99.5)) + 1e-8)
    mf_n = mid_flux / (float(np.percentile(mid_flux, 99.5)) + 1e-8)
    onset_env = np.clip(0.68 * bf_n + 0.32 * mf_n, 0.0, 1.5)

    clip_mask = (times >= c0) & (times <= c1)
    if not np.any(clip_mask):
        clip_mask = np.ones_like(times, dtype=bool)
    env_c = onset_env[clip_mask] - float(np.mean(onset_env[clip_mask]))
    ac = np.correlate(env_c, env_c, mode="full")[len(env_c) - 1 :]

    min_lag = max(1, int(round(60.0 / 170.0 * hz)))
    max_lag = min(len(ac) - 1, int(round(60.0 / 75.0 * hz)))
    if max_lag > min_lag:
        lags = np.arange(min_lag, max_lag + 1, dtype=np.float64)
        cand_bpms = 60.0 * hz / lags
        # Log-Gaussian perceptual tempo prior centered at 118 BPM (prevents 2/3 & 1/2 subharmonic lock)
        prior = np.exp(-0.5 * (np.log2(cand_bpms / 118.0) / 0.55) ** 2)
        weighted = np.maximum(0.0, ac[min_lag : max_lag + 1]) * prior
        best_lag = min_lag + int(np.argmax(weighted))
        if 0 < best_lag < len(ac) - 1:
            y0, y1, y2 = float(ac[best_lag - 1]), float(ac[best_lag]), float(ac[best_lag + 1])
            denom = y0 - 2.0 * y1 + y2
            delta = 0.5 * (y0 - y2) / denom if abs(denom) > 1e-9 else 0.0
            exact_lag = best_lag + float(np.clip(delta, -0.5, 0.5))
        else:
            exact_lag = float(best_lag)
        beat_period = exact_lag / hz
        bpm = 60.0 / beat_period
    else:
        bpm = 120.0
        beat_period = 0.5

    # Global phase alignment maximizing real onset hits across clip window
    phases = np.linspace(0.0, beat_period, 120, endpoint=False)
    best_phase = 0.0
    best_score = -1.0
    for ph in phases:
        bt = np.arange(c0 + ph, c1, beat_period)
        idxs = np.clip(np.round(bt * hz).astype(int), 0, n_frames - 1)
        score = float(sum(float(np.max(onset_env[max(0, ix - 1) : min(n_frames, ix + 2)])) for ix in idxs))
        if score > best_score:
            best_score = score
            best_phase = float(ph)

    # Snap beats within +-35ms to actual local drum transient & compute true bass-kick punch
    lo_t = max(0.0, c0 - 2.0)
    hi_t = min(duration, c1 + 2.0)
    raw_beats = np.arange(best_phase, hi_t + beat_period, beat_period)
    win_r = max(1, int(round(0.035 * hz)))
    bg_r = max(4, int(round(0.25 * hz)))
    bass_ref = float(np.percentile(bass_e[clip_mask], 98)) + 1e-8
    bf_mean_clip = float(np.mean(bass_flux[clip_mask])) + 1e-8
    sub_share_arr = bass_band_e / (bass_band_e + mid_band_e + 1e-8)

    beat_events: list[dict[str, Any]] = []
    clip_kicks: list[float] = []
    for bt in raw_beats:
        if bt < lo_t or bt > hi_t:
            continue
        center = int(round(bt * hz))
        if center < 0 or center >= n_frames:
            continue
        lo = max(0, center - win_r)
        hi = min(n_frames, center + win_r + 1)
        if lo >= hi:
            continue
        local = onset_env[lo:hi]
        peak_off = int(np.argmax(local))
        peak_val = float(local[peak_off])
        snapped_t = float((lo + peak_off) / hz) if peak_val > 0.18 else float(bt)

        # True percussive sub-bass kick score (0..1): requires BOTH low-end Parseval energy AND sharp transient attack
        local_bf_peak = float(np.max(bass_flux[lo:hi]))
        bg_lo = max(0, center - bg_r)
        bg_hi = min(n_frames, center + bg_r + 1)
        local_bf_mean = float(np.mean(bass_flux[bg_lo:bg_hi])) + 1e-8
        bf_contrast = local_bf_peak / max(local_bf_mean, bf_mean_clip * 0.50)
        # Normalized sharp transient factor (smooth chords ~1.0-1.9; real pop kicks ~2.4-5.5; EDM kicks 7+)
        sharpness = float(np.clip((bf_contrast - 1.6) / 3.2, 0.0, 1.0))

        # Local bass level & true Parseval sub-bass band share (35-160Hz vs 35-3200Hz)
        local_bass_peak = float(np.max(bass_e[lo:hi]))
        bass_lvl = float(np.clip(local_bass_peak / bass_ref, 0.0, 1.0))
        local_sub_share = float(np.max(sub_share_arr[lo:hi]))
        # Acoustic piano/guitar/vocal ~0.05-0.22; dreamy/lo-fi ~0.22-0.38; pop/EDM kick ~0.42-0.85
        sub_dom = float(np.clip((local_sub_share - 0.18) / 0.36, 0.0, 1.0))

        # Combine into true kick score (0 = no kick / soft melodic bar, 1 = heavy punchy kick)
        kick_score = float(np.clip(sharpness * (0.35 + 0.65 * bass_lvl) * (0.10 + 0.90 * sub_dom), 0.0, 1.0))

        # Overall musical beat strength (tracks melody/snare/groove too, can drop low during silence)
        strength = float(np.clip(0.18 + 0.52 * min(1.0, peak_val) + 0.30 * bass_lvl, 0.10, 1.0))
        beat_events.append({
            "t": round(snapped_t, 4),
            "s": round(strength, 3),
            "k": round(kick_score, 3),
            "idx": len(beat_events),
        })
        if c0 <= snapped_t <= c1:
            clip_kicks.append(kick_score)

    # Clip-level bass/percussion profile -> auto-selects non-jedag-jedug FX for low-bass/acoustic tracks!
    # Use p85 of per-beat kicks so songs with a quiet verse + real bass-drop chorus still get kick-gated 'subtle'
    # (the quiet verse stays automatically smooth via per-beat kick gating!).
    clip_sub_share = float(np.percentile(sub_share_arr[clip_mask], 80))
    clip_bf_crest = float(np.percentile(bass_flux[clip_mask], 96) / bf_mean_clip)
    crest_norm = float(np.clip((clip_bf_crest - 2.6) / 7.5, 0.0, 1.0))
    kick_arr = np.array(clip_kicks, dtype=np.float32) if clip_kicks else np.zeros(1, dtype=np.float32)
    kick_density = float(np.mean(kick_arr >= 0.30))
    kick_peak = float(np.percentile(kick_arr, 85))
    sub_norm = float(np.clip((clip_sub_share - 0.18) / 0.42, 0.0, 1.0))

    bass_punch_score = float(np.clip(
        0.42 * kick_peak + 0.18 * kick_density + 0.18 * crest_norm + 0.22 * sub_norm,
        0.0, 1.0,
    ))
    if bass_punch_score < 0.24:
        rec_fx = "breathe"
        vibe_desc = "acoustic / ballad / minimal bass -> warm vocal-RMS breathing glow (no jedag-jedug)"
    elif bass_punch_score < 0.40 or kick_density < 0.10:
        rec_fx = "shimmer"
        vibe_desc = "dreamy / melodic / soft groove -> optical shimmer & harmonic bloom (no harsh punch)"
    elif bass_punch_score < 0.78:
        rec_fx = "subtle"
        vibe_desc = "pop / synth-pop / groovy kick -> subtle kick-gated 'dug' micro-pulse"
    else:
        rec_fx = "medium"
        vibe_desc = "heavy bass / EDM / phonk drop -> crisp kick-gated bass 'dug'"

    music_profile = {
        "bass_punch_score": round(bass_punch_score, 3),
        "kick_density": round(kick_density, 3),
        "bass_share_p75": round(clip_sub_share, 3),
        "bass_crest": round(clip_bf_crest, 2),
        "recommended_fx_mode": rec_fx,
        "description": vibe_desc,
    }

    # 60Hz continuous normalized bass & RMS envelope
    t60 = np.arange(lo_t, hi_t, 1.0 / 60.0)
    bass_norm = np.clip(bass_e / (float(np.percentile(bass_e[clip_mask], 99)) + 1e-8), 0.0, 1.0)
    rms_norm = np.clip(rms_e / (float(np.percentile(rms_e[clip_mask], 99)) + 1e-8), 0.0, 1.0)
    bass_60 = np.interp(t60, times, bass_norm)
    rms_60 = np.interp(t60, times, rms_norm)

    # Auto-detect highest-energy highlight/reff sub-window inside [c0, c1] (~40% of clip duration)
    clip_len = max(1.0, c1 - c0)
    hl_len = min(clip_len * 0.45, max(8.0, clip_len * 0.38))
    best_hl_start, best_hl_score = c0 + clip_len * 0.35, -1.0
    step_s = 0.5
    cur_t = c0 + min(3.0, clip_len * 0.12)
    end_limit = max(cur_t, c1 - hl_len - 2.5)
    while cur_t <= end_limit:
        mask_w = (t60 >= cur_t) & (t60 <= cur_t + hl_len)
        if np.any(mask_w):
            sc = float(np.mean(0.55 * rms_60[mask_w] + 0.45 * bass_60[mask_w]))
            if sc > best_hl_score:
                best_hl_score = sc
                best_hl_start = cur_t
        cur_t += step_s

    # Auto-Director energy timeline: segment clip into calm / build / drop / resolve arcs (~2.5s windows)
    win_sec = 2.5
    raw_segs: list[dict[str, Any]] = []
    seg_t = c0
    while seg_t < c1 - 0.4:
        seg_end = min(c1, seg_t + win_sec)
        m_e = (t60 >= seg_t) & (t60 <= seg_end)
        seg_e = float(np.mean(rms_60[m_e])) if np.any(m_e) else 0.3
        seg_b = float(np.mean(bass_60[m_e])) if np.any(m_e) else 0.2
        seg_ks = [b["k"] for b in beat_events if seg_t <= b["t"] <= seg_end]
        seg_kd = float(np.mean([k >= 0.30 for k in seg_ks])) if seg_ks else 0.0
        raw_segs.append({"start": seg_t, "end": seg_end, "energy": seg_e, "bass": seg_b, "kick_density": seg_kd})
        seg_t = seg_end

    if raw_segs:
        e_vals = np.array([s["energy"] for s in raw_segs], dtype=np.float32)
        e_hi = float(np.percentile(e_vals, 70))
        e_lo = float(np.percentile(e_vals, 35))
        for idx_s, s in enumerate(raw_segs):
            next_e = raw_segs[idx_s + 1]["energy"] if idx_s + 1 < len(raw_segs) else s["energy"]
            if s["start"] >= c1 - 4.0 and s["energy"] <= e_hi:
                phase = "resolve"
            elif s["energy"] >= max(0.52, e_hi) or s["kick_density"] >= 0.45:
                phase = "drop"
            elif next_e > s["energy"] + 0.08 or (s["energy"] > e_lo and s["energy"] < e_hi):
                phase = "build"
            else:
                phase = "calm"
            s["phase"] = phase

        director_timeline: list[dict[str, Any]] = []
        for s in raw_segs:
            if director_timeline and director_timeline[-1]["phase"] == s["phase"]:
                prev = director_timeline[-1]
                prev["end"] = round(s["end"], 2)
                prev["energy"] = round(0.5 * (prev["energy"] + s["energy"]), 3)
                prev["kick_density"] = round(0.5 * (prev["kick_density"] + s["kick_density"]), 3)
            else:
                director_timeline.append({
                    "start": round(s["start"], 2),
                    "end": round(s["end"], 2),
                    "phase": s["phase"],
                    "energy": round(s["energy"], 3),
                    "kick_density": round(s["kick_density"], 3),
                })
    else:
        director_timeline = []

    return {
        "duration_sec": round(duration, 3),
        "bpm": round(bpm, 2),
        "beat_period": round(beat_period, 5),
        "music_profile": music_profile,
        "director_timeline": director_timeline,
        "auto_reff": {
            "start": round(best_hl_start, 2),
            "end": round(min(c1 - 1.5, best_hl_start + hl_len), 2),
        },
        "beats": [b["t"] for b in beat_events],
        "beat_events": beat_events,
        "energy_envelope": [
            {"t": round(float(tt), 4), "e": round(float(ee), 3), "b": round(float(bb), 3)}
            for tt, ee, bb in zip(t60, rms_60, bass_60)
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract 100Hz kick/snare beats and 60Hz bass curve.")
    parser.add_argument("--audio", type=Path, required=True, help="Audio file path.")
    parser.add_argument("--clip-start", type=float, default=0.0, help="Clip start time (seconds).")
    parser.add_argument("--clip-end", type=float, default=0.0, help="Clip end time (0 = full track).")
    parser.add_argument("--config", type=Path, help="Existing cinema_config.json to update in-place.")
    parser.add_argument("--out", type=Path, help="Output JSON path (when not updating --config).")
    args = parser.parse_args()

    if not args.audio.exists():
        print(f"[error] Audio file not found: {args.audio}", file=sys.stderr)
        return 1

    c_start, c_end = args.clip_start, args.clip_end
    if args.config and args.config.exists():
        cfg = json.loads(args.config.read_text(encoding="utf-8"))
        if c_start == 0.0 and "clip_start" in cfg.get("track", {}):
            c_start = float(cfg["track"]["clip_start"])
        if c_end == 0.0 and "clip_end" in cfg.get("track", {}):
            c_end = float(cfg["track"]["clip_end"])
    else:
        cfg = None

    analysis = extract_audio_analysis(args.audio, c_start, c_end)
    mp = analysis.get("music_profile", {})
    if cfg is not None and args.config is not None:
        cfg["audio_analysis"] = analysis
        target = args.out or args.config
        target.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
        print(
            f"[ok] Updated {target} | BPM={analysis['bpm']} | "
            f"bass_punch={mp.get('bass_punch_score')} -> fx={mp.get('recommended_fx_mode')} "
            f"({len(analysis['beat_events'])} beats, {len(analysis['energy_envelope'])} 60Hz samples)"
        )
    else:
        out_path = args.out or Path("audio_analysis.json")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(analysis, indent=2, ensure_ascii=False), encoding="utf-8")
        print(
            f"[ok] Wrote {out_path} | BPM={analysis['bpm']} | "
            f"bass_punch={mp.get('bass_punch_score')} -> fx={mp.get('recommended_fx_mode')} "
            f"({len(analysis['beat_events'])} beats)"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
