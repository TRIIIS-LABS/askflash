"""The workbench an AI builder uses inside a project folder. See guide.md."""
import argparse, calendar, json, math, random, re, sys, time, uuid
from datetime import datetime
from pathlib import Path
from PIL import Image, ImageDraw
import bundle
from bundle import Device, Problem, SIZE

FPS = 25


def script(text):
    """'0.5 tap 233 233; 1 drag 100 233 360 233; 2 tilt 0.6 0; 3 shake'"""
    events = []
    for part in filter(None, (p.strip() for p in (text or "").split(";"))):
        words = part.split()
        try:
            at, what, args = float(words[0]), words[1], [float(w) for w in words[2:]]
            if {"tap": 2, "press": 3, "drag": 4, "tilt": 2, "shake": 0}[what] != len(args):
                raise ValueError
        except (ValueError, KeyError, IndexError):
            raise Problem(f"Cannot read '{part}'. Use: SECONDS tap X Y | press X Y SECONDS | drag X1 Y1 X2 Y2 | tilt X Y | shake")
        if what == "tap":
            events += [(at, "press", args), (at + .08, "tap", args)]
        elif what == "press":
            events += [(at, "press", args[:2]), (at + args[2], "release", args[:2])]
        elif what == "drag":
            x, y, u, v = args
            events += [(at, "press", [x, y])]
            events += [(at + .04 * i, "drag", [x + (u - x) * i / 10, y + (v - y) * i / 10]) for i in range(1, 11)]
            events += [(at + .44, "release", [u, v])]
        else:
            events.append((at, what, args))
    return sorted(events, key=lambda e: e[0])


def play(device, events, seconds, each=lambda t: None, start=0.0):
    queue = list(events)
    for n in range(int(seconds * FPS) + 1):
        t = n / FPS
        while queue and queue[0][0] <= t:
            _, what, a = queue.pop(0)
            if what == "press": device.press(int(a[0]), int(a[1]))
            elif what == "drag": device.drag(int(a[0]), int(a[1]))
            elif what == "release": device.release(int(a[0]), int(a[1]), 0)
            elif what == "tap": device.release(int(a[0]), int(a[1]), 1)
            elif what == "shake": device.shake()
            elif what == "tilt": device.tilt(a[0], a[1], math.sqrt(max(0, 1 - a[0] ** 2 - a[1] ** 2)))
        device.frame(start + t)
        each(t)


def clock(text):
    if not text:
        now = datetime.now()
    else:
        try:
            now = datetime.fromisoformat(text) if "-" in text else datetime.combine(datetime.now(), datetime.strptime(text, "%H:%M").time())
        except ValueError:
            raise Problem("Use --clock 18:30 or --clock 2026-12-24T18:30")
    return calendar.timegm(now.timetuple())


def frame_ms(cost):
    """Board time per frame, fitted to measurements on the real display."""
    steps, pixels, _ = cost
    return max(29, 12 + steps * 2.2 + pixels / 7000)


