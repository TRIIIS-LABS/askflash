"""Put your Wi-Fi details and a new private key on the board over USB: pair.py setup | refresh | status | tap

The Wi-Fi password goes to the board only and is never written to this computer. The key and the
board's address are kept in pair.json, where Askflash on the Mac looks for them."""
import argparse, contextlib, getpass, json, os, re, secrets, sys, time
from pathlib import Path
import serial
from serial.tools.list_ports import comports

pair = Path.home() / 'Library/Application Support/Askflash/pair.json'


def find():
    ports = [p.device for p in comports() if p.vid == 0x303a and p.pid == 0x1001]
    if len(ports) == 1: return ports[0]
    if ports: raise SystemExit('More than one board is plugged in. Leave only the Askflash board, or add --port with one of: ' + ', '.join(ports))
    raise SystemExit('No board found. Plug it in by USB-C, without a battery. Many cables only charge, so try another one.')


def connect(device):
    p = serial.Serial(None, 115200, timeout=.15, write_timeout=1)
    p.port = device
    p.dtr = p.rts = True
    p.open()
    p.reset_input_buffer()
    return p


def ask(p, seconds):
    """The board's own status line, or None."""
    end, again = time.monotonic() + seconds, 0
    while time.monotonic() < end:
        if time.monotonic() > again:
            p.write(b'\nAF status\n')
            again = time.monotonic() + 1
        line = p.readline().decode('ascii', 'ignore').strip()
        if line.startswith('AF live '): return line


def live(device, seconds):
    with connect(device) as p: return ask(p, seconds)


def save(key, host):
    pair.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    tmp = pair.with_suffix('.tmp')
    tmp.unlink(missing_ok=True)
    with open(tmp, 'x', opener=lambda path, flags: os.open(path, flags, 0o600)) as f: json.dump(dict(host=host, key=key), f)
    tmp.replace(pair)


def locate(port, seconds):
    """Wait until the board is on Wi-Fi and keep its address."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        with contextlib.suppress(OSError, SystemExit):   # it goes away for a moment while it restarts
            host = re.search(r'ip=(\d+\.\d+\.\d+\.\d+)', live(port or find(), 3) or '')
            if host:
                save(json.loads(pair.read_text())['key'], host[1])
                print('The board is on your Wi-Fi at', host[1])
                return
        time.sleep(1)
    raise SystemExit('The board is not on your Wi-Fi. Check the name and the password, and that the network is 2.4 GHz with WPA2 or newer. Then run this again.')


def setup(port):
    if not sys.stdin.isatty(): raise SystemExit('Run this yourself in your own Terminal window, so that nobody else sees your Wi-Fi password.')
    with connect(port or find()) as p:
        if not ask(p, 6): raise SystemExit('The board does not answer. Is the Askflash firmware on it?')
        print('Board found. The password stays invisible while you type it.')
        ssid = input('Wi-Fi name: ').encode()
        password = getpass.getpass('Wi-Fi password: ').encode()
        if not 1 <= len(ssid) <= 32: raise SystemExit('A Wi-Fi name has 1 to 32 characters. Run this again.')
        if not 8 <= len(password) <= 63: raise SystemExit('A Wi-Fi password has 8 to 63 characters. Run this again.')
        key = secrets.token_hex(32)
        p.reset_input_buffer()
        p.write(f'AF setup {ssid.hex()} {password.hex()} {key}\n'.encode())
        end = time.monotonic() + 6
        while not p.readline().startswith(b'AF paired'):
            if time.monotonic() > end: raise SystemExit('The board did not confirm. Unplug it, plug it in and run this again.')
    save(key, '')
    print('Saved on the board. It restarts and joins your Wi-Fi, which takes up to a minute.')
    time.sleep(2)
    locate(port, 50)
    print('Done. If an iPhone was already connected, connect it again.')


def main():
    a = argparse.ArgumentParser()
    a.add_argument('action', choices=['setup', 'status', 'tap', 'refresh'])
    a.add_argument('--port')
    args = a.parse_args()
    if args.action == 'setup': return setup(args.port)
    if args.action == 'refresh':
        if not pair.exists(): raise SystemExit('Run setup first.')
        return locate(args.port, 20)
    with connect(args.port or find()) as p:
        line = ask(p, 6)
        if not line: raise SystemExit('The board does not answer. Is the Askflash firmware on it?')
        print(line, flush=True)
        if args.action == 'tap':
            p.write(b'AF touch 233 233 145\n')
            time.sleep(.45)
        p.write(b'\nAF status\n')
        end = time.monotonic() + 3.4
        while time.monotonic() < end:
            line = p.readline().decode('ascii', 'ignore').strip()
            if line.startswith(('AF live', 'AF health', 'AF tap', 'AF online', 'AF reconnect')): print(line)


if __name__ == '__main__': main()
