import subprocess, os, json, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

U = '/mnt/user-data/uploads'
W, H, FPS = 1080, 1920, 30
XF = 0.7
os.makedirs('seg', exist_ok=True); os.makedirs('txt', exist_ok=True)

SERIF = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Medium.ttc'
SERIF_L = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Light.ttc'
TC = 3  # face index for Traditional Chinese in the TTC

def font(path, size):
    f = ImageFont.truetype(path, size, index=TC)
    return f

def text_png(name, lines):
    """lines: list of (text, y_center, size, light, spacing)"""
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d, ds = ImageDraw.Draw(img), ImageDraw.Draw(sh)
    for text, y, size, light, sp in lines:
        f = font(SERIF_L if light else SERIF, size)
        # manual letter spacing
        widths = [d.textlength(c, font=f) for c in text]
        tw = sum(widths) + sp * (len(text) - 1)
        x = (W - tw) / 2
        for c, cw in zip(text, widths):
            ds.text((x, y), c, font=f, fill=(40, 25, 10, 200), anchor='lm')
            d.text((x, y), c, font=f, fill=(255, 250, 240, 255), anchor='lm')
            x += cw + sp
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    out = Image.alpha_composite(sh, img)
    out = Image.alpha_composite(out, img)  # keep text crisp over glow
    p = f'txt/{name}.png'
    out.save(p)
    return p

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(' '.join(cmd)); print(r.stderr[-3000:]); sys.exit(1)

