"""Sound design for the 'inner clock' video: no music, only clock ticks, whooshes, glints and impacts.

Cue times follow timeline.js and clock.html. Writes sound.wav (48 kHz stereo).
Usage: python3 sound.py
"""
import json, pathlib, re, wave
import numpy as np

HERE = pathlib.Path(__file__).parent
TL = json.loads(re.search(r"=\s*(\{.*\})", (HERE / "timeline.js").read_text(), re.S).group(1))
DATA = json.loads((HERE / "data.js").read_text(encoding="utf-8").split("=", 1)[1].strip().rstrip(";"))
SR, DUR = 48000, TL["duration"]
n = int(SR * DUR)
mix = np.zeros((n, 2))
rng = np.random.default_rng(7)


def add(sig, t, gain=1.0, pan=0.0):
    """Place a mono signal at time t with constant-power panning (-1 left .. 1 right)."""
    i = int(t * SR)
    if i >= n:
        return
    sig = sig[: n - i] * gain
    a = (pan + 1) * np.pi / 4
    mix[i:i + len(sig), 0] += sig * np.cos(a)
    mix[i:i + len(sig), 1] += sig * np.sin(a)


def env_exp(length, tau):
    t = np.arange(int(length * SR)) / SR
    return np.exp(-t / tau), t


def tick(high=True):
    e, t = env_exp(0.05, 0.006)
    f = 2900 if high else 2300
    click = np.sin(2 * np.pi * f * t) * e
    body = np.sin(2 * np.pi * (900 if high else 760) * t) * np.exp(-t / 0.012) * 0.5
    noise = rng.standard_normal(len(t)) * np.exp(-t / 0.003) * 0.35
    return (click + body + noise) * 0.5


def glint():
    e, t = env_exp(0.35, 0.07)
    s = sum(np.sin(2 * np.pi * f * t + p) * a for f, a, p in ((3520, 1, 0), (5270, .45, 1.3), (7040, .2, .4)))
    return s * e * 0.18


def whoosh(length=1.0, up=True):
    m = int(length * SR)
    x = rng.standard_normal(m)
    t = np.linspace(0, 1, m)
    cutoff = (300 + 3200 * t) if up else (3500 - 3200 * t)  # one-pole low-pass with a moving cutoff
    alpha = 1 - np.exp(-2 * np.pi * cutoff / SR)
    y = np.zeros(m); acc = 0.0
    for k in range(m):
        acc += alpha[k] * (x[k] - acc); y[k] = acc
    return y * np.sin(np.pi * t) ** 2 * 0.55


def thump(f0=110, f1=55, length=0.45, tau=0.12):
    e, t = env_exp(length, tau)
    phase = 2 * np.pi * np.cumsum(np.linspace(f0, f1, len(t))) / SR
    return np.sin(phase) * e * 0.9


def boom():
    e, t = env_exp(3.5, 0.9)
    phase = 2 * np.pi * np.cumsum(np.geomspace(74, 38, len(t))) / SR
    sub = np.sin(phase) * e
    air = rng.standard_normal(len(t)) * np.exp(-t / 0.05) * 0.25
    lp = np.convolve(air, np.ones(40) / 40, mode="same")
    return (sub + lp) * 0.9


def inv_inout(y):  # inverse of the cubic ease-in-out used for the sweep
    return (y / 4) ** (1 / 3) if y < .5 else 1 - (2 * (1 - y)) ** (1 / 3) / 2


# --- clock ticks: calm pulse, a running clock during the sweep, faint pulse under the charts, silence at the end
for k, t in enumerate(np.arange(0.05, 11.0, 1.0)):
    add(tick(k % 2 == 0), t, 0.55 if t < 4.5 else 0.38, pan=0.1 if k % 2 else -0.1)
s0, s1 = TL["sweep"]
for k, idx in enumerate(range(0, 114, 4)):
    t = s0 + (s1 - s0) * inv_inout(idx / 114)
    add(tick(k % 2 == 0), t, 0.5, pan=np.sin(idx / 114 * 2 * np.pi) * 0.5)
for k, t in enumerate(np.arange(20.4, 52.5, 2.0)):
    add(tick(k % 2 == 0), t, 0.18)

# --- whooshes at scene changes
for t in (TL["context"], TL["dotsFly"][0], TL["sign1"], TL["sign2"], TL["sign3"], TL["sign4"], TL["converge"], TL["finale"]):
    add(whoosh(1.1, up=True), t - 0.45, 0.5)

# --- glints: one for each oath bar as it appears (they cluster early, then stop)
for i, o in enumerate(DATA["oath"]):
    if o:
        add(glint(), 30.8 + i * (2.8 / 113), 0.8, pan=1 - 2 * i / 113)

# --- thumps when a number lands
stage_times = [s0 + (s1 - s0) * inv_inout(b / 114) for b in (48, 69, 90)]
for t in [TL["hook"] + 2.2] + stage_times + [31.0, 32.05, 33.1, 34.15, 34.6, 39.4, 50.7]:
    add(thump(), t, 0.55)

# --- soft swells of air while each chart draws, so those scenes are not empty
for t0, t1 in ((23.4, 27.6), (38.9, 42.8), (47.3, 50.4)):
    add(whoosh(t1 - t0, up=True) * 0.55, t0, 0.6)
for t in (23.8, 27.1, 35.3, 43.0):           # facts landing: the Qalam count, stage numbers, oath summary, the quote
    add(thump(95, 50, 0.4, 0.1), t, 0.35)
for k in range(6):                            # the column of recurring endings builds up
    add(glint() * 0.6, 40.5 + k * 0.32, 0.5, pan=-0.3)

# --- the finale: one last tick, then a deep impact under the title
add(tick(True), TL["finaleTitle"] - 0.02, 0.7)
add(boom(), TL["finaleTitle"], 0.9)

# --- warm, very quiet room tone (low-passed brown noise)
brown = np.cumsum(rng.standard_normal(n)); brown -= np.convolve(brown, np.ones(4801) / 4801, mode="same")
room = np.convolve(brown, np.ones(240) / 240, mode="same")
room = room / np.max(np.abs(room)) * 0.035
fade = np.clip(np.minimum(np.arange(n) / (1.5 * SR), (DUR - np.arange(n) / SR) / 1.2), 0, 1)
mix += (room * fade)[:, None]

# --- master: gentle saturation, -1.5 dBFS peak, fade out with the picture
mix = np.tanh(mix * 1.4) / np.tanh(1.4)
mix *= 10 ** (-1.5 / 20) / np.max(np.abs(mix))
fo0, fo1 = TL["fadeOut"]
tt = np.arange(n) / SR
mix *= np.clip((fo1 - tt) / (fo1 - fo0), 0, 1)[:, None]

pcm = (mix * 32767).astype(np.int16)
with wave.open(str(HERE / "sound.wav"), "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("sound.wav:", DUR, "s, peak", round(float(np.max(np.abs(mix))), 3), "| stage thumps at", [round(t, 2) for t in stage_times])
