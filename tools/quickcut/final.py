import json, subprocess
d = json.load(open('durs.json')); XF = 0.7; n = len(d)
total = sum(d) - XF * (n - 1)
subprocess.run(['python3', 'music_cute.py', 'music.wav', f'{total:.3f}'], check=True)
cmd = ['ffmpeg', '-v', 'error', '-y']
for i in range(n): cmd += ['-i', f'seg/{i:02d}.mp4']
for i in range(n): cmd += ['-i', f'seg/{i:02d}.wav']
cmd += ['-i', 'music.wav']
fc = []; prev = '0:v'; off = 0; starts = [0]
for i in range(1, n):
    off += d[i - 1] - XF; starts.append(off)
    fc.append(f'[{prev}][{i}:v]xfade=transition=fade:duration={XF}:offset={off:.3f}[x{i}]'); prev = f'x{i}'
fc.append(f'[{prev}]vignette=angle=PI/6,fade=t=in:st=0:d=0.8,fade=t=out:st={total-1.5:.3f}:d=1.5,format=yuv420p[v]')
mix = []
for i in range(n):
    ms = int(starts[i] * 1000)
    fc.append(f'[{n+i}:a]volume=0.3,afade=t=in:d=0.5,afade=t=out:st={d[i]-0.6:.3f}:d=0.6,adelay={ms}|{ms}[a{i}]')
    mix.append(f'[a{i}]')
fc.append(f'[{2*n}:a]volume=0.9[m]')
fc.append(''.join(mix) + f'[m]amix=inputs={n+1}:normalize=0,atrim=0:{total:.3f},'
          f'afade=t=out:st={total-0.8:.3f}:d=0.8,alimiter=limit=0.9[a]')
cmd += ['-filter_complex', ';'.join(fc), '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'medium',
        '-crf', '23', '-r', '30', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-t', f'{total:.3f}',
        'out2.mp4']
subprocess.run(cmd, check=True)
print('total', total, 'starts', [round(s, 2) for s in starts])
