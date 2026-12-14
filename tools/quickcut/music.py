"""Gentle music-box / soft piano bed in F major, I-V-vi-IV. Usage: music.py out.wav total_seconds"""
import sys, numpy as np, wave

SR = 44100
out, total = sys.argv[1], float(sys.argv[2])
BPM = 72
beat = 60 / BPM
bar = 4 * beat

def hz(n):  # n = midi
    return 440 * 2 ** ((n - 69) / 12)

N = {'C':0,'C#':1,'D':2,'Eb':3,'E':4,'F':5,'F#':6,'G':7,'Ab':8,'A':9,'Bb':10,'B':11}
def m(name):  # 'A4' -> midi
    p, o = name[:-1], int(name[-1])
    return 12 * (o + 1) + N[p]

def tone(f, dur, vel, bright=1.0):
    t = np.arange(int(SR * (dur + 2.5))) / SR
    env = np.exp(-t * 2.2) * (1 - np.exp(-t * 400))
    sig = np.zeros_like(t)
    for k, a in [(1, 1.0), (2, 0.42 * bright), (3, 0.16 * bright), (4, 0.07 * bright), (5, 0.03 * bright)]:
        sig += a * np.sin(2 * np.pi * f * k * t * (1 + 0.0004 * k)) * np.exp(-t * 0.9 * k)
    sig += 0.25 * np.sin(2 * np.pi * f * 1.002 * t)  # slight chorus
    # release after note length
    rel = np.where(t > dur, np.exp(-(t - dur) * 3.0), 1.0)
    return sig * env * rel * vel

L = int(SR * (total + 4))
buf = np.zeros(L)
def put(start, f, dur, vel, bright=1.0):
    s = int(start * SR)
    if s >= L: return
    x = tone(f, dur, vel, bright)
    e = min(L, s + len(x))
    buf[s:e] += x[:e - s]

chords = {
    'F': ['F2', 'F3', 'A3', 'C4', 'F4'],
    'C': ['C3', 'C3', 'E3', 'G3', 'C4'],
    'Dm': ['D3', 'D3', 'F3', 'A3', 'D4'],
    'Bb': ['Bb2', 'Bb2', 'D3', 'F3', 'Bb3'],
}
prog = ['F', 'C', 'Dm', 'Bb', 'F', 'C', 'Bb', 'C']
melA = [
    [('A4',1),('C5',1),('F5',2)],
    [('E5',1),('D5',1),('C5',2)],
    [('D5',1),('F5',1),('A5',1.5),('G5',.5)],
    [('F5',2),('D5',2)],
    [('C5',1),('A4',1),('C5',1),('F5',1)],
    [('G5',2),('E5',1),('C5',1)],
    [('D5',1),('F5',1),('Bb5',1),('A5',1)],
    [('G5',3),(None,1)],
]
melB = melA[:6] + [
    [('D5',1),('F5',1),('Bb5',1),('A5',1)],
    [('G5',1.5),('A5',.5),('E5',2)],
]

nbars = int(np.ceil((total - 3) / bar))
t0 = 0.0
for b in range(nbars):
    ch = prog[b % 8]
    notes = chords[ch]
    bs = t0 + b * bar
    # bass
    put(bs, hz(m(notes[0])), bar, 0.30, 0.6)
    # arpeggio eighths: 1 2 3 4 3 2 3 4 pattern
    pat = [1, 2, 3, 4, 3, 2, 3, 4]
    for i, p in enumerate(pat):
        put(bs + i * beat / 2, hz(m(notes[p])), beat, 0.11 if i % 2 else 0.14, 0.8)
    # melody from bar 2 on (bar 0-1 intro arpeggio only)
    if b >= 2:
        phrase = melA if ((b - 2) // 8) % 2 == 0 else melB
        mb = (b - 2) % 8
        tt = bs
        for nn, d in phrase[mb]:
            if nn:
                put(tt, hz(m(nn)) * 2, d * beat, 0.20, 0.5)  # octave up: music-box sparkle
                put(tt, hz(m(nn)), d * beat, 0.16, 1.0)
            tt += d * beat
# final F chord
end = t0 + nbars * bar
for n, v in zip(['F2', 'C4', 'F4', 'A4', 'C5', 'F5'], [0.3, 0.13, 0.13, 0.13, 0.13, 0.2]):
    put(end, hz(m(n)), 3.0, v, 0.7)

# simple reverb: a few feedback delays
rev = buf.copy()
for d, g in [(0.031, .35), (0.047, .3), (0.071, .25), (0.113, .2), (0.173, .15), (0.29, .1)]:
    k = int(d * SR)
    tmp = np.zeros_like(buf); tmp[k:] = buf[:-k] * g
    rev += tmp
x = rev[:int(SR * total)]
# fades
fi = int(SR * 1.5); fo = int(SR * 4)
x[:fi] *= np.linspace(0, 1, fi)
x[-fo:] *= np.linspace(1, 0, fo) ** 1.5
x = x / np.max(np.abs(x)) * 0.6
st = np.stack([x, np.roll(x, 220) * 0.97], 1)  # light stereo width
with wave.open(out, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())
print('bars', nbars, 'music end', end)
