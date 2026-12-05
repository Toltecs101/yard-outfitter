import numpy as np, wave

SR = 44100
DUR = 43.0
BPM = 120
B = 60 / BPM  # 0.5 s
N = int(SR * DUR)
mix = np.zeros(N)

def t_arr(d): return np.arange(int(SR * d)) / SR
def midi(m): return 440 * 2 ** ((m - 69) / 12)

def add(sig, at, gain=1.0):
    i = int(at * SR)
    if i >= N: return
    j = min(N, i + len(sig))
    mix[i:j] += sig[: j - i] * gain

def env(d, a=0.005, r=0.08, hold=None):
    t = t_arr(d); e = np.ones_like(t)
    e *= np.clip(t / a, 0, 1)
    rel_start = d - r
    e *= np.clip((d - t) / r, 0, 1)
    return e

def square(f, d, duty=0.5, vib=0.0):
    t = t_arr(d)
    ph = (f * t + (vib * np.sin(2 * np.pi * 5.5 * t) * t if vib else 0)) % 1
    return np.where(ph < duty, 1.0, -1.0)

def tri(f, d):
    t = t_arr(d); ph = (f * t) % 1
    return 4 * np.abs(ph - 0.5) - 1

def lp(x, a):  # one-pole low-pass
    y = np.empty_like(x); acc = 0.0
    for i, v in enumerate(x):
        acc += a * (v - acc); y[i] = acc
    return y

rng = np.random.default_rng(7)
def noise(d): return rng.uniform(-1, 1, int(SR * d))

def kick(at, g=0.9):
    d = 0.28; t = t_arr(d)
    f = 50 + 120 * np.exp(-t * 30)
    ph = 2 * np.pi * np.cumsum(f) / SR
    add(np.sin(ph) * np.exp(-t * 11), at, g)
def snare(at, g=0.45):
    d = 0.2; t = t_arr(d)
    s = noise(d) * np.exp(-t * 18) + 0.4 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 25)
    add(s, at, g)
def hat(at, g=0.12, d=0.05):
    t = t_arr(d); n = noise(d); n = n - np.concatenate([[0], n[:-1]])
    add(n * np.exp(-t * 60), at, g)
def crash(at, g=0.35):
    d = 1.6; t = t_arr(d); n = noise(d); n = n - np.concatenate([[0], n[:-1]]) * 0.7
    add(n * np.exp(-t * 2.6), at, g)
def impact(at, g=0.8):
    d = 1.2; t = t_arr(d)
    f = 40 + 80 * np.exp(-t * 8)
    add(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.5), at, g)
    crash(at, 0.4)
def riser(start, end, g=0.25):
    d = end - start; t = t_arr(d)
    n = lp(noise(d), 0.15)
    add(n * (t / d) ** 2, start, g)
    f = 200 * 2 ** (3 * t / d)
    add(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (t / d) ** 2 * 0.25, start, g * 0.5)
def blip(at, m, g=0.12, d=0.07):
    add(square(midi(m), d, 0.25) * env(d, 0.002, 0.03), at, g)
def click(at, g=0.25):
    d = 0.03; t = t_arr(d)
    add(square(1800, d, 0.5) * np.exp(-t * 120), at, g)
    add(square(1200, d, 0.5) * np.exp(-t * 120), at + 0.03, g * 0.7)

