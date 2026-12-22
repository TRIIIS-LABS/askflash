# Askflash runtime

The small engine that runs an Askflash program: a Lua 5.4 interpreter, the drawing code and the built-in font. The same code runs on the round screen, in the iPhone preview and in the helper on the Mac, so a program looks the same in all three.

| File | What it is |
| --- | --- |
| `runtime.h`, `runtime.cpp` | Opens a program, calls it, and limits its memory, time and shapes |
| `draw.h` | Drawing on a 466 x 466 picture |
| `font.inc` | Inter Bold as pixels, made by `firmware/tools/font.py` |
| `lua/` | Lua 5.4.8 with the changes listed below |
| `PROTOCOL.md` | How the app, the Mac and the board talk to each other |

## Changes to Lua

Only four files differ from the official 5.4.8 release:

- `luaconf.h` uses 32-bit numbers (`LUA_32BITS 1`).
- `llimits.h` lowers `LUAI_MAXCCALLS` from 200 to 48, for the board's small stack.
- `lstate.c` and `lmathlib.c` take their random seed from the chip's random generator on the board.

Files that are not needed (`lua.c`, `luac.c`, and the io, os, package, coroutine, utf8 and debug libraries) are left out.

## Licences

Lua is MIT licensed, see [LUA-LICENSE.txt](LUA-LICENSE.txt). `font.inc` is made from Inter and stays under the SIL Open Font License, see [Inter-OFL.txt](Inter-OFL.txt). The rest is under [Apache 2.0](../LICENSE), except the Askflash star in `draw.h`, which has [its own terms](../LICENSE).
