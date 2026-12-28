#!/usr/bin/env python3
"""Synthesise the mod's sound effects into mods/ezd/audio. Original sounds, standard library only.

Usage: generate.py            write the wav files
       generate.py --check    verify the files on disk and every yaml reference to them

Deterministic: the same script gives the same bytes.
"""
import math
import random
import re
import struct
import sys
import wave
from pathlib import Path

RATE = 22050
ROOT = Path(__file__).resolve().parents[2]
MOD = ROOT / "mods" / "ezd"
OUT = MOD / "audio"
BUDGET = 1_500_000
# Stock Red Alert effects reach 0.53 RMS in their loudest 50 ms (median 0.32). Sustained square waves
# get there at a much lower peak than gunshots do.
MAX_LOUDNESS = 0.55
TAU = 2 * math.pi


def n(seconds):
    return int(seconds * RATE)


def noise(rng, length):
    return [rng.uniform(-1, 1) for _ in range(length)]


def lowpass(signal, cutoff):
    """One-pole low-pass. cutoff is Hz, or a function of time in seconds."""
    out, y = [], 0.0
    sweep = callable(cutoff)
    a = 0 if sweep else 1 - math.exp(-TAU * cutoff / RATE)
    for i, x in enumerate(signal):
        if sweep:
            a = 1 - math.exp(-TAU * cutoff(i / RATE) / RATE)
        y += a * (x - y)
        out.append(y)
    return out


def highpass(signal, cutoff):
    return [x - y for x, y in zip(signal, lowpass(signal, cutoff))]


def shape(signal, func):
    return [x * func(i / RATE) for i, x in enumerate(signal)]


def decay(tau, attack=0.001):
    return lambda t: min(1.0, t / attack) * math.exp(-t / tau)


def tone(length, freq, wavefn=math.sin):
    """freq is Hz or a function of time; phase is accumulated so sweeps stay continuous."""
    out, phase = [], 0.0
    f = freq if callable(freq) else (lambda t: freq)
    for i in range(length):
        phase += TAU * f(i / RATE) / RATE
        out.append(wavefn(phase))
    return out


def saw(phase):
    return (phase / math.pi) % 2 - 1


def square(phase):
    return 1.0 if math.sin(phase) >= 0 else -1.0


def mix(*layers):
    """layers are (gain, signal) or (gain, signal, delay seconds)."""
    out = [0.0] * max(len(s[1]) + n(s[2] if len(s) > 2 else 0) for s in layers)
    for layer in layers:
        gain, signal = layer[:2]
        start = n(layer[2]) if len(layer) > 2 else 0
        for i, x in enumerate(signal):
            out[start + i] += gain * x
    return out


def drive(signal, amount):
    top = max(map(abs, signal)) or 1
    return [math.tanh(amount * x / top) for x in signal]


def gunshot(rng, length, crack, body, thump, tau):
    size = n(length)
    return drive(mix(
        (1.0, shape(highpass(noise(rng, size), 1500), decay(tau * 0.25))),
        (crack, shape(lowpass(noise(rng, size), body), decay(tau))),
        (0.9, shape(tone(size, lambda t: thump * (1 + 1.5 * math.exp(-t * 60))), decay(tau * 1.2))),
    ), 2.0)


def explosion(rng, length, cutoff, sub, tau):
    size = n(length)
    rumble = shape(lowpass(lowpass(noise(rng, size), lambda t: cutoff * math.exp(-t * 3) + 90), cutoff * 2), decay(tau, 0.004))
    crackle = [x if rng.random() < 0.02 else 0.0 for x in noise(rng, size)]
    return drive(mix(
        (3.0, rumble),
        (0.7, shape(noise(rng, n(0.05)), decay(0.012))),
        (0.9, shape(tone(size, lambda t: sub * (1 + math.exp(-t * 12))), decay(tau * 0.8, 0.003))),
        (0.8, shape(lowpass(crackle, 3000), decay(tau * 1.4, 0.05))),
    ), 2.2)


