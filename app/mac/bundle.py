"""Pack a program folder for the display and run it with the display's own runtime."""
import ctypes, hashlib, json, re, struct, subprocess, tempfile, time
from pathlib import Path
from PIL import Image, ImageFilter

SIZE, C = 466, 233
LIMIT = 3 << 20
here = Path(__file__).resolve().parent


class Problem(Exception):
    pass


def render(svg):
    """The Mac's SVG renderer does not run inside every sandbox, so the helper can do it instead."""
    text = svg.read_text(errors="replace")
    box, key = Path(".requests"), hashlib.sha256(text.encode()).hexdigest()[:24]
    drawn = box / f"{key}.png"
    if not drawn.exists():
        try: return sips(svg)
        except Problem:
            if not box.is_dir(): raise
        done = box / f"{key}.done"
        done.unlink(missing_ok=True)
        (box / f"{key}.part").write_text(json.dumps({"kind": "svg", "svg": text}))
        (box / f"{key}.part").rename(box / f"{key}.json")
        end = time.monotonic() + 20
        while not done.exists() and time.monotonic() < end: time.sleep(.1)
        if not drawn.exists():
            raise Problem(f"{svg.name}: {json.loads(done.read_text())['error'] if done.exists() else 'Rendering timed out. Try again.'}")
    return Image.open(drawn).convert("RGBA")


def sips(svg):
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "out.png"
        r = subprocess.run(["/usr/bin/sips", "-s", "format", "png", str(svg), "--out", str(out)], capture_output=True, text=True)
        if r.returncode or not out.exists():
            raise Problem(f"It could not be rendered. Give it a viewBox plus width and height in pixels.")
        return Image.open(out).convert("RGBA").copy()


def picture(path):
    im = render(path) if path.suffix == ".svg" else Image.open(path)
    return im.convert("RGBA")


