"""Connect an iPhone to this Mac: phone.py | phone.py off"""
import os, subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path

here = Path(__file__).resolve().parent
keys = Path.home() / "Library/Application Support/Askflash/studio.json"
if not keys.exists():   # Askflash was never opened on this Mac
    subprocess.run(["open", str(here / "Askflash.app")], check=True)
    for _ in range(80):
        if keys.exists(): break
        time.sleep(.5)
from client import access, call

QR = """
ObjC.import('CoreImage'); ObjC.import('AppKit');
const data = $.NSFileHandle.fileHandleWithStandardInput.readDataToEndOfFile;
const filter = $.CIFilter.filterWithName('CIQRCodeGenerator');
filter.setValueForKey(data, 'inputMessage'); filter.setValueForKey('L', 'inputCorrectionLevel');
const map = $.NSBitmapImageRep.alloc.initWithCIImage(filter.outputImage);
const rows = [];
for (let y = 0; y < map.pixelsHigh; y++) { let row = ''; for (let x = 0; x < map.pixelsWide; x++) row += map.colorAtXY(x, y).redComponent < 0.5 ? '1' : '0'; rows.push(row); }
rows.join(' ');
"""


def ready():
    try: urllib.request.urlopen(f"http://127.0.0.1:{access['port']}/status", timeout=3)
    except urllib.error.HTTPError: return True   # it answers, and wants the key
    except OSError: return False
    return True


def rows(link):
    return subprocess.run(["osascript", "-l", "JavaScript", "-e", QR], input=link, capture_output=True, text=True, check=True, timeout=30).stdout.split()


STAR = "57.4,4 60.7,27.6 75.6,26.5 71.8,40.3 91,49.5 69.3,56.6 72.5,70.1 60.2,71 54.3,92.6 43,71.5 28.9,78.5 28.3,63.4 9,60.7 25,47.2 16.5,35.3 28.7,30.6 28.3,10.9 44.7,24.2"
PAGE = """<!doctype html><meta charset="utf-8"><title>Askflash</title>{again}
<style>body{{margin:0;height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:30px;background:#f5f5f5;color:#0b0b0b;font:700 34px/1.1 Inter,-apple-system,sans-serif;letter-spacing:-.03em}}
.card{{background:#fff;border-radius:40px;padding:18px;line-height:0}}</style>
<svg width="{size}" viewBox="0 0 96 96"><polygon points="{star}" fill="#ffd60a" stroke="#ffd60a" stroke-width="6" stroke-linejoin="round"/></svg>
{middle}<div>{words}</div>"""


def page(words, code=None):
    """The browser shows this file and reloads it until the phone has connected."""
    middle = ""
    if code:
        n = len(code[0])
        squares = "".join(f"M{x} {y}h1v1h-1z" for y, r in enumerate(code) for x, c in enumerate(r) if c == "1")
        middle = f'<div class="card"><svg width="380" viewBox="-2 -2 {n + 4} {n + 4}" shape-rendering="crispEdges"><path d="{squares}"/></svg></div>'
    part = file.with_suffix(".part")
    with open(part, "w", opener=lambda p, flags: os.open(p, flags, 0o600)) as f:
        f.write(PAGE.format(again='<meta http-equiv="refresh" content="1">' if code else "", size=72 if code else 190, star=STAR, middle=middle, words=words))
    part.rename(file)


file = Path.home() / "Library/Application Support/Askflash/connect.html"
if not ready():
    subprocess.run(["open", str(here / "Askflash.app")], check=True)
    end = time.time() + 40
    while not ready():
        if time.time() > end: sys.exit("Askflash did not start.")
        time.sleep(.5)
if sys.argv[1:] == ["off"]:
    call("phone/off", {})
    sys.exit("Disconnected. No phone can reach this Mac now.")
page("Scan with your iPhone", rows(call("phone", {})["link"]))
if not sys.argv[1:]: subprocess.run(["open", str(file)], check=True)
while (state := call("phone"))["waiting"]: time.sleep(1)
page("Connected" if state["connected"] else "That code has expired")
time.sleep(6)
file.unlink(missing_ok=True)
