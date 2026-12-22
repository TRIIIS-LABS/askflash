"""Puts the ready-made firmware from prebuilt/ on the board over USB. Started by flash.sh."""
import argparse, contextlib, hashlib, re, subprocess, sys, tempfile, time
from pathlib import Path
from pair import find, live

files = Path(__file__).resolve().parents[1] / 'prebuilt'
PARTS = {'bootloader.bin': 0x0, 'partition-table.bin': 0x8000, 'askflash.bin': 0x10000}
AGAIN = ('Try again. If that does not help: hold BOOT on the board, press and let go of RST, let go of BOOT, then try once more. '
         'Also try another USB-C cable, because many only charge.')


def complete():
    """The files must be exactly the ones that were built."""
    for line in (files / 'SHA256SUMS').read_text().splitlines():
        want, name = line.split()
        if hashlib.sha256((files / name).read_bytes()).hexdigest() != want: sys.exit(f'{name} is damaged. Download Askflash again.')
    print('Firmware files: complete')


def esptool(port, *args, quiet=False):
    command = [sys.executable, '-m', 'esptool', '--chip', 'esp32s3', '-p', port, '-b', '460800', '--before', 'default_reset', '--after', 'hard_reset', *map(str, args)]
    done = subprocess.run(command, capture_output=quiet, text=True)
    if done.returncode: sys.exit(f"{done.stdout[-400:] if quiet else ''}\nThe board did not answer. {AGAIN}")
    return done.stdout


def right(port):
    """The Askflash board has an ESP32-S3 and 16 MB. Anything else stays untouched."""
    said = esptool(port, 'flash_id', quiet=True)
    size = re.search(r'Detected flash size: (\S+)', said)
    if not size or size[1] != '16MB': sys.exit(f"This is not the Askflash board: it has {size[1] if size else 'unknown'} memory instead of 16MB. Nothing was changed.")
    print('Board: ESP32-S3 with 16 MB, found at', port)


def ours(port):
    """Does the board already have the Askflash layout?"""
    with tempfile.TemporaryDirectory() as t:
        size = (files / 'partition-table.bin').stat().st_size
        esptool(port, 'read_flash', 0x8000, size, f'{t}/table', quiet=True)
        return Path(t, 'table').read_bytes() == (files / 'partition-table.bin').read_bytes()


def main():
    a = argparse.ArgumentParser(prog='flash.sh')
    a.add_argument('action', choices=['check', 'install', 'update'])
    a.add_argument('--erase', action='store_true', help='yes, remove everything that is on the board')
    a.add_argument('--port')
    args = a.parse_args()
    complete()
    port = args.port or find()
    if args.action == 'install' and not args.erase:
        sys.exit('This removes everything that is on the board. Ask its owner first, then run: flash.sh install --erase')
    right(port)
    if args.action == 'check': return
    options = ['--flash_mode', 'dio', '--flash_freq', '80m', '--flash_size', '16MB']
    if args.action == 'update':
        if not ours(port): sys.exit('Askflash is not on this board yet. Use install. Nothing was changed.')
        esptool(port, 'write_flash', *options, PARTS['askflash.bin'], files / 'askflash.bin')
    else:
        esptool(port, 'write_flash', '--erase-all', *options, *[x for name, at in PARTS.items() for x in (at, files / name)])
    print('Written. Waiting for the board to start.')
    end = time.monotonic() + 25
    while time.monotonic() < end:
        time.sleep(1)
        with contextlib.suppress(OSError, SystemExit):
            if live(args.port or find(), 4): return print('Askflash is running on the board.')
    sys.exit('The firmware is on the board, but it did not say hello. Unplug it, plug it in again and look at the screen.')


if __name__ == '__main__': main()
