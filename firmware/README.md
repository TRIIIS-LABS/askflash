# The round screen's software

This is the way to do it by hand. Most people let their AI do it, as in the [main README](../README.md).

You can use this part alone, without the iPhone app. Then you write the programs yourself and send them from your computer. [How the parts talk to each other](../runtime/PROTOCOL.md) tells you how.

## What you need

- A [Waveshare ESP32-S3-Touch-AMOLED-1.43](https://www.waveshare.com/esp32-s3-touch-amoled-1.43.htm?&aff_id=134369), the bare board (our referral link, we may earn a little if you buy). [Technical page](https://docs.waveshare.com/ESP32-S3-Touch-AMOLED-1.43)
- A USB-C cable that carries data
- A Mac with Xcode, or with Apple's command line tools: `xcode-select --install`
- A 2.4 GHz Wi-Fi network with WPA2 or newer and a password

> **Don't connect a battery and USB-C at the same time.** The charging current of this board may be far too high for a small battery. Also check plus and minus first. [More about the battery](../3d-files/ASSEMBLY.md#battery)

## Put it on the board

Do this before you close the case. Run the commands from the main folder of Askflash.

1. Connect the board by USB-C, without a battery, and see if it is the right one. The first time, this gets a few Python packages into `firmware/.venv`.

   ```sh
   zsh firmware/flash.sh check
   ```

2. Put the ready-made firmware on it. **This removes everything that was on the board.**

   ```sh
   zsh firmware/flash.sh install --erase
   ```

   The screen shows a yellow star and "Set up via USB".

3. Give it your Wi-Fi. The password goes to the board only.

   ```sh
   zsh firmware/wifi.sh
   ```

4. Send it a first program and tap the star.

   ```sh
   firmware/.venv/bin/python3 firmware/tools/board.py send firmware/examples/hello.lua hello
   ```

Now set up [the app](../app/README.md). It finds the board by itself on the same Mac.

## Everyday use

| | |
| --- | --- |
| See its address | Hold a finger still on the screen for 4 seconds |
| Restart it | Keep holding, 7 seconds in all |
| Send your own program | `firmware/.venv/bin/python3 firmware/tools/board.py send FILE.lua NAME` |
| Newer firmware | `zsh firmware/flash.sh update`. Wi-Fi and program stay |
| Its address changed | `firmware/.venv/bin/python3 firmware/tools/pair.py refresh`, with the board on USB |
| Save a picture of the screen | `firmware/.venv/bin/python3 -m pip install Pillow`, then `firmware/.venv/bin/python3 firmware/tools/frame.py picture.png` |
| Wipe it before you give it away | `zsh firmware/flash.sh install --erase` |

What a program can do is described in [guide.md](../app/mac/guide.md).

## Build it yourself

You only need this to change the firmware, or to check that the ready-made files really come from this source.

1. Install [ESP-IDF 5.4.2](https://docs.espressif.com/projects/esp-idf/en/v5.4.2/esp32s3/get-started/linux-macos-setup.html), the free tools for this chip. Allow about 6 GB. You need [Homebrew](https://brew.sh).

   ```sh
   brew install cmake ninja dfu-util
   mkdir -p ~/esp && cd ~/esp
   git clone -b v5.4.2 --recursive https://github.com/espressif/esp-idf.git
   cd esp-idf && ./install.sh esp32s3
   ```

2. Turn it on, in every new Terminal window.

   ```sh
   source ~/esp/esp-idf/export.sh
   ```

3. Build and put it on the board. The folder path must not contain spaces.

   ```sh
   cd ~/Applications/askflash/firmware
   idf.py set-target esp32s3
   idf.py build
   idf.py erase-flash flash
   ```

   If Askflash is already on the board, `idf.py app-flash` keeps the Wi-Fi and program.

**The ready-made files** are in [`prebuilt/`](prebuilt/BUILD.txt) with their [SHA-256](prebuilt/SHA256SUMS). The build leaves out dates and folder names, so the same source and ESP-IDF version give the same files on another computer. `zsh firmware/prebuilt/make.sh` builds them again.

## If something goes wrong

**"No board found".** Try another cable, because many only charge. If it still isn't there, hold BOOT, press and let go of RST, let go of BOOT, and try again.

**"The board does not answer".** Close other programs that use the board, such as `idf.py monitor`. Unplug it and plug it in again.

**"More than one board is plugged in".** Leave only this one, or add `--port` and its name.

**"The board is not on your Wi-Fi".** Check that the network is 2.4 GHz and the password is right, and run `wifi.sh` again. Networks with a login page don't work.

**It worked yesterday and now nothing reaches it.** The router gave it a new address. Hold the screen for 4 seconds to see it, or run `pair.py refresh` over USB. Then type it in the app under Connections. Giving the board a fixed address in your router stops this.

**"This one stopped".** The program had a mistake. Send another one.

**`idf.py` isn't found.** Run `source ~/esp/esp-idf/export.sh` again.

## Security, and where it ends

- The board only takes programs that are encrypted with its key. The key is made by `wifi.sh` and kept on the board, on your Mac and on the phone you connect.
- It works on your own network. Don't open its port to the internet.
- Programs run in a closed box. They have no files, no network and no access to your Wi-Fi password, and are stopped when they use too much time or memory. A new program is tried first and only then replaces the old one.
- **Somebody holding the board can read your Wi-Fi password and key from it.** They are stored without encryption. Wipe the board before you give it away.
- **Anyone on the same Wi-Fi can make it show "Receiving" for a moment** or keep it busy. They can't install anything without the key.
- The board asks `pool.ntp.org` for the time. It contacts nothing else on the internet.
- There are no automatic updates.

Nobody outside this project has checked the security.

## What is in here

| | |
| --- | --- |
| `prebuilt/` | The ready-made firmware |
| `main/` | Its source |
| [`../runtime/`](../runtime/README.md) | Runs the programs, here, on the iPhone and on the Mac |
| `components/` | Waveshare's code that finds out which screen is fitted |
| `tools/` | Flashing, Wi-Fi, sending programs, screen pictures, making the font |
| `examples/` | A first program |

## Licence

[Apache 2.0](../LICENSE), also for your own products. The name Askflash, the star and the icon have [their own terms](../LICENSE): use them as they are, but give a product of your own its own. Parts made by others keep their own licences, listed in [THIRD_PARTY.md](../THIRD_PARTY.md) and, for the ready-made files, in [NOTICES.txt](prebuilt/NOTICES.txt).
