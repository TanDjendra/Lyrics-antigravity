#!/usr/bin/env python3
"""
sfx_mixer.py - Procedural stereo cinematic SFX synthesizer for code-lyric-cinema.

Generates clean, copyright-free studio sound design (stereo air-whoosh + sub-thump for `hero_lift`
snap-backs, and subtle glassy tactile ticks for `element_cascade` items) directly from `cinema_config.json`
events[], writing a 48kHz stereo WAV ready for FFmpeg mixing over the song clip.
"""

from __future__ import annotations

import wave
from pathlib import Path
from typing import Any

import numpy as np


def _bandpass_noise_fft(n: int, sr: int, f_lo: float, f_hi: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    noise = rng.standard_normal(n).astype(np.float64)
    spec = np.fft.rfft(noise)
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    # Smooth raised-cosine band mask for silky air whoosh (zero harsh metallic ringing)
    mask = np.zeros_like(freqs)
    lo_edge = max(20.0, f_lo * 0.55)
    hi_edge = min(sr * 0.48, f_hi * 1.45)
    in_core = (freqs >= f_lo) & (freqs <= f_hi)
    mask[in_core] = 1.0
    lo_ramp = (freqs >= lo_edge) & (freqs < f_lo)
    if np.any(lo_ramp):
        mask[lo_ramp] = 0.5 * (1.0 - np.cos(np.pi * (freqs[lo_ramp] - lo_edge) / max(1.0, f_lo - lo_edge)))
    hi_ramp = (freqs > f_hi) & (freqs <= hi_edge)
    if np.any(hi_ramp):
        mask[hi_ramp] = 0.5 * (1.0 + np.cos(np.pi * (freqs[hi_ramp] - f_hi) / max(1.0, hi_edge - f_hi)))
    # Slight pink tilt (-3dB/oct) for warm cinema air
    pink = 1.0 / np.sqrt(np.maximum(freqs, 60.0) / 240.0)
    out = np.fft.irfft(spec * mask * pink, n=n)
    mx = float(np.max(np.abs(out))) + 1e-9
    return out / mx


def _synth_whoosh(sr: int, duration: float = 0.72, gain: float = 0.34, seed: int = 101) -> tuple[np.ndarray, np.ndarray]:
    """
    Studio cinema air-whoosh + subtle sub-air snap-back:
    Low rumble builds -> bright airy mid-high sweep peaks at ~68% -> fast silky tail.
    """
    n = max(64, int(round(duration * sr)))
    t = np.linspace(0.0, 1.0, n, endpoint=False)

    # 3 overlapping filtered noise bands crossfaded across time to emulate a real filter sweep
    low_band = _bandpass_noise_fft(n, sr, 90.0, 420.0, seed)
    mid_band = _bandpass_noise_fft(n, sr, 320.0, 1650.0, seed + 17)
    air_band = _bandpass_noise_fft(n, sr, 1100.0, 4800.0, seed + 37)

    # Asymmetric cinema envelope: smooth rise to peak at u=0.68, brisk snap tail
    peak_u = 0.68
    env = np.where(
        t < peak_u,
        np.power(t / peak_u, 1.85),
        np.power(np.maximum(0.0, 1.0 - (t - peak_u) / (1.0 - peak_u)), 1.55),
    )
    low_w = np.sin(np.pi * np.clip(t * 1.15, 0.0, 1.0))
    mid_w = np.exp(-((t - 0.56) / 0.24) ** 2)
    air_w = np.exp(-((t - 0.70) / 0.16) ** 2)

    body = (0.48 * low_band * low_w + 0.62 * mid_band * mid_w + 0.55 * air_band * air_w) * env

    # Subtle sub-air impact thump right at peak_u (feels like the lifted lyric snapping back into the IDE!)
    t_sec = t * duration
    hit_t = peak_u * duration
    dt_hit = np.maximum(0.0, t_sec - hit_t)
    hit_mask = t_sec >= hit_t
    f_drop = 115.0 * np.exp(-dt_hit * 14.0) + 44.0
    sub_phase = 2.0 * np.pi * np.cumsum(f_drop) / sr
    sub_hit = np.where(hit_mask, np.sin(sub_phase) * np.exp(-dt_hit * 13.5) * np.minimum(1.0, dt_hit / 0.008), 0.0)

    mono = body + 0.28 * sub_hit
    mx = float(np.max(np.abs(mono))) + 1e-9
    mono = (mono / mx) * gain

    # Gentle stereo pan sweep (left -> center -> right) for 3D cinema width
    pan = 0.22 + 0.56 * t
    left = mono * np.cos(pan * np.pi * 0.5)
    right = mono * np.sin(pan * np.pi * 0.5)
    return left, right


def _synth_soft_riser(sr: int, duration: float = 1.4, gain: float = 0.14, seed: int = 211) -> tuple[np.ndarray, np.ndarray]:
    """Subtle ethereal air swell when a hero word lifts out of the editor."""
    n = max(64, int(round(duration * sr)))
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    air = _bandpass_noise_fft(n, sr, 420.0, 2600.0, seed)
    env = np.sin(np.pi * t) ** 1.6
    mono = air * env * gain
    return mono * 0.72, mono * 0.72


def _synth_glass_pop(sr: int, idx: int = 0, gain: float = 0.13) -> tuple[np.ndarray, np.ndarray]:
    """Ultra-clean glassy UI pop/shimmer (subtle & musical)."""
    duration = 0.14
    n = max(32, int(round(duration * sr)))
    t = np.linspace(0.0, duration, n, endpoint=False)
    base_freqs = [660.0, 784.0, 988.0, 1175.0, 1318.0]
    f0 = base_freqs[idx % len(base_freqs)]
    env = np.minimum(1.0, t / 0.004) * np.exp(-t * 28.0)
    tone = (0.72 * np.sin(2.0 * np.pi * f0 * t) + 0.28 * np.sin(2.0 * np.pi * (f0 * 2.0) * t)) * env
    air = _bandpass_noise_fft(n, sr, 1800.0, 5200.0, 300 + idx * 13) * np.exp(-t * 42.0) * 0.35
    mono = (tone + air) * gain
    pans = [0.32, 0.50, 0.68]
    pan = pans[idx % len(pans)]
    return mono * np.cos(pan * np.pi * 0.5), mono * np.sin(pan * np.pi * 0.5)


def _synth_foley(sr: int, kind: str, duration: float = 0.95, gain: float = 0.28, seed: int = 600) -> tuple[np.ndarray, np.ndarray]:
    """
    Procedural stereo ambient foley SFX library for visual_sequence items:
      - wind_earth / land : warm highland breeze + grounded low earth swell
      - ocean_wave / sea  : rolling ocean surf wash + frothy sea spray crest
      - sky_shimmer / sky : high-altitude ethereal breeze + crystalline aurora harmonic shimmer
      - rain              : soft rainfall wash + delicate droplet sparkle
      - fire              : warm ember crackle + rising flame whoosh
      - thunder           : deep distant rolling sub-rumble
    """
    k = kind.lower().strip()
    n = max(64, int(round(duration * sr)))
    t = np.linspace(0.0, 1.0, n, endpoint=False)
    t_sec = t * duration

    if k in ("wind_earth", "land", "earth", "forest", "wind"):
        # Warm earthy breeze sweeping across highland grass + soft grounded bass hum
        low_gust = _bandpass_noise_fft(n, sr, 85.0, 340.0, seed)
        leaf_air = _bandpass_noise_fft(n, sr, 380.0, 1350.0, seed + 11)
        env = np.sin(np.pi * np.clip(t, 0.0, 1.0)) ** 1.35
        swell = 0.65 + 0.35 * np.sin(np.pi * np.clip(t * 1.4, 0.0, 1.0))
        # Subtle warm low earth pulse at onset
        sub = np.sin(2.0 * np.pi * (68.0 * np.exp(-t_sec * 1.8) + 42.0) * t_sec) * np.exp(-t_sec * 4.5) * np.minimum(1.0, t_sec / 0.04)
        left = (0.55 * low_gust + 0.50 * leaf_air * swell + 0.24 * sub) * env
        right = (0.50 * _bandpass_noise_fft(n, sr, 95.0, 380.0, seed + 23) + 0.54 * leaf_air * swell + 0.24 * sub) * env
    elif k in ("ocean_wave", "sea", "ocean", "water", "wave"):
        # Rolling ocean surf: low tide swell builds -> frothy mid-high wave crash -> silky receding foam
        tide = _bandpass_noise_fft(n, sr, 70.0, 320.0, seed)
        foam_l = _bandpass_noise_fft(n, sr, 420.0, 3400.0, seed + 17)
        foam_r = _bandpass_noise_fft(n, sr, 460.0, 3600.0, seed + 29)
        spray = _bandpass_noise_fft(n, sr, 2000.0, 6200.0, seed + 41)
        crest = np.exp(-((t - 0.42) / 0.24) ** 2)
        recede = np.sin(np.pi * t) ** 1.15
        tide_env = np.sin(np.pi * np.clip(t * 1.1, 0.0, 1.0)) ** 1.4
        left = 0.48 * tide * tide_env + 0.68 * foam_l * (0.45 * recede + 0.55 * crest) + 0.28 * spray * crest
        right = 0.48 * tide * tide_env + 0.68 * foam_r * (0.45 * recede + 0.55 * crest) + 0.28 * spray * crest
    elif k in ("sky_shimmer", "sky", "aurora", "stars", "cosmos", "heaven"):
        # Pure organic high-altitude open-sky wind & rising cloud-air swell (ZERO metallic bell/cling!)
        cloud_mid_l = _bandpass_noise_fft(n, sr, 260.0, 1150.0, seed)
        cloud_mid_r = _bandpass_noise_fft(n, sr, 290.0, 1220.0, seed + 13)
        high_air_l = _bandpass_noise_fft(n, sr, 1050.0, 3900.0, seed + 29)
        high_air_r = _bandpass_noise_fft(n, sr, 1150.0, 4200.0, seed + 43)
        # Smooth upward filter sweep: grounded cloud air -> vast airy open sky -> silky fade
        rise_env = np.power(np.clip(t, 0.0, 1.0), 0.85) * np.power(np.clip(1.0 - t, 0.0, 1.0), 1.35)
        rise_env = rise_env / (float(np.max(rise_env)) + 1e-9)
        mid_w = np.exp(-((t - 0.30) / 0.28) ** 2)
        air_w = np.exp(-((t - 0.56) / 0.30) ** 2)
        # Subtle airy stereo width expansion (feels like opening into an expansive sky)
        pan_w = 0.78 + 0.22 * np.sin(np.pi * t)
        left = (0.58 * cloud_mid_l * mid_w + 0.68 * high_air_l * air_w) * rise_env * pan_w
        right = (0.58 * cloud_mid_r * mid_w + 0.68 * high_air_r * air_w) * rise_env * pan_w
    elif k == "rain":
        r_l = _bandpass_noise_fft(n, sr, 900.0, 6200.0, seed)
        r_r = _bandpass_noise_fft(n, sr, 950.0, 6400.0, seed + 13)
        env = np.sin(np.pi * t) ** 0.85
        left, right = r_l * env, r_r * env
    elif k == "fire":
        flame = _bandpass_noise_fft(n, sr, 120.0, 950.0, seed)
        crackle = _bandpass_noise_fft(n, sr, 2400.0, 7200.0, seed + 7)
        rng = np.random.default_rng(seed + 99)
        pops = (rng.random(n) > 0.9975).astype(np.float64) * 3.5
        env = np.sin(np.pi * t) ** 1.1
        left = (0.65 * flame + 0.35 * crackle * (0.3 + pops)) * env
        right = (0.65 * flame + 0.35 * _bandpass_noise_fft(n, sr, 2200.0, 7000.0, seed + 21) * (0.3 + pops)) * env
    elif k == "thunder":
        rumble = _bandpass_noise_fft(n, sr, 35.0, 190.0, seed)
        env = np.minimum(1.0, t / 0.12) * np.exp(-t * 2.4)
        left, right = rumble * env, _bandpass_noise_fft(n, sr, 38.0, 210.0, seed + 31) * env
    else:
        return _synth_glass_pop(sr, idx=seed % 5, gain=gain * 0.5)

    mx = max(float(np.max(np.abs(left))), float(np.max(np.abs(right)))) + 1e-9
    return (left / mx) * gain, (right / mx) * gain


def _synth_keyclick(sr: int, seed: int = 700, gain: float = 0.085) -> tuple[np.ndarray, np.ndarray]:
    """Subtle, warm PBT mechanical keyboard 'thock' keyclick for quiet intro/verse ASMR typing."""
    rng = np.random.default_rng(seed)
    duration = 0.022
    n = max(16, int(round(duration * sr)))
    t = np.linspace(0.0, duration, n, endpoint=False)
    pitch_j = float(rng.uniform(0.92, 1.09))
    # Warm PBT bottom-out thock (230Hz) + tiny crisp switch click (2500Hz)
    thock = np.sin(2.0 * np.pi * (235.0 * pitch_j) * t) * np.exp(-t * 210.0)
    click = _bandpass_noise_fft(n, sr, 1800.0 * pitch_j, 4800.0 * pitch_j, seed + 5) * np.exp(-t * 360.0)
    mono = (0.72 * thock + 0.42 * click) * np.minimum(1.0, t / 0.0008)
    mx = float(np.max(np.abs(mono))) + 1e-9
    mono = (mono / mx) * gain * float(rng.uniform(0.82, 1.05))
    pan = float(rng.uniform(0.42, 0.58))
    return mono * np.cos(pan * np.pi * 0.5), mono * np.sin(pan * np.pi * 0.5)


def _synth_glitch_thud(sr: int, duration: float = 0.28, gain: float = 0.34, seed: int = 800) -> tuple[np.ndarray, np.ndarray]:
    """Crisp cinema drop sub-thud + brief digital air glitch."""
    n = max(64, int(round(duration * sr)))
    t = np.linspace(0.0, duration, n, endpoint=False)
    f_sub = 130.0 * np.exp(-t * 22.0) + 42.0
    sub = np.sin(2.0 * np.pi * np.cumsum(f_sub) / sr) * np.exp(-t * 14.0) * np.minimum(1.0, t / 0.004)
    z_l = _bandpass_noise_fft(n, sr, 1400.0, 6200.0, seed) * np.exp(-t * 32.0) * 0.45
    z_r = _bandpass_noise_fft(n, sr, 1600.0, 6600.0, seed + 13) * np.exp(-t * 32.0) * 0.45
    left = sub + z_l
    right = sub + z_r
    mx = max(float(np.max(np.abs(left))), float(np.max(np.abs(right)))) + 1e-9
    return (left / mx) * gain, (right / mx) * gain


def build_sfx_track(cfg: dict[str, Any], clip_start: float, clip_dur: float, out_wav: Path, sr: int = 48000) -> bool:
    """
    Scan `cfg['events']` and synthesize all requested SFX into `out_wav`.
    Returns True if at least one SFX event was synthesized, else False.
    """
    events = cfg.get("events") or []
    lines = cfg.get("lines") or []
    motion = cfg.get("motion") or {}
    keyclick_mode = motion.get("keyclick_sfx", "quiet_only")
    has_keyclicks = keyclick_mode not in (False, "off", "none", "")
    if not events and not any(ln.get("lift") for ln in lines) and not has_keyclicks:
        return False

    total_samples = max(1, int(round(clip_dur * sr)))
    left = np.zeros(total_samples, dtype=np.float64)
    right = np.zeros(total_samples, dtype=np.float64)
    has_any = False

    def _mix_at(rel_t: float, s_l: np.ndarray, s_r: np.ndarray) -> None:
        nonlocal has_any
        idx0 = int(round(rel_t * sr))
        if idx0 >= total_samples or idx0 + len(s_l) <= 0:
            return
        src0 = max(0, -idx0)
        dst0 = max(0, idx0)
        length = min(len(s_l) - src0, total_samples - dst0)
        if length <= 0:
            return
        left[dst0 : dst0 + length] += s_l[src0 : src0 + length]
        right[dst0 : dst0 + length] += s_r[src0 : src0 + length]
        has_any = True

    # 1) In-editor 3D Line Lift (`line.lift`) -> soft lift air swell + stereo WHOOSH snap-back!
    for li, ln in enumerate(lines):
        lf = ln.get("lift")
        if not lf or lf.get("whoosh_sfx", True) is False:
            continue
        lf_at = float(lf.get("at", ln.get("start", 0.0)))
        lf_end = float(lf.get("end", ln.get("end", lf_at + 2.5)))
        sl, sr_a = _synth_soft_riser(sr, duration=min(1.0, max(0.45, (lf_end - lf_at) * 0.35)), gain=0.14, seed=50 + li * 7)
        _mix_at(lf_at - clip_start, sl, sr_a)
        whoosh_dur = float(lf.get("whoosh_dur", 0.72))
        whoosh_gain = float(lf.get("whoosh_gain", 0.42))
        wl, wr = _synth_whoosh(sr, duration=whoosh_dur, gain=whoosh_gain, seed=150 + li * 13)
        _mix_at((lf_end - whoosh_dur * 0.82) - clip_start, wl, wr)

    # 2) Timeline events (`visual_sequence`, `whoosh`, etc.)
    for ev_i, ev in enumerate(events):
        etype = str(ev.get("type", "")).lower()
        if etype in ("visual_sequence", "element_cascade"):
            items = ev.get("items") or []
            ev_end = float(ev.get("end", 0.0))
            for j, it in enumerate(items):
                it_at = float(it.get("at", ev.get("at", 0.0)))
                next_at = float(items[j + 1].get("at", ev_end)) if j + 1 < len(items) else ev_end
                seg_dur = max(0.55, min(1.8, (next_at - it_at) + 0.28))
                sfx_kind = str(it.get("sfx", "")).strip()
                if sfx_kind:
                    fl, fr = _synth_foley(
                        sr,
                        sfx_kind,
                        duration=seg_dur,
                        gain=float(it.get("sfx_gain", ev.get("sfx_gain", 0.34))),
                        seed=600 + ev_i * 31 + j * 17,
                    )
                    _mix_at(it_at - clip_start, fl, fr)
                elif ev.get("chime_sfx", True) is not False:
                    pl, pr = _synth_glass_pop(sr, idx=j, gain=float(ev.get("chime_gain", 0.13)))
                    _mix_at(it_at - clip_start, pl, pr)
            if ev.get("whoosh_out", False):
                wl, wr = _synth_whoosh(sr, duration=0.56, gain=0.24, seed=400 + ev_i * 11)
                _mix_at((ev_end - 0.44) - clip_start, wl, wr)

        elif etype == "whoosh":
            ev_at = float(ev.get("at", 0.0))
            wl, wr = _synth_whoosh(sr, duration=float(ev.get("dur", 0.68)), gain=float(ev.get("gain", 0.36)), seed=500 + ev_i * 23)
            _mix_at(ev_at - clip_start, wl, wr)

        elif etype == "glitch_cut":
            if ev.get("sfx", True) is not False:
                ev_at = float(ev.get("at", 0.0))
                gl, gr = _synth_glitch_thud(sr, duration=float(ev.get("dur", 0.28)), gain=float(ev.get("gain", 0.32)), seed=800 + ev_i * 17)
                _mix_at(ev_at - clip_start, gl, gr)

        elif etype == "tab_switch":
            if ev.get("whoosh_sfx", True) is not False:
                ev_at = float(ev.get("at", 0.0))
                kl, kr = _synth_keyclick(sr, seed=710 + ev_i * 11, gain=0.14)
                _mix_at(ev_at - clip_start, kl, kr)
                wl, wr = _synth_whoosh(sr, duration=0.42, gain=0.22, seed=750 + ev_i * 19)
                _mix_at((ev_at - 0.14) - clip_start, wl, wr)

        elif etype == "terminal_burst":
            if ev.get("whoosh_sfx", True) is not False:
                ev_at = float(ev.get("at", 0.0))
                ev_end = float(ev.get("end", ev_at + 2.0))
                wl1, wr1 = _synth_whoosh(sr, duration=0.45, gain=0.22, seed=860 + ev_i * 7)
                _mix_at((ev_at - 0.18) - clip_start, wl1, wr1)
                wl2, wr2 = _synth_whoosh(sr, duration=0.52, gain=0.28, seed=890 + ev_i * 11)
                _mix_at((ev_end - 0.32) - clip_start, wl2, wr2)

        elif etype == "find_replace":
            if ev.get("sfx", True) is not False:
                rep_at = float(ev.get("replaceAt", ev.get("at", 0.0)))
                pl, pr = _synth_glass_pop(sr, idx=2, gain=0.14)
                _mix_at(rep_at - clip_start, pl, pr)

    # 3) Subtle mechanical keyboard ASMR keyclicks during quiet intro/verse/pre sections
    if has_keyclicks:
        kc_gain = float(motion.get("keyclick_gain", 0.075))
        click_seed = 900
        for ln in lines:
            if ln.get("blank") or not ln.get("text"):
                continue
            role = str(ln.get("role", "verse")).lower()
            if keyclick_mode == "quiet_only" and role not in ("intro", "verse", "pre", "break"):
                continue
            l0 = float(ln.get("start", 0.0))
            l1 = float(ln.get("end", l0 + 1.0))
            span = max(0.2, l1 - l0)
            # Space tasteful keyclicks ~every 0.11-0.14s (realistic rhythmic typing, never machine-gun noise)
            n_clicks = max(2, min(14, int(span / 0.125)))
            for k_i in range(n_clicks):
                ct = l0 + (k_i / max(1, n_clicks)) * span * 0.92
                kl, kr = _synth_keyclick(sr, seed=click_seed, gain=kc_gain)
                _mix_at(ct - clip_start, kl, kr)
                click_seed += 1

    if not has_any:
        return False

    # Soft tanh limiter so SFX never clips
    left = np.tanh(left)
    right = np.tanh(right)
    interleaved = np.empty(total_samples * 2, dtype=np.int16)
    interleaved[0::2] = np.clip(left * 32767.0, -32768, 32767).astype(np.int16)
    interleaved[1::2] = np.clip(right * 32767.0, -32768, 32767).astype(np.int16)

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(interleaved.tobytes())
    return True