def missile(rng, length, ignite, roar):
    size = n(length)
    hiss = highpass(lowpass(noise(rng, size), lambda t: 900 + roar * min(1, t * 6) * math.exp(-t * 2)), 250)
    return mix(
        (1.0, shape(hiss, lambda t: min(1, t / 0.04) * math.exp(-t / (length * 0.45)))),
        (ignite, shape(lowpass(noise(rng, n(0.1)), 500), decay(0.03))),
        (0.12, shape(tone(size, lambda t: 500 + 900 * min(1, t * 3), saw), decay(length * 0.3, 0.05))),
    )


def buzz(rng, length, base, wobble, rough):
    """Propeller drone: two slightly detuned motors with vibrato. Edges are faded to cross-fade on repeat."""
    size = n(length)
    motors = [tone(size, lambda t, f=f, p=p: f * (1 + wobble * math.sin(TAU * p * t)), saw)
              for f, p in ((base, 2.5), (base * 1.035, 3.75), (base * 2.01, 5.0))]
    air = lowpass(highpass(noise(rng, size), 800), 4000)
    body = mix((1.0, motors[0]), (0.8, motors[1]), (0.35, motors[2]), (rough, air))
    return lowpass(highpass(body, 120), base * 14)


def rotor(rng, length):
    size = n(length)
    beat = lambda t: (0.5 + 0.5 * math.cos(TAU * 13.75 * t)) ** 4
    return mix(
        (2.5, shape(lowpass(noise(rng, size), 450), beat)),
        (0.7, shape(tone(size, 55), beat)),
        (0.10, tone(size, 620, saw)),
        (0.25, shape(highpass(noise(rng, size), 2000), lambda t: 0.2 + 0.3 * beat(t))),
    )


def jet(rng, length):
    size = n(length)
    mid = length * 0.45
    near = lambda t: math.exp(-((t - mid) / (length * 0.22)) ** 2)
    return mix(
        (1.0, shape(lowpass(noise(rng, size), lambda t: 300 + 3200 * near(t)), near)),
        (0.12, shape(tone(size, lambda t: 1500 - 550 * (1 + math.tanh((t - mid) * 7))), near)),
        (0.6, shape(lowpass(noise(rng, size), 160), near)),
    )


def beeps(notes, step, wavefn=square, cutoff=3500):
    layers = []
    for i, freq in enumerate(notes):
        if freq:
            note = shape(tone(n(step), freq, wavefn), lambda t: min(1, t / 0.004, (step - t) / 0.015))
            layers.append((1.0, note, i * step))
    return lowpass(mix(*layers), cutoff)


def clank(rng, length, pitch, tau):
    """Struck metal: inharmonic partials over a short click."""
    size = n(length)
    return mix(*((g, shape(tone(size, pitch * f), decay(tau / f ** 0.5))) for g, f in
                 ((1.0, 1), (0.7, 2.76), (0.5, 5.4), (0.25, 8.9))),
               (0.8, shape(highpass(noise(rng, n(0.03)), 1500), decay(0.006))))


def servo(rng, length, low, high):
    """Electric drive that runs up, holds and stops."""
    size = n(length)
    level = lambda t: min(1, t / 0.05, max(0, length - t) / 0.08)
    pitch = lambda t: low + (high - low) * min(1, t / (length * 0.4))
    return lowpass(shape(mix((1.0, tone(size, pitch, saw)), (0.5, tone(size, lambda t: 2.02 * pitch(t), saw)),
                             (0.3, highpass(noise(rng, size), 1500))), level), 2600)


def cannon(rng, length, cutoff, sub, tau, crack):
    """A high-velocity gun: explosion() with a sharper front."""
    return drive(mix((1.0, explosion(rng, length, cutoff, sub, tau)),
                     (crack, shape(highpass(noise(rng, n(0.08)), 1800), decay(0.014)))), 1.4)


def launch(rng, length, roar, sub):
    """A big missile: ejection thump, then the motor lights and pulls away."""
    return mix((1.0, missile(rng, length - 0.08, 0.5, roar), 0.08),
               (0.9, shape(tone(n(0.25), lambda t: sub * (1 + 1.5 * math.exp(-t * 25))), decay(0.07, 0.003))),
               (1.6, shape(lowpass(noise(rng, n(0.3)), 420), decay(0.08))))


