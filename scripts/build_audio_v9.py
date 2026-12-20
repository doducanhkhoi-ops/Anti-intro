"""Breakthrough v9 Sonic Identity: 'Obsidian Luxury Portal' (6.80s, 48kHz Stereo PCM WAV).
Built from luxury-tech sonic branding & Denis Villeneuve sci-fi sound design principles
(Blade Runner 2049 CS-80 analog monolith + bowed Chladni metal + true time-reversed glass
reverb + tactile magnetic latch â€” ZERO action lasers, ZERO drum kicks, ZERO MIDI horns):

Frame-locked to splash.html:
  - 0.04 -> 0.56s (peak 0.38s): Horizon spark -> reverse silk breath & delicate brushed glass opening L<->R
  - 0.46 -> 2.18s (2.9 rad/s orbit -> tighten): Bowed titanium plate & subtle Shepard pull sweeping with comets
  - 1.18 -> 2.18s (apex collision): True reverse glass reverb pulling inward -> tactile magnetic lock + golden bloom at 2.18s
  - 2.18 -> 3.48s: Wide, organic CS-80 detuned analog monolith (saturation BEFORE dynamic filter!) floating in zero-G
  - 3.48 -> 3.84s (recoil 1.00->0.93): Weaponized reverse crystal suction + 45ms breathless gravity pocket
  - 3.84 -> 4.82s (diveT^3.2 -> whiteOut): Controlled chest sub-drop + smooth air-displacement portal + luminous Em9 glass wash
  - 4.65 -> 6.76s: 3.4s Dark Cinema Hall Reverb dissolving seamlessly into silence.

Preview ONLY: writes assets/intro-sfx-v9.wav without altering live install.
"""

import math
import wave
from pathlib import Path
import numpy as np

OUT_WAV = Path(__file__).resolve().parent.parent / "assets" / "intro-sfx-v9.wav"
SR = 48000
DUR = 6.80


