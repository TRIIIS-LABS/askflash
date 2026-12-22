# How the parts talk to each other

Read this if you want to write your own app for the board, or run the app with your own hardware.

There are four connections:

| From | To | How |
| --- | --- | --- |
| Your computer | Board | USB cable, once, for pairing |
| iPhone | Board | HTTP on port 8080 over your Wi-Fi, every message encrypted |
| iPhone | Mac helper | HTTPS on port 19481 over your Wi-Fi |
| This Mac | Mac helper | HTTP on port 19480, this Mac only |

## Pairing over USB

The board shows up as a USB serial port (115200 baud, USB ID 303A:1001). Commands are lines of text.

| Command | What it does |
| --- | --- |
| `AF setup SSID PASSWORD KEY` | Saves the Wi-Fi network and the key, then restarts. The board answers `AF paired` |
| `AF status` | Prints a few lines. The last one is `AF live ip=ADDRESS` |
| `AF touch X Y MS` | A pretend touch |
| `AF shake` | A pretend shake |
| `AF frame` | Sends a small picture of the screen |

`SSID`, `PASSWORD` and `KEY` are lowercase hexadecimal. The network name is 1 to 32 bytes, the password 8 to 63 bytes, and the key exactly 32 random bytes. The network must be 2.4 GHz and use WPA2 or newer.

`firmware/wifi.sh` does this for you and writes this file for the Mac helper:

```
~/Library/Application Support/Askflash/pair.json
{"host": "192.168.1.50", "key": "64 hexadecimal characters"}
```

That file is all the app needs to know about the board. The Mac helper passes it to the iPhone when you connect the phone.

## Sending something to the board

1. `GET /challenge` returns 16 random bytes. The board remembers only the last one and accepts it once.
2. `POST /app` or `POST /install` with this body:

```
12 bytes   nonce, new for every message
n bytes    the message, encrypted with AES-256-GCM
16 bytes   GCM tag
```

The key is the pairing key. The additional authenticated data is the 16-byte challenge.

3. A good message gets status 200. The reply has the same layout. Its additional authenticated data is the challenge followed by one byte `01`.

Status 400 with `Request a challenge` means the challenge was missing or used, or the size is wrong. Status 403 with `Pair again` means the key is wrong or the message was changed.

Send one request at a time, because a second challenge replaces the first.

### Short messages: `/app`

Plain text, 1 to 100 bytes.

| Message | Reply | What it does |
| --- | --- | --- |
| `time EPOCH OFFSET` | `ok` | Sets the clock. `EPOCH` is seconds since 1970, `OFFSET` the time zone in seconds, at most 54000 either way |
| `info` | the ID of the installed program, or nothing | |
| `listen` | `ok` | Shows Listening |
| `work TEXT` | `ok` | Shows the working screen with a label of up to 39 plain ASCII characters |
| `idle` | `ok` | Back to the program |

Anything else gets `unknown`. Listening and working end after 30 seconds unless you send them again.

### A new program: `/install`

A 32-byte header followed by the program file. Numbers are little-endian.

```
24 bytes   ID, at most 23 characters, filled up with zeros
 4 bytes   time zone offset in seconds, signed
 4 bytes   current time, seconds since 1970, unsigned
```

The program file is 48 bytes to 3 MiB. The board writes it to a spare slot, checks the tag and runs it once as a test. Only then does it replace the current program. The reply is `installed`, or the reason it was refused.

The board does not compare the program with the one it already has. Sending the same one again installs and restarts it.

## The program file

`app/studio/bundle.py` writes it and `runtime.cpp` reads it.

```
4 bytes        "AFB1"
4 bytes        number of entries, 1 to 65
40 bytes each  24 bytes  name, at most 23 characters, filled up with zeros
                4 bytes  kind: 0 Lua source, 1 image with transparency, 2 solid image
                4 bytes  offset from the start of the file, a multiple of 4
                4 bytes  size in bytes
                2 bytes  width in pixels, 0 for source
                2 bytes  height in pixels, 0 for source
then           the data, each entry filled up to a multiple of 4 bytes
```

The first entry is `main.lua`, at most 64 KB. A solid image is RGB565, little-endian, row by row. An image with transparency is the same followed by one byte per pixel, 0 clear to 255 solid. Images are at most 2048 pixels on a side.

What a program can call is described in [app/studio/guide.md](../app/studio/guide.md).

### Limits while it runs

| | |
| --- | --- |
| Memory | 1 MiB |
| Starting up | 1,000,000 steps |
| Each call, such as `draw` or `tap` | 150,000 steps |
| Shapes in one frame | 2,500 |
| Saved values | 32 values, 2048 bytes together |

A program has no access to files, the network, the Wi-Fi password or the key.

## iPhone and Mac helper

The helper in `app/studio` listens in two places:

- `127.0.0.1:19480`, for programs on the same Mac. The token is in `~/Library/Application Support/Askflash/studio.json`.
- Port 19481 on your network, for one iPhone. It opens when you run Connect iPhone and only takes connections from private addresses.

The code that Connect iPhone shows is a link:

```
askflash://connect?h=NAME.local&p=19481&f=SEAL&c=CODE
```

`f` is the SHA-256 of the helper's certificate in base64url without padding. The phone refuses any other certificate. `c` works once, for ten minutes and at most five tries. The phone sends it as `POST /connect` with `{"code": "..."}` and gets back its own token and the contents of `pair.json`. Connecting a new phone disconnects the old one.

Every other request needs `Authorization: Bearer TOKEN`. A wrong token gets status 401.

| Request | What it does |
| --- | --- |
| `GET /status` | Which of Claude and Codex are installed, and what is being built |
| `GET /projects` | All your devices |
| `POST /projects` `{"idea", "engine", "spoken"}` | Build a new one |
| `GET /projects/ID` | One device with its steps and versions |
| `POST /projects/ID/change` `{"idea", "engine", "base", "spoken"}` | Change it, starting from version `base` |
| `POST /projects/ID/stop` | Stop building |
| `GET /projects/ID/N` | The program file of version N |
| `GET /projects/ID/N/source`, `/icon` | Its Lua source, its picture |
| `POST /listen`, `/projects/ID/listen` | Turns a recording into `{"text"}` |

`engine` is `claude` or `codex`. An idea is up to 2,000 characters. A recording is a WAV file, 16 kHz, mono, 16-bit, up to 30 seconds. One device is built at a time, for at most 30 minutes.