def steps(rng, times, gain=1.0):
    """Boots: a dull heel and a scrape."""
    return mix(*(layer for t in times for layer in (
        (gain, shape(lowpass(noise(rng, n(0.09)), rng.uniform(380, 560)), decay(0.022, 0.003)), t),
        (gain * 0.12, shape(highpass(noise(rng, n(0.07)), 2500), decay(0.02, 0.012)), t + 0.015))))


def national(r):
    """The defences, elite units, soldiers and tech centres of version 2. Who plays what: rules/elite-sounds.yaml."""
    rev = lambda t: 38 + 34 * math.exp(-((t - 0.42) / 0.2) ** 2)
    spool = lambda t: 260 + 1500 * min(1, t / 0.7) ** 1.6
    fade = lambda length, into, out: lambda t: min(1, t / into, max(0, length - t) / out)
    return {
        # Defences
        "ezsamlaunch": (0.80, launch(r("sl"), 0.80, 3800, 60)),
        "ezfortress": (0.91, explosion(r("ff"), 0.95, 800, 31, 0.27)),
        "ezrailshot": (0.72, drive(mix(
            (0.9, shape(highpass(noise(r("rg"), n(0.5)), 2600), decay(0.03))),
            (0.8, shape(tone(n(0.5), lambda t: 140 + 2600 * math.exp(-t * 22), saw), decay(0.09))),
            (0.5, shape(tone(n(0.5), 61, square), lambda t: math.exp(-t / 0.12) * (1 if int(t * 70) % 2 else 0.4))),
            (0.8, shape(tone(n(0.5), 58), decay(0.1)))), 1.5)),
        "eznaval76": (0.85, cannon(r("n7"), 0.30, 2300, 78, 0.06, 0.8)),
        "ezmortartube": (0.80, mix(
            (1.0, shape(tone(n(0.36), lambda t: 105 + 130 * math.exp(-t * 35)), decay(0.075, 0.002))),
            (0.35, shape(tone(n(0.36), 402), decay(0.05, 0.002))),
            (1.8, shape(lowpass(noise(r("mt"), n(0.36)), 700), decay(0.045))))),
        "ezmanpads": (0.70, mix((1.0, missile(r("mp"), 0.42, 0.4, 5200), 0.03),
                                (1.0, shape(lowpass(noise(r("mq"), n(0.08)), 1500), decay(0.015))))),
        "eztwin23": (0.62, mix((1.0, gunshot(r("ta"), 0.10, 1.4, 1900, 120, 0.022)),
                               (0.9, gunshot(r("tb"), 0.10, 1.4, 1700, 112, 0.022), 0.035))),
        "ezgatling": (0.60, mix(*((0.8 + 0.2 * (i % 2), gunshot(r(f"g{i}"), 0.07, 1.3, 2100, 130, 0.014), i * 0.024)
                                  for i in range(6)))),
        "ezairburst": (0.70, mix((1.0, gunshot(r("ab"), 0.20, 1.5, 1400, 92, 0.04)),
                                 (0.16, clank(r("ac"), 0.12, 1350, 0.03), 0.06))),
        "ezcoast": (0.85, launch(r("cm"), 0.95, 1900, 42)),
        # Elite units
        "eztankauto": (0.95, mix((1.0, cannon(r("tl"), 0.42, 1800, 58, 0.095, 0.7)),
                                 (0.12, clank(r("tm"), 0.14, 620, 0.05), 0.30))),
        "eztanklong": (0.95, cannon(r("tg"), 0.50, 2100, 52, 0.115, 1.1)),
        "eztank130": (0.97, cannon(r("th"), 0.68, 1250, 39, 0.19, 0.8)),
        "eztank125": (0.89, cannon(r("ti"), 0.50, 1300, 46, 0.13, 0.4)),
        "ezchain30": (0.65, gunshot(r("ch"), 0.15, 1.7, 1300, 95, 0.032)),
        # Soldiers
        "ezcarbine": (0.52, gunshot(r("cb"), 0.11, 1.0, 3200, 175, 0.018)),
        "ezbattlerifle": (0.60, gunshot(r("br"), 0.16, 1.4, 2000, 125, 0.034)),
        "ezfaust": (0.80, mix((1.0, gunshot(r("pf"), 0.22, 1.8, 1000, 85, 0.05)),
                              (0.7, missile(r("pg"), 0.38, 0.5, 2600), 0.05))),
        "ezheavyatgm": (0.75, launch(r("st"), 0.62, 2100, 75)),
        "ezshmel": (0.78, mix((1.0, gunshot(r("sh"), 0.20, 2.0, 800, 78, 0.05)),
                              (1.4, shape(lowpass(noise(r("si"), n(0.5)), lambda t: 500 + 1500 * math.exp(-t * 6)),
                                          decay(0.16, 0.03)), 0.03))),
        "ezfireball": (0.90, mix((1.0, explosion(r("fb"), 0.80, 1100, 48, 0.17)),
                                 (1.3, shape(lowpass(noise(r("fc"), n(0.8)), 750),
                                             lambda t: min(1, t / 0.12) * math.exp(-t / 0.2))))),
        "ezsilenced": (0.40, mix((1.0, shape(lowpass(noise(r("si2"), n(0.11)), 1500), decay(0.018, 0.002))),
                                 (0.12, clank(r("si3"), 0.06, 1900, 0.012), 0.025))),
        "ezheavysniper": (0.85, cannon(r("hs"), 0.48, 1500, 66, 0.10, 1.2)),
        # Unit ready: engine start and rev, turbine run-up, launcher raised, boots and a rifle bolt.
        "ezreadytank": (0.50, shape(mix(
            (0.8, lowpass(tone(n(0.9), rev, saw), 420)), (0.5, tone(n(0.9), lambda t: 2 * rev(t))),
            (1.2, shape(lowpass(noise(r("rt"), n(0.9)), 500), lambda t: 0.6 + 0.4 * math.sin(TAU * 14 * t))),
            (0.25, clank(r("ru"), 0.2, 410, 0.06))), fade(0.9, 0.02, 0.35))),
        "ezreadyair": (0.36, shape(mix(
            (0.5, tone(n(0.9), spool)), (0.2, tone(n(0.9), lambda t: 1.5 * spool(t), saw)),
            (0.9, shape(lowpass(noise(r("ra"), n(0.9)), 1800), lambda t: min(1, t / 0.6)))), fade(0.9, 0.08, 0.3))),
        "ezreadymissile": (0.42, mix((0.8, servo(r("rm"), 0.55, 120, 260)),
                                     (0.9, clank(r("rn"), 0.25, 480, 0.06), 0.55))),
        "ezreadysoldier": (0.62, mix((1.0, steps(r("rs"), (0.0, 0.13, 0.26))),
                                     (0.35, clank(r("rb"), 0.1, 1500, 0.02), 0.40),
                                     (0.45, clank(r("rc"), 0.12, 1150, 0.025), 0.49))),
        # Buildings placed: turret settling on its ring, concrete, and the tech centre powering up.
        "ezbuildturret": (0.55, mix((0.5, servo(r("bt"), 0.45, 90, 210)), (1.0, clank(r("bu"), 0.35, 260, 0.10), 0.42),
                                    (0.9, shape(tone(n(0.2), 62), decay(0.06)), 0.42))),
        "ezbuildbunker": (0.75, mix((1.0, explosion(r("bk"), 0.50, 420, 44, 0.10)),
                                    (0.5, shape(lowpass(noise(r("bl"), n(0.35)), 1300), decay(0.10, 0.06)), 0.10))),
        "ezbuildtech": (0.42, mix(
            (0.7, shape(tone(n(0.9), lambda t: 70 + 150 * min(1, t / 0.5)), fade(0.9, 0.1, 0.35))),
            *((0.45, shape(tone(n(0.42), f), decay(0.13, 0.006)), 0.36 + 0.09 * i) for i, f in enumerate((523, 784, 1047))))),
        # Houses: a soldier goes in (door and boots); an Engineer at work; the building changes hands.
        "ezgarrison": (0.62, mix((1.0, steps(r("ga"), (0.0, 0.12))),
                                 (0.9, shape(lowpass(noise(r("gb"), n(0.2)), 900), decay(0.04)), 0.27),
                                 (0.5, shape(tone(n(0.2), 118), decay(0.05)), 0.27),
                                 (0.18, clank(r("gc"), 0.08, 1250, 0.018), 0.36))),
        "ezcapturing": (0.46, mix(*((1.0, clank(r(f"k{i}"), 0.12, 900 + 130 * (i % 2), 0.028), i * 0.17)
                                    for i in range(3)))),
        "ezcaptured": (0.45, mix((0.9, clank(r("cd"), 0.25, 340, 0.06)),
                                 *((0.7, shape(tone(n(0.35), f), decay(0.10, 0.005)), 0.12 + 0.11 * i)
                                   for i, f in enumerate((587, 880))))),
    }