def smoothstep(t: np.ndarray, a: float, b: float) -> np.ndarray:
    x = np.clip((t - a) / max(b - a, 1e-6), 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def smootherstep(t: np.ndarray, a: float, b: float) -> np.ndarray:
    x = np.clip((t - a) / max(b - a, 1e-6), 0.0, 1.0)
    return x * x * x * (x * (x * 6.0 - 15.0) + 10.0)


def env_bell(t: np.ndarray, a: float, pin: float, pout: float, b: float) -> np.ndarray:
    return smoothstep(t, a, pin) * (1.0 - smoothstep(t, pout, b))


def lowpass_fft(sig: np.ndarray, cutoff_hz: float, order: float = 2.0) -> np.ndarray:
    n = len(sig)
    spec = np.fft.rfft(sig)
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    resp = 1.0 / np.sqrt(1.0 + (freqs / max(cutoff_hz, 15.0)) ** (2.0 * order))
    return np.fft.irfft(spec * resp, n=n)


def bandpass_fft(sig: np.ndarray, center_hz: float, q: float = 1.8) -> np.ndarray:
    n = len(sig)
    spec = np.fft.rfft(sig)
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    bw = max(center_hz / max(q, 0.2), 18.0)
    resp = np.exp(-0.5 * ((freqs - center_hz) / bw) ** 2)
    return np.fft.irfft(spec * resp, n=n)


def pink_noise(n: int, rng) -> np.ndarray:
    spec = np.fft.rfft(rng.standard_normal(n))
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    sig = np.fft.irfft(spec / (np.maximum(freqs, 18.0) ** 0.55), n=n)
    sig /= max(float(np.std(sig)), 1e-9)
    return sig


def convolve_hall(stereo: np.ndarray, rng, rt60: float = 3.2, pre_delay_ms: float = 72.0, wet: float = 0.48) -> np.ndarray:
    """True dense diffused luxury cinema hall IR (zero slapback chatter)."""
    n = len(stereo)
    ir_len = int(SR * 3.4)
    n_fft = 1 << int(math.ceil(math.log2(n + ir_len)))
    pre = int(SR * pre_delay_ms / 1000.0)
    ir = np.zeros((ir_len, 2), dtype=np.float64)

    t_ir = np.arange(ir_len - pre, dtype=np.float64) / SR
    decay = np.exp(-6.9078 * t_ir / max(rt60, 0.4))
    onset = 1.0 - np.exp(-t_ir / 0.042)
    env = decay * onset

    tail_l = rng.standard_normal(ir_len - pre) * env
    tail_r = rng.standard_normal(ir_len - pre) * env
    freqs_ir = np.fft.rfftfreq(len(tail_l), d=1.0 / SR)
    damping = (1.0 / np.sqrt(1.0 + (freqs_ir / 3100.0) ** 2.0)) * (freqs_ir / np.sqrt(freqs_ir ** 2 + 75.0 ** 2))
    ir[pre:, 0] = np.fft.irfft(np.fft.rfft(tail_l) * damping, n=len(tail_l))
    ir[pre:, 1] = np.fft.irfft(np.fft.rfft(tail_r) * damping, n=len(tail_r))

    norm = math.sqrt(float(np.mean(np.sum(ir ** 2, axis=0))))
    if norm > 0:
        ir /= norm

    wet_l = np.fft.irfft(np.fft.rfft(stereo[:, 0], n=n_fft) * np.fft.rfft(ir[:, 0], n=n_fft), n=n_fft)[:n]
    wet_r = np.fft.irfft(np.fft.rfft(stereo[:, 1], n=n_fft) * np.fft.rfft(ir[:, 1], n=n_fft), n=n_fft)[:n]
    hall_l = 0.78 * wet_l + 0.22 * wet_r
    hall_r = 0.78 * wet_r + 0.22 * wet_l
    return stereo + np.column_stack([hall_l, hall_r]) * wet


def analog_cs80_voice(
    t: np.ndarray, freq_hz: np.ndarray, env: np.ndarray, bright_curve: np.ndarray,
    amp: float, pan: float, rng
) -> np.ndarray:
    """Clean, silky Blade Runner / Interstellar analog polyphonic pad-brass:
    Wide organic drift across 5 detuned voices + velvety dynamic harmonic rolloff (ZERO fuzz/clipping!)."""
    n = len(t)
    detunes = [-15.0, -5.5, 0.0, +5.5, +15.0]
    raw_l = np.zeros(n, dtype=np.float64)
    raw_r = np.zeros(n, dtype=np.float64)

    for idx, cents in enumerate(detunes):
        # Slow living analog drift (ultra-smooth 1.5Hz walk)
        drift_noise = lowpass_fft(rng.standard_normal(n), 1.5, order=2.0)
        drift = drift_noise / max(float(np.std(drift_noise)), 1e-6) * 0.0016
        f = freq_hz * (2.0 ** (cents / 1200.0)) * (1.0 + drift)
        ph0 = rng.uniform(0.0, 2.0 * math.pi)
        ph = 2.0 * math.pi * np.cumsum(f) / SR + ph0

        # Warm anti-aliased analog brass/string spectrum (scaled cleanly <= 0.65 linear, ZERO fuzz saturation!)
        saw = np.zeros(n, dtype=np.float64)
        max_h = 10
        for h in range(1, max_h + 1):
            sigma = math.sin(math.pi * h / (max_h + 1)) / (math.pi * h / (max_h + 1))
            saw += (sigma / h) * np.sin(h * ph)
        warm = saw * 0.42  # keeps peak strictly linear (~0.65 max), rich & velvet without crunch!

        p = max(-1.0, min(1.0, pan + (idx - 2) * 0.18))
        ang = (p + 1.0) * (math.pi * 0.25)
        raw_l += warm * math.cos(ang)
        raw_r += warm * math.sin(ang)

    # Dynamic 3-band filter morphing cleanly across dark obsidian -> warm cinema -> crystal open
    b1_l, b1_r = lowpass_fft(raw_l, 380.0, 2.0), lowpass_fft(raw_r, 380.0, 2.0)
    b2_l, b2_r = lowpass_fft(raw_l, 1100.0, 1.8), lowpass_fft(raw_r, 1100.0, 1.8)
    b3_l, b3_r = lowpass_fft(raw_l, 2900.0, 1.6), lowpass_fft(raw_r, 2900.0, 1.6)

    w_lo = np.clip(1.0 - bright_curve * 2.0, 0.0, 1.0)
    w_hi = np.clip((bright_curve - 0.5) * 2.0, 0.0, 1.0)
    w_md = 1.0 - w_lo - w_hi

    filt_l = (b1_l * w_lo + b2_l * w_md + b3_l * w_hi) * env
    filt_r = (b1_r * w_lo + b2_r * w_md + b3_r * w_hi) * env
    return np.column_stack([filt_l, filt_r]) * (amp / len(detunes))


def bowed_chladni_metal(t: np.ndarray, rng) -> np.ndarray:
    """Luxury sci-fi bowed titanium / waterphone resonance: smooth sub-3Hz bow pressure shimmer
    (NO noisy high-frequency AM crackle!), sweeping at 2.9 rad/s with subtle Shepard upward pull."""
    n = len(t)
    ratios = [1.000, 1.472, 2.088, 2.860, 3.745, 4.910]
    weights = [0.42, 0.32, 0.25, 0.17, 0.11, 0.06]
    base = 146.83 * (1.0 + 0.18 * smoothstep(t, 0.46, 2.18) + 0.25 * smoothstep(t, 2.50, 3.84))

    # Ultra-smooth bow-pressure drift (<3Hz only -> pure organic swell, ZERO fuzzy AM crackle!)
    bow_l = np.zeros(n, dtype=np.float64)
    bow_r = np.zeros(n, dtype=np.float64)
    for idx, (r, w) in enumerate(zip(ratios, weights)):
        ph = 2.0 * math.pi * np.cumsum(base * r) / SR + rng.uniform(0, 2 * math.pi)
        pressure = lowpass_fft(rng.standard_normal(n), 2.8, order=2.0)
        pressure = 0.65 + 0.30 * np.clip(pressure / max(float(np.std(pressure)), 1e-6), -1.0, 1.0)
        drift = 0.65 + 0.35 * np.sin(2.0 * math.pi * (0.38 + idx * 0.17) * t + idx)
        bow_l += np.sin(ph) * pressure * w * drift
        bow_r += np.sin(ph + 0.55 * (idx + 1)) * pressure * w * drift

    # Clean, whisper-smooth Shepard octave rise (0.46 -> 3.84s)
    shep = np.zeros(n, dtype=np.float64)
    prog = np.clip((t - 0.46) / 3.38, 0.0, 1.0)
    for oct_start in (-0.8, 0.2, 1.2, 2.2):
        log_f = oct_start + prog * 1.15
        w_sh = np.exp(-0.5 * ((log_f - 1.25) / 0.95) ** 2)
        f_sh = 164.81 * (2.0 ** log_f)
        ph_sh = 2.0 * math.pi * np.cumsum(f_sh) / SR + rng.uniform(0, 2 * math.pi)
        shep += np.sin(ph_sh) * w_sh * 0.10

    orb_env = env_bell(t, 0.38, 1.02, 3.60, 4.10)
    tight = 1.0 - 0.58 * smoothstep(t, 1.05, 2.18)
    orb_pan = np.sin(2.9 * np.maximum(0.0, t - 0.46)) * 0.72 * tight
    ang_p = (orb_pan + 1.0) * (math.pi * 0.25)

    out = np.zeros((n, 2), dtype=np.float64)
    out[:, 0] = (bow_l * 0.16 + shep * 0.18) * orb_env * np.cos(ang_p)
    out[:, 1] = (bow_r * 0.16 + shep * 0.18) * orb_env * np.sin(ang_p)
    return out


def reverse_reverb_and_foley(t: np.ndarray, rng) -> np.ndarray:
    """Luxury sound branding signature with peak-controlled reverse glass pulls (ZERO spike crackle!)."""
    n = len(t)
    out = np.zeros((n, 2), dtype=np.float64)

    # 1. PHASE 1 (0.04 -> 0.65s, peak 0.38s): Soft brushed silk-glass horizon breath
    sp_env = np.where((t >= 0.04) & (t <= 0.78), np.sin(np.clip((t - 0.04) / 0.74, 0.0, 1.0) * math.pi), 0.0)
    br_l = bandpass_fft(pink_noise(n, rng), 1150.0, q=1.0) * 0.50 + bandpass_fft(pink_noise(n, rng), 2300.0, q=1.3) * 0.20
    br_r = bandpass_fft(pink_noise(n, rng), 1220.0, q=1.0) * 0.50 + bandpass_fft(pink_noise(n, rng), 2400.0, q=1.3) * 0.20
    out[:, 0] += br_l * sp_env * 0.055
    out[:, 1] += br_r * sp_env * 0.055

    # Helper: synthesize crystal chord reverb, PEAK-NORMALIZE cleanly, then reverse into target_t!
    def build_reversed_pull(chord_hz, pull_dur: float, target_t: float, target_peak: float):
        len_s = int(pull_dur * SR)
        tt = np.arange(len_s, dtype=np.float64) / SR
        imp = np.zeros((len_s, 2), dtype=np.float64)
        burst_env = np.exp(-tt / 0.055) * (1.0 - np.exp(-tt / 0.008))
        for k, f in enumerate(chord_hz):
            s = np.sin(2.0 * math.pi * f * tt + rng.uniform(0, 2 * math.pi)) * burst_env
            imp[:, k % 2] += s
            imp[:, (k + 1) % 2] += s * 0.65
        wet = convolve_hall(imp, rng, rt60=pull_dur * 0.80, pre_delay_ms=16.0, wet=1.20)
        # Keep ONLY smooth reverb tail (exclude sharp dry impulse burst so reverse never spikes/crackles!)
        wet_only = wet - imp
        rev = wet_only[::-1, :]
        fade = smoothstep(tt, 0.0, 0.16) * (1.0 - smoothstep(tt, pull_dur - 0.032, pull_dur))
        rev *= fade[:, None]
        pk = float(np.max(np.abs(rev)))
        if pk > 1e-9:
            rev = rev / pk * target_peak
        end_idx = int(target_t * SR)
        start_idx = max(0, end_idx - len_s)
        take = end_idx - start_idx
        if take > 0:
            out[start_idx:end_idx] += rev[len_s - take:]

    # 2. Twin Draw-On Reverse Crystal Pull -> locks EXACTLY at t = 2.18s Apex Collision!
    build_reversed_pull([293.66, 440.00, 659.25, 880.00, 1318.51], pull_dur=0.98, target_t=2.18, target_peak=0.14)

    # Tactile Anodized Magnetic Latch + Soft Glass Bowl Bloom right at t = 2.180s (smooth 3ms onset, zero harsh transient!)
    dt2 = t - 2.180
    mask2 = (dt2 >= 0.0) & (dt2 <= 0.75)
    dt2_m = np.where(mask2, dt2, 0.0)
    latch = (
        0.52 * np.sin(2.0 * math.pi * 420.0 * dt2_m) * np.exp(-dt2_m / 0.018)
        + 0.30 * np.sin(2.0 * math.pi * 1180.0 * dt2_m) * np.exp(-dt2_m / 0.012)
        + 0.45 * np.sin(2.0 * math.pi * 73.42 * dt2_m) * np.exp(-dt2_m / 0.085)
    ) * (1.0 - np.exp(-dt2_m / 0.0035)) * mask2 * 0.14
    glass_218 = (
        0.62 * np.sin(2.0 * math.pi * 659.25 * dt2_m)
        + 0.38 * np.sin(2.0 * math.pi * 987.77 * dt2_m)
        + 0.18 * np.sin(2.0 * math.pi * 1479.98 * dt2_m)
    ) * np.exp(-dt2_m / 0.30) * (1.0 - np.exp(-dt2_m / 0.014)) * mask2 * 0.11
    out[:, 0] += latch + glass_218 * 0.92
    out[:, 1] += latch + glass_218 * 1.08

    # 3. RECOIL (3.48 -> 3.84s): Clean peak-controlled reverse crystal suction!
    build_reversed_pull([220.00, 329.63, 493.88, 739.99, 1108.73], pull_dur=0.68, target_t=3.815, target_peak=0.20)
    return out


def portal_reveal_layer(t: np.ndarray, rng) -> np.ndarray:
    """3.84 -> 4.82s Straight-At-Camera Rush + Daylight White Bloom (crystal clean, zero distortion)."""
    n = len(t)
    out = np.zeros((n, 2), dtype=np.float64)

    dive_t = np.clip((t - 3.84) / 0.78, 0.0, 1.0)
    dive_accel = dive_t ** 2.6

    # 1. Clean chest sub-gravity release (78 -> 36.7 Hz pure sine, zero distortion!)
    sub_f = 78.0 - 41.3 * smootherstep(t, 3.84, 4.48)
    sph = 2.0 * math.pi * np.cumsum(sub_f) / SR
    sub_e = smoothstep(t, 3.83, 3.90) * (1.0 - smoothstep(t, 4.15, 5.45))
    sub_sig = np.sin(sph) * sub_e * 0.15

    # 2. Silky Air-Displacement Portal Field (peak-controlled velvet breeze, zero crackling static!)
    air_env = smoothstep(t, 3.82, 4.04) * (1.0 - smoothstep(t, 4.42, 5.15))
    nl = pink_noise(n, rng)
    nr = pink_noise(n, rng)
    air_lo_l = bandpass_fft(nl, 440.0, q=0.95) * (1.0 - 0.45 * dive_accel)
    air_hi_l = bandpass_fft(nl, 1750.0, q=1.15) * (0.30 + 0.75 * dive_accel)
    air_lo_r = bandpass_fft(nr, 460.0, q=0.95) * (1.0 - 0.45 * dive_accel)
    air_hi_r = bandpass_fft(nr, 1850.0, q=1.15) * (0.30 + 0.75 * dive_accel)

    out[:, 0] += sub_sig + (air_lo_l + air_hi_l) * air_env * 0.075
    out[:, 1] += sub_sig + (air_lo_r + air_hi_r) * air_env * 0.075

    # 3. Luxury Crystal Glass Piano Wash at 3.84s (pure clean high-register shimmer!)
    dt4 = t - 3.845
    m4 = (dt4 >= 0.0) & (dt4 <= 2.60)
    dt4_m = np.where(m4, dt4, 0.0)
    notes = [
        (369.99, -0.35, 0.90),  # F#4
        (440.00,  0.35, 0.85),  # A4
        (554.37, -0.20, 0.72),  # C#5
        (659.25,  0.22, 0.64),  # E5
        (880.00, -0.10, 0.46),  # A5 crystal crown
        (1108.73, 0.14, 0.30),  # C#6 prism air
    ]
    for freq, pan, w in notes:
        n_env = (1.0 - np.exp(-dt4_m / 0.026)) * (0.50 * np.exp(-dt4_m / 0.55) + 0.50 * np.exp(-dt4_m / 1.55)) * m4
        sig = (np.sin(2.0 * math.pi * freq * dt4_m) + 0.18 * np.sin(2.0 * math.pi * 2.0 * freq * dt4_m)) * n_env * w * 0.075
        ang = (pan + 1.0) * (math.pi * 0.25)
        out[:, 0] += sig * math.cos(ang)
        out[:, 1] += sig * math.sin(ang)

    return out


def main():
    n = int(SR * DUR)
    t = np.linspace(0.0, DUR, n, endpoint=False)
    mix = np.zeros((n, 2), dtype=np.float64)
    rng = np.random.default_rng(9942049)

    # Dynamic filter-after-distortion curves for the CS-80 monolith
    recoil_cut = env_bell(t, 3.46, 3.74, 3.81, 3.88)
    br_dark = np.clip(0.32 + 0.48 * smootherstep(t, 0.25, 3.45) - 0.26 * recoil_cut, 0.12, 0.95)
    br_dawn = np.clip(0.62 + 0.36 * env_bell(t, 3.82, 4.25, 4.65, 5.55) * (1.0 - 0.72 * smootherstep(t, 4.75, 6.45)), 0.16, 0.98)

    # 1. Dark Luxury Obsidian Gravity Monolith (0.04 -> 3.80s): Deep D2 (73.42) + A2 (110.00) + E3 (164.81) -> unresolved sus2 cool tension!
    env_mono = smoothstep(t, 0.04, 0.75) * (1.0 - 0.75 * env_bell(t, 3.55, 3.78, 3.82, 3.88)) * (1.0 - smoothstep(t, 4.55, 6.50))
    mix += analog_cs80_voice(t, np.full(n, 73.42),  env_mono, br_dark, 0.15,  0.00, rng)  # D2 analog weight (tight sub balance!)
    mix += analog_cs80_voice(t, np.full(n, 110.00), env_mono * smoothstep(t, 0.38, 1.15), br_dark, 0.19, -0.22, rng)  # A2 fifth
    mix += analog_cs80_voice(t, np.full(n, 164.81), smoothstep(t, 1.18, 1.95) * (1.0 - 0.75 * recoil_cut) * (1.0 - smoothstep(t, 4.55, 6.40)), br_dark + 0.12, 0.18, 0.24, rng)  # E3 cool sus2!

    # 2. Apex 2.18s Dark-Lydian Tension Lift: F3 -> lifts cleanly into radiant F#3 at 3.84s!
    lift_p = smootherstep(t, 3.80, 4.18)
    f_morph = 174.61 * (1.0 - lift_p) + 185.00 * lift_p
    env_morph = smoothstep(t, 2.14, 2.55) * (1.0 - 0.70 * recoil_cut) * (1.0 - smoothstep(t, 4.55, 6.35))
    mix += analog_cs80_voice(t, f_morph, env_morph, br_dawn * 0.85, 0.19, -0.28, rng)

    # 3. Daylight Dawn CS-80 Open Luxury Chord (3.84 -> 6.60s): A3 + C#4 + E4
    env_c_dawn = smoothstep(t, 3.83, 4.02) * (1.0 - smoothstep(t, 4.65, 6.60))
    mix += analog_cs80_voice(t, np.full(n, 220.00), env_c_dawn, br_dawn,        0.21,  0.26, rng)  # A3
    mix += analog_cs80_voice(t, np.full(n, 277.18), env_c_dawn, br_dawn * 0.94, 0.18, -0.32, rng)  # C#4 maj7 luxury
    mix += analog_cs80_voice(t, np.full(n, 329.63), env_c_dawn, br_dawn * 0.88, 0.16,  0.34, rng)  # E4 9th

    # 4. Bowed Chladni Metal + Reverse Glass Reverb + Magnetic Latch + Portal Sub-Drop
    mix += bowed_chladni_metal(t, rng)
    mix += reverse_reverb_and_foley(t, rng)
    mix += portal_reveal_layer(t, rng)

    # Weaponized 48ms gravity vacuum pocket right before 3.84s portal release -> dramatic poise!
    vac_pocket = 1.0 - 0.74 * env_bell(t, 3.70, 3.795, 3.822, 3.846)
    mix *= vac_pocket[:, None]

    # Colossal 3.2s Dark Cinema Hall Reverb
    mix = convolve_hall(mix, rng, rt60=3.2, pre_delay_ms=72.0, wet=0.50)

    # Velvet air warmth guard above 7.8kHz & exact DC block (<22Hz rolloff)
    mix[:, 0] = lowpass_fft(mix[:, 0], 7800.0, 1.4)
    mix[:, 1] = lowpass_fft(mix[:, 1], 7800.0, 1.4)
    mix -= np.mean(mix, axis=0, keepdims=True)

    # Smooth overall envelope & velvety 2.1s atmospheric dissolve tail
    fade_in = smoothstep(t, 0.0, 0.16)
    tail_p = smoothstep(t, 4.68, 6.74)
    fade_out = (1.0 - tail_p) ** 0.96
    mix *= (fade_in * fade_out)[:, None]
    mix *= (1.0 - smoothstep(t, 6.62, 6.76))[:, None]

    # Normalize purely linearly to safe -3.7 dBFS headroom (peak = 0.65, ZERO tanh crushing or ISP clipping!)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix = mix / peak * 0.65
    rms_db = 20.0 * math.log10(max(math.sqrt(float(np.mean(mix ** 2))), 1e-9))

    pcm = np.int16(np.clip(mix, -1.0, 1.0) * 32767)
    OUT_WAV.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT_WAV), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    print(f"Saved {OUT_WAV.name}: {DUR}s 48kHz stereo, peak={np.max(np.abs(mix)):.3f}, overall_rms={rms_db:.1f} dBFS")
    for sec in (0.4, 1.1, 1.8, 2.2, 2.8, 3.6, 3.8, 4.1, 4.5, 5.0, 5.6, 6.2, 6.7):
        s0 = int(sec * SR)
        seg_rms = float(np.sqrt(np.mean(mix[s0:min(n, s0 + SR // 10)] ** 2)))
        db = 20.0 * math.log10(max(seg_rms, 1e-9))
        print(f"  t={sec:3.1f}s -> {db:6.1f} dBFS")


if __name__ == "__main__":
    main()