def vid_seg(i, src, ss, dur, tall, txt=None, tin=0, tout=0):
    out = f'seg/{i:02d}.mp4'
    cmd = ['ffmpeg', '-v', 'error', '-y', '-ss', str(ss), '-t', str(dur), '-i', src]
    if tall:
        fc = '[0:v]fps=30,scale=1080:1920,setsar=1[v0]'
    else:
        fc = ('[0:v]fps=30,split[a][b];[a]scale=270:360,boxblur=14:2,scale=1080:1920,'
              'eq=brightness=-0.04:saturation=0.9,setsar=1[bg];[b]scale=1080:1440,setsar=1[fg];'
              '[bg][fg]overlay=0:240[v0]')
    if txt:
        cmd += ['-loop', '1', '-t', str(dur), '-i', txt]
        fc += (f';[1:v]format=rgba,fade=t=in:st={tin}:d=0.7:alpha=1,'
               f'fade=t=out:st={tout}:d=0.7:alpha=1[t];[v0][t]overlay=shortest=1[v1]')
        last = 'v1'
    else:
        last = 'v0'
    fc += f';[{last}]format=yuv420p[v]'
    cmd += ['-filter_complex', fc, '-map', '[v]', '-an', '-r', '30', '-frames:v', str(int(round(dur * FPS))),
            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', out]
    run(cmd)
    # audio
    run(['ffmpeg', '-v', 'error', '-y', '-ss', str(ss), '-t', str(dur), '-i', src, '-vn', '-ac', '2', '-ar', '44100',
         f'seg/{i:02d}.wav'])
    return out

def photo_seg(i, src, dur, z0, z1, txt=None, tin=0, tout=0, focus=(0.5, 0.5)):
    im = ImageOps.exif_transpose(Image.open(src)).convert('RGB')
    a = np.array(im)[:, :, ::-1]
    h, w = a.shape[:2]
    # composite: blurred bg fill + 3:4 fg centered
    fg = cv2.resize(a, (W, int(round(h * W / w))), interpolation=cv2.INTER_LANCZOS4)
    small = cv2.resize(a, (W // 4, int(H / 4 * 1)), interpolation=cv2.INTER_AREA)
    sw = int(round(w * (H / 4) / h)); small = cv2.resize(a, (sw, H // 4), interpolation=cv2.INTER_AREA)
    cx = (sw - W // 4) // 2; small = small[:, cx:cx + W // 4]
    small = cv2.GaussianBlur(small, (0, 0), 9)
    bg = cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)
    bg = cv2.convertScaleAbs(bg, alpha=0.85, beta=0)
    comp = bg.copy()
    y0 = (H - fg.shape[0]) // 2
    comp[y0:y0 + fg.shape[0]] = fg
    ta = None
    if txt:
        t = cv2.imread(txt, cv2.IMREAD_UNCHANGED)
        ta = (t[:, :, :3].astype(np.float32), t[:, :, 3:].astype(np.float32) / 255)
        rows = np.where(t[:, :, 3].max(1) > 0)[0]; r0, r1 = rows.min(), rows.max() + 1
    out = f'seg/{i:02d}.mp4'
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}',
                          '-r', '30', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16',
                          '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    n = int(round(dur * FPS))
    fx, fy = focus[0] * W, focus[1] * H
    for k in range(n):
        s = k / max(1, n - 1)
        s = s * s * (3 - 2 * s)  # ease
        z = z0 + (z1 - z0) * s
        M = np.float32([[z, 0, fx - z * fx], [0, z, fy - z * fy]])
        fr = cv2.warpAffine(comp, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        if ta is not None:
            tt = k / FPS
            al = np.clip(min((tt - tin) / 0.7, (tout + 0.7 - tt) / 0.7), 0, 1)
            if al > 0:
                reg = fr[r0:r1].astype(np.float32)
                aa = ta[1][r0:r1] * al
                fr[r0:r1] = (reg * (1 - aa) + ta[0][r0:r1] * aa).astype(np.uint8)
        p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait()
    run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-t', str(dur), '-i', 'anullsrc=r=44100:cl=stereo',
         f'seg/{i:02d}.wav'])
    return out

# ---------- texts ----------
T_title = text_png('title', [('妳的小小兜風日', 1738, 78, False, 10), ('2026 . 12 . 12', 1840, 34, True, 6)])
T_walk = text_png('walk', [('慢慢走，我們陪著妳', 1785, 60, False, 6)])
T_drive = text_png('drive', [('今天，換妳開車', 1785, 60, False, 6)])
T_go = text_png('go', [('小小駕駛，出發囉！', 1560, 64, False, 6)])
T_behind = text_png('behind', [('往前開吧', 1500, 66, False, 8), ('我們一直都在妳身後', 1600, 56, False, 6)])
T_end = text_png('end', [('願妳永遠這樣笑著', 1745, 68, False, 8), ('爸爸 ・ 媽媽 ・ 妳', 1840, 36, True, 6)])

segs = [  # (kind, args)
    ('v', dict(src=f'{U}/563264e3-73Zyt1VJbn78XSvHnLMIrCir5Kvs5j0eedtpp-W2PH0.mp4', ss=0, dur=9.0, tall=False,
               txt=T_title, tin=0.6, tout=5.2)),
    ('v', dict(src=f'{U}/68885be9-video_644636444270264783-tv6YxUdj.mp4', ss=0, dur=8.4, tall=False,
               txt=T_walk, tin=1.6, tout=6.2)),
    ('p', dict(src=f'{U}/69033f0f-image.jpg', dur=4.2, z0=1.0, z1=1.06, txt=T_drive, tin=0.6, tout=3.2,
               focus=(0.55, 0.6))),
    ('v', dict(src=f'{U}/92a92ee6-IMG_9152.mov', ss=0.3, dur=12.2, tall=True, txt=T_go, tin=0.9, tout=4.2)),
    ('p', dict(src=f'{U}/016126d3-image.jpg', dur=3.6, z0=1.0, z1=1.07, focus=(0.52, 0.62))),
    ('p', dict(src=f'{U}/523ae5fe-image.jpg', dur=3.3, z0=1.07, z1=1.0, focus=(0.5, 0.55))),
    ('p', dict(src=f'{U}/f4bee14a-image.jpg', dur=3.6, z0=1.0, z1=1.07, focus=(0.47, 0.6))),
    ('v', dict(src=f'{U}/94e71ad0-IMG_9153.mov', ss=0, dur=15.0, tall=True, txt=T_behind, tin=1.2, tout=7.8)),
    ('p', dict(src=f'{U}/71b30722-image.jpg', dur=7.0, z0=1.0, z1=1.08, txt=T_end, tin=1.2, tout=99,
               focus=(0.55, 0.48))),
]
only = set(int(x) for x in sys.argv[1:]) if len(sys.argv) > 1 else None
for i, (k, a) in enumerate(segs):
    if only is not None and i not in only: continue
    a = dict(a, txt=None)  # no captions
    (vid_seg if k == 'v' else photo_seg)(i, **a)
    print('seg', i, 'done', flush=True)
json.dump([a['dur'] for k, a in segs], open('durs.json', 'w'))