def sounds():
    """{name: (peak, signal)}. Peak sets the loudness: the engine plays every file at the same gain."""
    r = lambda name: random.Random("ezd-" + name)
    size = n(0.65)
    out = {
        "ezrifle1": (0.55, gunshot(r("r1"), 0.13, 1.2, 2600, 150, 0.025)),
        "ezrifle2": (0.55, gunshot(r("r2"), 0.13, 1.2, 2100, 135, 0.028)),
        "ezsniper": (0.75, gunshot(r("sn"), 0.34, 1.4, 1800, 90, 0.08)),
        "ezmg": (0.55, gunshot(r("mg"), 0.11, 1.5, 1500, 110, 0.025)),
        "ezautocannon": (0.70, gunshot(r("ac"), 0.20, 1.6, 1100, 80, 0.045)),
        "eztank1": (0.95, explosion(r("t1"), 0.45, 1700, 55, 0.11)),
        "eztank2": (0.95, explosion(r("t2"), 0.45, 1400, 48, 0.12)),
        "ezhowitzer": (0.90, explosion(r("hw"), 0.62, 900, 38, 0.18)),
        "ezatgm": (0.75, missile(r("at"), 0.55, 2.5, 2200)),
        "ezmissile": (0.70, missile(r("ms"), 0.44, 1.0, 4500)),
        "ezrocket1": (0.75, missile(r("k1"), 0.34, 2.0, 3200)),
        "ezrocket2": (0.75, missile(r("k2"), 0.34, 2.0, 2500)),
        "ezlaser": (0.45, shape(mix((1.0, tone(n(0.3), lambda t: 2600 - 3500 * t)),
                                    (0.5, tone(n(0.3), lambda t: 2635 - 3500 * t, saw)),
                                    (0.3, highpass(noise(r("ls"), n(0.3)), 5000))), decay(0.11, 0.008))),
        "ezdronelaunch": (0.45, shape(mix((1.0, tone(n(0.42), lambda t: 90 + 620 * min(1, t / 0.3), saw)),
                                          (0.6, tone(n(0.42), lambda t: 95 + 650 * min(1, t / 0.3), saw))),
                                      lambda t: min(1, t / 0.05, (0.42 - t) / 0.12))),
        "ezboomsmall": (0.80, explosion(r("bs"), 0.45, 2600, 75, 0.10)),
        "ezboommed": (0.90, explosion(r("bm"), 0.70, 1800, 52, 0.18)),
        "ezboombig": (0.98, explosion(r("bb"), 1.00, 1200, 34, 0.32)),
        "ezfpv": (0.26, buzz(r("fp"), 0.84, 215, 0.05, 0.3)),
        "ezloiter": (0.24, buzz(r("lo"), 0.84, 92, 0.02, 0.5)),
        "ezrotor": (0.34, rotor(r("ro"), 0.84)),
        "ezjet": (0.65, jet(r("jt"), 1.00)),
        # Grid: klaxon. Ransomware: falling digital chirps. Takeover: rising sweep broken up by static.
        "ezcygrid": (0.40, beeps([622, 466, 622, 466], 0.16)),
        "ezcyransom": (0.42, beeps([1760, 1320, 988, 0, 1760, 1320, 988, 740], 0.075)),
        "ezcytakeover": (0.55, mix(
            (1.0, shape(tone(size, lambda t: 420 + 1500 * ((t * 4.5) % 1), square), lambda t: min(1, (0.65 - t) / 0.05))),
            (0.8, shape(highpass(noise(r("tk"), size), 2500), lambda t: 1.0 if int(t * 27) % 3 == 0 else 0.0)))),
        "ezblackout": (0.65, shape(mix((1.0, tone(n(0.55), lambda t: 30 + 330 * math.exp(-t * 5), saw)),
                                       (0.3, lowpass(noise(r("bo"), n(0.55)), 700))),
                                   lambda t: min(1, t / 0.005, (0.55 - t) / 0.25))),
        "ezcyarm": (0.35, beeps([880, 1175, 1568], 0.06, math.sin, 6000)),
    }
    out.update(national(r))
    # The hydrogen bomb: a siren that rises and falls, and a blast deeper and longer than anything else.
    out["ezhsiren"] = (0.45, shape(mix((1.0, tone(n(1.2), lambda t: 520 + 330 * math.sin(math.pi * t / 0.6) ** 2, saw)),
                                       (0.5, tone(n(1.2), lambda t: 392 + 250 * math.sin(math.pi * t / 0.6) ** 2, square))),
                                   lambda t: min(1, t / 0.05, (1.2 - t) / 0.1)))
    out["ezhbomb"] = (0.98, drive(mix(
        (1.0, explosion(r("h1"), 1.2, 700, 22, 0.55)),
        (0.5, explosion(r("h2"), 1.0, 2400, 46, 0.2), 0.02),
        (0.4, explosion(r("h3"), 0.8, 500, 27, 0.4), 0.38)), 1.3))
    return out