# progression: C  G  Am  F  (one chord per bar = 4 beats = 2 s)
CH = [(48, [60, 64, 67]), (43, [59, 62, 67]), (45, [60, 64, 69]), (41, [60, 65, 69])]
def chord_at(tm):
    bar = int(tm // (4 * B)); return CH[bar % 4]

MEL = [72, 74, 76, 79, 76, 74, 72, 74, 71, 74, 79, 74, 72, 76, 81, 79, 77, 76, 74, 72, 77, 76, 72, 74]  # loose lead

def section(t0, t1, drums=True, bass=True, arp=True, lead=False, half=False, density=1.0):
    t = t0
    step = B / 2  # eighth notes
    k = 0
    while t < t1 - 1e-6:
        root, tri_notes = chord_at(t)
        beat = k // 2
        if drums:
            if k % 2 == 0 and (not half or beat % 2 == 0): kick(t)
            if k % 4 == 2 and not half: snare(t)
            if half and k % 8 == 4: snare(t)
            hat(t, 0.10 if k % 2 else 0.07)
        if bass:
            n = root if k % 4 != 3 else root + 12
            d = step * 0.9
            add(tri(midi(n), d) * env(d, 0.003, 0.04), t, 0.42)
        if arp:
            n = tri_notes[k % 3] + (12 if (k // 3) % 2 else 0)
            d = step * 0.8
            s = lp(square(midi(n), d, 0.25) * env(d, 0.002, 0.05), 0.35)
            add(s, t, 0.09 * density)
        if lead and k % 2 == 0:
            n = MEL[(beat) % len(MEL)]
            d = B * 0.85
            s = lp(square(midi(n), d, 0.5, vib=0.004) * env(d, 0.01, 0.12), 0.25)
            add(s, t, 0.09)
        t += step; k += 1

# ---- timeline (matches the video's scene cuts)
# intro 0-2.5: pad + soft arp, riser
for i, tm in enumerate(np.arange(0, 2.5, B / 2)):
    n = [60, 64, 67, 72][i % 4]
    d = 0.22; add(lp(square(midi(n), d, 0.125) * env(d, 0.004, 0.15), 0.2), tm, 0.06 * (0.4 + tm / 2.5))
pad = sum(tri(midi(m), 2.5) for m in [48, 55, 60, 64]) * np.clip(t_arr(2.5) / 1.5, 0, 1)
add(pad * 0.06, 0)
riser(1.0, 2.5, 0.3)
# title 2.5-7
impact(2.5); section(2.5, 7.0, lead=False, arp=True, half=True)
# dress 7-12.5: full groove, blip on every shuffle (every beat from 7.5)
crash(7.0, 0.3); section(7.0, 12.5, lead=False)
for i, tm in enumerate(np.arange(7.5, 12.4, B)):
    blip(tm, [84, 88, 91, 96][i % 4], 0.11)
riser(11.5, 12.5, 0.18)
# moods 12.5-20: hits every 1.5 s on mood change
section(12.5, 20.0, lead=True)
for tm in np.arange(12.5, 20.0, 1.5): crash(tm, 0.28); kick(tm, 0.5)
# moves 20-28
impact(20.0, 0.6); section(20.0, 28.0, lead=True, density=1.2)
for tm in [21.5, 23.17, 23.93, 25.33, 26.53]: blip(tm, 96, 0.14, 0.1); blip(tm + 0.06, 100, 0.12, 0.1)
riser(27.0, 28.0, 0.15)
# closet 28-33.5: lighter
section(28.0, 33.5, half=True, lead=False, density=0.8)
for f in [24, 40, 62, 78, 100, 116, 138, 154]: click(28.0 + f / 30)
# export 33.5-37.5
section(33.5, 37.5, half=True, lead=True, density=0.8)
click(33.5 + 15 / 30)
riser(36.5, 37.5, 0.2)
# end 37.5-43: big hit then held chord
impact(37.5, 0.9)
held = sum(lp(square(midi(m), 4.0, 0.25), 0.15) for m in [60, 64, 67, 72]) * np.exp(-t_arr(4.0) * 0.6)
add(held * 0.13, 37.5)
add(tri(midi(36), 4.0) * np.exp(-t_arr(4.0) * 0.5) * 0.45, 37.5)
for i, tm in enumerate(np.arange(37.75, 40.5, B / 2)):
    blip(tm, [72, 76, 79, 84, 88, 84, 79, 76][i % 8], 0.12 * (1 - (tm - 37.75) / 3.5), 0.1)

# simple echo + master
echo = np.zeros_like(mix); dly = int(SR * B * 0.75)
echo[dly:] = mix[:-dly] * 0.18
mix = mix + echo
fade = np.ones(N); fs = int(SR * 2.5); fade[-fs:] = np.linspace(1, 0, fs) ** 1.5
mix *= fade
mix /= np.max(np.abs(mix)) + 1e-9
mix = np.tanh(mix * 1.4) / np.tanh(1.4) * 0.89
st = np.stack([mix, mix], 1)
with wave.open('/home/claude/trailer/music.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())
print('ok', N / SR)