def check(args):
    root = Path.cwd()
    data = bundle.pack(root)
    at = [float(x) for x in args.at.split(",")] if args.at else [i * args.seconds / 7 for i in range(8)]
    seconds = max([args.seconds, *at])
    events = script(args.do) if args.do is not None else script("1 tap 233 233; 2 tap 150 300; 2.8 drag 120 233 340 233")
    device = Device(data, seed=args.seed, clock=clock(args.clock))
    shots, costs, wanted = [], [], sorted(at)

    def each(t):
        costs.append(device.cost())
        while wanted and wanted[0] <= t + 1e-6:
            shots.append((wanted.pop(0), device.image()))
    play(device, events, seconds, each)
    saved, uses = device.saved(), bundle.lib.af_uses(device.vm)
    device.close()

    # Restart with what it saved, then poke at it for a while at random.
    device, rng = Device(data, seed=2, saved=saved, clock=clock(args.clock)), random.Random(5)
    chaos = []
    for i in range(60):
        x, y, u, v = (rng.randint(40, 425) for _ in range(4))
        chaos.append(f"{i * .5 + .1} " + rng.choice([f"tap {x} {y}"] * 3 + [f"drag {x} {y} {u} {v}", "shake", f"tilt {rng.uniform(-.9, .9)} {rng.uniform(-.4, .4)}"]))
    try:
        play(device, script(";".join(chaos)), 30, lambda t: costs.append(device.cost()))
    except Problem as e:
        raise Problem(f"Ran as scripted, then failed under random input after a restart: {e}")
    device.close()

    columns = min(4, len(shots))
    tile, gap = args.size, 14
    rows = -(-len(shots) // columns)
    sheet = Image.new("RGB", (columns * (tile + gap) + gap, rows * (tile + gap + 22) + gap), (120, 120, 124))
    mask = Image.new("L", (SIZE, SIZE))
    ImageDraw.Draw(mask).ellipse((0, 0, SIZE - 1, SIZE - 1), fill=255)
    pen = ImageDraw.Draw(sheet)
    for i, (t, im) in enumerate(shots):
        x, y = gap + i % columns * (tile + gap), gap + i // columns * (tile + gap + 22)
        sheet.paste(im.resize((tile, tile), Image.LANCZOS), (x, y), mask.resize((tile, tile)))
        pen.text((x + tile // 2 - 12, y + tile + 4), f"{t:.1f}s", fill="white")
    sheet.save(root / "preview.png")
    icon = shots[min(1, len(shots) - 1)][1].resize((156, 156), Image.LANCZOS)
    icon.putalpha(mask.resize((156, 156), Image.LANCZOS))
    icon.save(root / "icon.png")
    (root / "program.afb").write_bytes(data)

    slow = max(costs, key=frame_ms)
    fps = 1000 / max(frame_ms(c) for c in costs)
    typical = 1000 / (sum(map(frame_ms, costs)) / len(costs))
    blank = all(len(im.resize((40, 40)).getcolors(1600)) == 1 for _, im in shots)
    print(f"OK. {len(data) >> 10} KB of {bundle.LIMIT >> 10} KB. About {typical:.0f} fps on the display, {fps:.0f} at worst"
          f" ({slow[0]}k steps, {slow[1] // 1000}k pixels, {slow[2] >> 10} KB memory).")
    if fps < 14: print("SLOW: under 14 fps at worst. Draw fewer large blended or scaled images, or do less Lua work per frame.")
    if blank: print("BLANK: every captured frame is one flat color.")
    if len({im.tobytes() for _, im in shots}) == 1: print("STILL: nothing changed on screen during this run.")
    used = [n for n, bit in (("tilt", 1), ("shake", 2)) if uses & bit]
    if used and args.do is None: print(f"It uses {' and '.join(used)}. Test that with --do.")
    print("Look at preview.png now.")


def trim(im, size=None):
    im = im.convert("RGBA")
    box = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    if box: im = im.crop(box)
    if size and max(im.size) != size:
        k = size / max(im.size)
        im = im.convert("RGBa").resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS).convert("RGBA")
    return im


def valid(name):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,23}", name):
        raise Problem(f"'{name}' is not a usable name. Use up to 23 letters, digits, - or _.")
    return name


def fit(args):
    im = trim(bundle.picture(Path(args.source)), args.size)
    Path("assets").mkdir(exist_ok=True)
    im.save(f"assets/{valid(args.name)}.png")
    print(f"assets/{args.name}.png is {im.width}x{im.height}")


def ask(requests, wait):
    """Hand work to the Askflash helper, which is allowed online. Files are the only channel."""
    box = Path(".requests")
    box.mkdir(exist_ok=True)
    jobs = []
    for r in requests:
        path = box / f"{uuid.uuid4().hex}.json"
        path.with_suffix(".part").write_text(json.dumps(r))
        path.with_suffix(".part").rename(path)
        jobs.append((r, path.with_suffix(".done")))
    end, failed = time.monotonic() + wait, False
    for r, done in jobs:
        while not done.exists() and time.monotonic() < end:
            time.sleep(.3)
        reply = json.loads(done.read_text()) if done.exists() else {"error": "Timed out. Make it another way."}
        if "error" in reply:
            failed = True
            print(f"{r['name']}: {reply['error']}")
            continue
        im = trim(Image.open(reply["file"]), r.get("size")) if r.get("size") else Image.open(reply["file"]).convert("RGBA")
        if r.get("full"):
            k = SIZE / min(im.size)
            im = im.resize((math.ceil(im.width * k), math.ceil(im.height * k)), Image.LANCZOS)
            x, y = (im.width - SIZE) // 2, (im.height - SIZE) // 2
            im = im.crop((x, y, x + SIZE, y + SIZE)).convert("RGB")
        Path("assets").mkdir(exist_ok=True)
        if r.get("size") or r.get("full"):
            im.save(f"assets/{r['name']}.png")
            print(f"assets/{r['name']}.png is {im.width}x{im.height}. The original is {reply['file']}. Look at it.")
        else:
            print(f"Saved {reply['file']}, {im.width}x{im.height}. Look at it, then use fit.")
    if failed: sys.exit(1)


def art(args):
    if len(args.items) % 2: raise Problem('Use pairs: art NAME:SIZE "description" [NAME:SIZE "description" ...]')
    jobs = []
    for spec, prompt in zip(args.items[::2], args.items[1::2]):
        name, _, size = spec.partition(":")
        full = size == "full"
        if not full and not re.fullmatch(r"[1-9][0-9]{1,3}", size): raise Problem(f"Give '{name}' a size, like {name}:240 or {name}:full")
        jobs.append({"kind": "art", "name": valid(name), "prompt": prompt, "size": None if full else int(size), "full": full})
    ask(jobs, 420)


def fetch(args):
    ask([{"kind": "fetch", "name": valid(args.name), "url": args.url, "size": args.size}], 60)


def main():
    p = argparse.ArgumentParser(prog="./askflash")
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("check", help="pack, run, stress and photograph the program")
    c.add_argument("--do", help="'0.5 tap 233 233; 1 drag 100 233 360 233; 2 press 233 233 1; 3 tilt 0.6 0; 4 shake'")
    c.add_argument("--seconds", type=float, default=5)
    c.add_argument("--at", help="exact moments to photograph, e.g. 0,0.6,1.2")
    c.add_argument("--clock", help="pretend local time, e.g. 18:30")
    c.add_argument("--seed", type=int, default=1)
    c.add_argument("--size", type=int, default=233, help="photo size, up to 466")
    c.set_defaults(run=check)
    f = sub.add_parser("fit", help="trim and resize an image into assets/")
    f.add_argument("source"); f.add_argument("name"); f.add_argument("size", type=int); f.set_defaults(run=fit)
    a = sub.add_parser("art", help="paint new images")
    a.add_argument("items", nargs="+", help='NAME:SIZE "description", repeated'); a.set_defaults(run=art)
    g = sub.add_parser("fetch", help="download an image into art/")
    g.add_argument("url"); g.add_argument("name"); g.add_argument("--size", type=int); g.set_defaults(run=fetch)
    args = p.parse_args()
    try:
        args.run(args)
    except Problem as e:
        print(f"FAILED: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