def pcm(peak, signal, fade):
    mean = sum(signal) / len(signal)
    signal = [x - mean for x in signal]
    scale = peak / (max(map(abs, signal)) or 1)
    edge, end = n(fade), len(signal) - 1
    return b"".join(struct.pack("<h", round(32767 * scale * x * min(1, i / 8 if fade < 0.02 else i / edge, (end - i) / edge)))
                    for i, x in enumerate(signal))


def generate():
    OUT.mkdir(parents=True, exist_ok=True)
    total = 0
    for name, (peak, signal) in sounds().items():
        data = pcm(peak, signal, 0.04 if name in ("ezfpv", "ezloiter", "ezrotor") else 0.01)
        path = OUT / f"{name}.wav"
        with wave.open(str(path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(data)
        total += path.stat().st_size
    print(f"{len(sounds())} files, {total} bytes")


def check():
    errors, total, used = [], 0, set()
    for path in sorted(MOD.glob("*/*sounds.yaml")):
        used.update(re.findall(r"\bez\w+\.wav\b", path.read_text()))
    present = {p.name for p in OUT.glob("*.wav")}
    errors += [f"missing: {f}" for f in sorted(used - present)]
    errors += [f"unreferenced: {f}" for f in sorted(present - used)]
    for name in sorted(present):
        total += (OUT / name).stat().st_size
        with wave.open(str(OUT / name)) as w:
            if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (1, 2, RATE):
                errors.append(f"format: {name}")
            data = struct.unpack(f"<{w.getnframes()}h", w.readframes(w.getnframes()))
        peak = max(map(abs, data))
        rms = math.sqrt(sum(x * x for x in data) / len(data))
        clipped = sum(abs(x) >= 32767 for x in data)
        print(f"{name:20} {len(data) / RATE:5.2f}s peak {peak / 32767:.2f} rms {rms / 32767:.3f}")
        if clipped or peak > 32500:
            errors.append(f"clipping: {name}")
        if peak < 3000 or rms < 300:
            errors.append(f"silent or near silent: {name}")
        window = RATE // 20
        loudest = max(math.sqrt(sum(x * x for x in data[i:i + window]) / window)
                      for i in range(0, max(1, len(data) - window + 1), window // 5)) / 32767
        if loudest > MAX_LOUDNESS:
            errors.append(f"louder than stock effects: {name} {loudest:.3f}")
        if max(abs(data[0]), abs(data[-1])) > 300:
            errors.append(f"click at an edge: {name}")
        if len(data) > RATE * 1.2:
            errors.append(f"too long: {name}")
    if total > BUDGET:
        errors.append(f"over budget: {total} > {BUDGET}")
    print(f"{len(present)} files, {total} bytes, {len(used)} referenced")
    for error in errors:
        print("ERROR", error)
    return 1 if errors else 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(check())
    generate()
