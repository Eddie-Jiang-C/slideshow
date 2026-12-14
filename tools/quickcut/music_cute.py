"""Bouncy, cute glockenspiel + marimba + shaker tune in C major. Usage: music_cute.py out.wav total_seconds"""
import sys, numpy as np, wave

SR = 44100
out, total = sys.argv[1], float(sys.argv[2])
BPM = 112
beat = 60 / BPM
bar = 4 * beat
rng = np.random.default_rng(7)
N = {'C':0,'C#':1,'D':2,'Eb':3,'E':4,'F':5,'F#':6,'G':7,'Ab':8,'A':9,'Bb':10,'B':11}
def hz(name):
    p, o = name[:-1], int(name[-1])
    return 440 * 2 ** ((12 * (o + 1) + N[p] - 69) / 12)

L = int(SR * (total + 3)); buf = np.zeros(L)
def add(start, x, pan=0.0):
    s = int(start * SR)
    if s >= L: return
    e = min(L, s + len(x)); buf[s:e] += x[:e - s]

def glock(f, dur, v):
    t = np.arange(int(SR * (dur + 1.2))) / SR
    x = (np.sin(2*np.pi*f*t) * np.exp(-t*3.2)
         + 0.35*np.sin(2*np.pi*f*2.76*t) * np.exp(-t*9)
         + 0.12*np.sin(2*np.pi*f*5.40*t) * np.exp(-t*16))
    x *= (1 - np.exp(-t*900))
    x *= np.where(t > dur, np.exp(-(t-dur)*8), 1)
    return x * v

def marimba(f, dur, v, dec=7):
    t = np.arange(int(SR * (dur + 0.6))) / SR
    x = (np.sin(2*np.pi*f*t) * np.exp(-t*dec)
         + 0.25*np.sin(2*np.pi*f*4*t) * np.exp(-t*dec*3)
         + 0.08*np.sin(2*np.pi*f*10*t) * np.exp(-t*dec*6))
    x *= (1 - np.exp(-t*1200))
    return x * v

def noise_hit(dur, v, hp_a=0.0, dec=60):
    n = int(SR * dur); t = np.arange(n) / SR
    x = rng.standard_normal(n)
    x = np.diff(np.concatenate([[0], x]))  # crude high-pass
    if hp_a: x = np.diff(np.concatenate([[0], x]))
    return x * np.exp(-t*dec) * v

chords = {
    'C': ('C3', ['C4', 'E4', 'G4']),
    'G': ('G2', ['B3', 'D4', 'G4']),
    'Am': ('A2', ['A3', 'C4', 'E4']),
    'F': ('F2', ['A3', 'C4', 'F4']),
}
prog = ['C', 'G', 'Am', 'F', 'C', 'G', 'F', 'G']
melA = [
    [('E5',.5),('G5',.5),('C6',1),('G5',.5),('E5',.5),('G5',1)],
    [('D5',.5),('G5',.5),('B5',1),('A5',.5),('G5',.5),('D5',1)],
    [('C5',.5),('E5',.5),('A5',1),('G5',.5),('A5',.5),('C6',1)],
    [('A5',.75),('G5',.25),('F5',.5),('A5',.5),('C6',2)],
    [('G5',.5),('E5',.5),('G5',.5),('C6',.5),('E6',1),('D6',1)],
    [('B5',.5),('G5',.5),('D6',1),('B5',.5),('A5',.5),('G5',1)],
    [('A5',.5),('C6',.5),('A5',.5),('F5',.5),('G5',.5),('A5',.5),('B5',1)],
    [('D6',1),('B5',.5),('G5',.5),('D5',1),(None,1)],
]
# second phrase: playful sixteenth pickups, octave sparkle
melB = [
    [('C6',.5),('C6',.25),('D6',.25),('E6',1),('C6',.5),('G5',.5),('E5',1)],
    [('D5',.5),('G5',.5),('B5',.5),('D6',.5),('C6',.5),('B5',.5),('G5',1)],
    [('A5',.5),('A5',.25),('B5',.25),('C6',1),('E6',.5),('C6',.5),('A5',1)],
    [('F5',.5),('A5',.5),('C6',.5),('F6',.5),('E6',1),('C6',1)],
    melA[4], melA[5], melA[6],
    [('B5',.5),('D6',.5),('G6',1),('F6',.5),('D6',.5),('B5',1)],
]

nbars = int((total - 2.5) // bar)
intro = 3
phr = [melA, melB, melA, melB]
for b in range(nbars):
    ch = ['C','F','G'][b] if b < intro else prog[(b - intro) % 8]; bass, tri = chords[ch]; bs = b * bar
    # oom-pah: bass on 1 & 3, short chord stabs on the "and"s of 2 & 4 plus beats 2 & 4
    add(bs, marimba(hz(bass), .3, .55, 6)); add(bs + 2*beat, marimba(hz(bass)*1.5 if ch != 'Am' else hz(bass)*1.5, .3, .42, 6))
    for off in (1, 3):
        for n in tri: add(bs + off*beat, marimba(hz(n), .15, .16, 10))
    for off in (1.5, 3.5):
        for n in tri: add(bs + off*beat, marimba(hz(n), .1, .08, 12))
    # shaker 8ths, clap-ish on 2 & 4
    if b >= 1:
        for k in range(8):
            add(bs + k*beat/2, noise_hit(.06, .05 if k % 2 else .025, 1, 70))
        for off in (1, 3):
            add(bs + off*beat, noise_hit(.12, .12, 0, 35))
    # melody
    if b >= intro:
        mi = b - intro
        ph = phr[(mi // 8) % 4]
        tt = bs
        for n, d in ph[mi % 8]:
            if n: add(tt, glock(hz(n), d*beat*0.55, .32))
            tt += d*beat
# ending sparkle: rising C arpeggio then a final ring
end = nbars * bar
for k, n in enumerate(['C5', 'E5', 'G5', 'C6', 'E6', 'G6']):
    add(end + k*beat/4, glock(hz(n), .5, .26))
add(end + 1.5*beat, glock(hz('C7'), 1.0, .22))
add(end, marimba(hz('C3'), .6, .55, 4))
for n in ['C4', 'E4', 'G4']: add(end, marimba(hz(n), .6, .18, 4))

# light room reverb
rev = buf.copy()
for d, g in [(0.023, .22), (0.041, .18), (0.067, .14), (0.101, .1), (0.157, .07)]:
    k = int(d*SR); tmp = np.zeros_like(buf); tmp[k:] = buf[:-k]*g; rev += tmp
x = rev[:int(SR*total)]
fi = int(SR*0.3); x[:fi] *= np.linspace(0, 1, fi)
fo = int(SR*0.8); x[-fo:] *= np.linspace(1, 0, fo)
x = x / np.max(np.abs(x)) * 0.62
st = np.stack([x, np.roll(x, 180)*0.97], 1)
with wave.open(out, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st*32767).astype(np.int16).tobytes())
print('bars', nbars, 'end', end, 'total', total)