def encode(im):
    """RGB565 with ordered dither so gradients stay smooth, then 8-bit coverage."""
    import numpy as np
    a = np.asarray(im).astype(np.int32)
    if a[..., 3].min() < 255:
        # Carry colors past the edge, because scaled images blend with their neighbors.
        solid = np.asarray(im.convert("RGBa").filter(ImageFilter.BoxBlur(2))).astype(np.int32)
        spread = np.minimum(255, solid[..., :3] * 255 // np.maximum(1, solid[..., 3:]))
        a[..., :3] = np.where(a[..., 3:] < 8, spread, a[..., :3])
    h, w = a.shape[:2]
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])
    grid = np.tile(bayer, (h // 4 + 1, w // 4 + 1))[:h, :w]
    r = np.minimum(255, a[..., 0] + grid // 2) >> 3
    g = np.minimum(255, a[..., 1] + grid // 4) >> 2
    b = np.minimum(255, a[..., 2] + grid // 2) >> 3
    color = (r << 11 | g << 5 | b).astype("<u2").tobytes()
    cover = a[..., 3].astype(np.uint8)
    return (2, color) if cover.min() == 255 else (1, color + cover.tobytes())


def pack(folder):
    folder = Path(folder)
    source = (folder / "main.lua").read_bytes() if (folder / "main.lua").exists() else b""
    if not source.strip():
        raise Problem("main.lua is missing or empty")
    parts, seen = [("main.lua", 0, source, 0, 0)], set()
    files = sorted((folder / "assets").glob("*")) if (folder / "assets").exists() else []
    for path in files:
        if path.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp", ".svg"):
            continue
        name = path.stem
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,23}", name) or name in seen:
            raise Problem(f"Rename assets/{path.name}: unique names, 1 to 23 letters, digits, - or _")
        seen.add(name)
        im = picture(path)
        if max(im.size) > 2048:
            raise Problem(f"assets/{path.name} is {im.size[0]}x{im.size[1]}. Resize it to the size it is drawn at.")
        kind, data = encode(im)
        parts.append((name, kind, data, *im.size))
    if len(parts) > 65:
        raise Problem("Use at most 64 images. Combine frames into sprite sheets.")
    at, table, body = 8 + 40 * len(parts), b"", b""
    for name, kind, data, w, h in parts:
        table += struct.pack("<24sIIIHH", name.encode(), kind, at + len(body), len(data), w, h)
        body += data + bytes(-len(data) % 4)
    out = b"AFB1" + struct.pack("<I", len(parts)) + table + body
    if len(out) > LIMIT:
        big = sorted(parts[1:], key=lambda p: -len(p[2]))[:4]
        raise Problem(f"The program is {len(out) >> 10} KB and {LIMIT >> 10} KB fit. Largest: "
                      + ", ".join(f"{p[0]} {p[3]}x{p[4]} {len(p[2]) >> 10} KB" for p in big))
    return out


lib = ctypes.CDLL(str(here / "build/libaskflash.dylib"))
lib.af_open.restype = ctypes.c_void_p
lib.af_open.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_uint32]
lib.af_error.restype = ctypes.c_char_p
lib.af_saved.restype = ctypes.c_size_t
for name in ("error", "draw", "press", "drag", "release", "shake", "tilt", "clock", "dirty", "saved", "restore", "cost", "uses", "destroy"):
    getattr(lib, "af_" + name).argtypes = {
        "draw": [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_double],
        "press": [ctypes.c_void_p] + [ctypes.c_int] * 2, "drag": [ctypes.c_void_p] + [ctypes.c_int] * 2,
        "release": [ctypes.c_void_p] + [ctypes.c_int] * 3, "tilt": [ctypes.c_void_p] + [ctypes.c_float] * 3,
        "clock": [ctypes.c_void_p, ctypes.c_int64], "saved": [ctypes.c_void_p, ctypes.c_char_p],
        "restore": [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t],
        "cost": [ctypes.c_void_p] + [ctypes.POINTER(ctypes.c_int)] * 3}.get(name, [ctypes.c_void_p])


class Device:
    """The runtime, driven the way the firmware drives it."""

    def __init__(self, data, seed=1, saved=b"", clock=0):
        self.data, self.clock0, self.t = data, clock, 0.0
        self.pixels = (ctypes.c_uint16 * (SIZE * SIZE))()
        self.vm = lib.af_open(data, len(data), seed)
        if saved:
            lib.af_restore(self.vm, saved, len(saved))
        self.check()

    def check(self):
        error = lib.af_error(self.vm).decode("utf8", "replace")
        if error:
            raise Problem(error)

    def frame(self, t):
        self.t = t
        if self.clock0:
            lib.af_clock(self.vm, int(self.clock0 + t))
        lib.af_draw(self.vm, self.pixels, t)
        self.check()

    def press(self, x, y): lib.af_press(self.vm, x, y); self.check()
    def drag(self, x, y): lib.af_drag(self.vm, x, y); self.check()
    def release(self, x, y, tapped): lib.af_release(self.vm, x, y, tapped); self.check()
    def shake(self): lib.af_shake(self.vm); self.check()
    def tilt(self, x, y, z): lib.af_tilt(self.vm, x, y, z)

    def cost(self):
        out = [ctypes.c_int() for _ in range(3)]
        lib.af_cost(self.vm, *map(ctypes.byref, out))
        return tuple(o.value for o in out)

    def saved(self):
        buf = ctypes.create_string_buffer(2048)
        size = lib.af_saved(self.vm, buf)
        return buf.raw[:size]

    def image(self):
        import numpy as np
        p = np.frombuffer(self.pixels, "<u2").reshape(SIZE, SIZE).astype(np.uint32)
        rgb = np.stack([(p >> 11) * 255 // 31, (p >> 5 & 63) * 255 // 63, (p & 31) * 255 // 31], -1).astype(np.uint8)
        return Image.fromarray(rgb)

    def close(self):
        if self.vm:
            lib.af_destroy(self.vm)
            self.vm = None

    def __del__(self): self.close()
