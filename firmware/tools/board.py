"""Talk to a paired board over Wi-Fi: board.py send FILE.lua|FILE.afb ID | info | say "work Painting" | check

Run it with firmware/.venv/bin/python3, which firmware/setup.sh makes."""
import json, os, struct, sys, time, urllib.error, urllib.request
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

if len(sys.argv) < 2: sys.exit(__doc__)
try: pair = json.loads((Path.home() / "Library/Application Support/Askflash/pair.json").read_text())
except FileNotFoundError: sys.exit("Give the board your Wi-Fi first: zsh firmware/wifi.sh")
server, cipher = f"http://{pair['host']}:8080/", AESGCM(bytes.fromhex(pair["key"]))


def post(request, timeout=90):
    with urllib.request.urlopen(request, timeout=timeout) as r: return r.read()


def envelope(plain, path):
    challenge, iv = post(server + "challenge", 8), os.urandom(12)
    return challenge, urllib.request.Request(server + path, iv + cipher.encrypt(iv, plain, challenge), {"Content-Type": "application/octet-stream"})


def ask(plain, path="app"):
    challenge, request = envelope(plain, path)
    reply = post(request)
    return cipher.decrypt(reply[:12], reply[12:], challenge + b"\x01").decode()


def send(program, ident):
    header = struct.pack("<24siI", ident.encode()[:23], time.localtime().tm_gmtoff, int(time.time()))
    return ask(header + program, "install")


def refused(request, code):
    try: post(request)
    except urllib.error.HTTPError as e:
        assert e.code == code, e.code
        return
    raise AssertionError("The board accepted a bad request")


def lua(source):
    source = source.encode()
    return b"AFB1" + struct.pack("<I24sIIIHH", 1, b"main.lua", 0, 48, len(source), 0, 0) + source + bytes(-len(source) % 4)


def check():
    """Bad programs and forged requests must leave the installed program alone."""
    before = ask(b"info")
    for bad in ("while true do end", "function draw() os.time() end", "function draw() clear(2) end function tap() while true do end end",
                "! not code", "function draw() image('none',1,1) end", "local a={} for i=1,1e7 do a[i]={i} end function draw() end"):
        reply = send(lua(bad), "bad")
        assert reply != "installed", bad
        print("refused:", reply)
    print("refused:", send(b"AFB1" + b"\xff" * 400, "bad"))
    _, request = envelope(b"info", "app")
    post(request); refused(request, 400)
    for path in ("app", "install"):
        _, request = envelope(b"info" + bytes(200 if path == "install" else 0), path)
        request.data = request.data[:-1] + bytes([request.data[-1] ^ 1])
        refused(request, 403)
    assert ask(b"info") == before
    print("Still running", before or "nothing")


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "send":
        began, data = time.time(), Path(sys.argv[2]).read_bytes()
        if sys.argv[2].endswith(".lua"): data = lua(data.decode())
        print(send(data, sys.argv[3]), f"{len(data) >> 10} KB in {time.time() - began:.1f}s")
    elif what == "info": print(ask(b"info"))
    elif what == "say": print(ask(sys.argv[2].encode()))
    elif what == "check": check()
