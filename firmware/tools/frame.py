"""Save a small picture of what the board is showing, over USB: frame.py out.png [--tap X Y]. Needs Pillow."""
from pair import connect,comports
from pathlib import Path
import argparse,time,struct
from PIL import Image,ImageDraw
a=argparse.ArgumentParser()
a.add_argument("file",type=Path)
a.add_argument("--tap",nargs=2,type=int)
args=a.parse_args()
ports=[p.device for p in comports() if p.vid==0x303a and p.pid==0x1001]
if len(ports)!=1:raise SystemExit('Connect just the Askflash board.')
def capture(p):
    p.write(b'\nAF frame\n')
    end=time.monotonic()+7
    rows={}
    while len(rows)<117 and time.monotonic()<end:
        line=p.readline()
        if line.startswith(b'AF row '):
            v=line.split()
            if len(v)==4 and len(v[3])==468:
                rows[int(v[2])]=bytes.fromhex(v[3].decode())
    return rows
with connect(ports[0]) as p:
    p.write(b'\nAF status\n')
    time.sleep(.25)
    if args.tap:
        p.write(('AF touch %d %d 125\n'%tuple(args.tap)).encode())
        time.sleep(.28)
    rows=capture(p)
    if not rows and not args.tap:rows=capture(p)
if len(rows)!=117:raise SystemExit(f'Got {len(rows)} rows, retry')
px=struct.unpack('>13689H',b''.join(rows[y] for y in range(1,466,4)))
im=Image.new("RGB",(117,117))
im.putdata([((x>>11)*255//31,((x>>5)&63)*255//63,(x&31)*255//31) for x in px])
mask=Image.new('L',im.size);ImageDraw.Draw(mask).ellipse((0,0,116,116),fill=255)
im.putalpha(mask);im.save(args.file)
