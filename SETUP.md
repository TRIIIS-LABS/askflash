# Setting up Askflash

This guide is for you, the AI. A person has asked you to set up Askflash on their Mac. You do the work. They only do what needs their hands, their eyes or their passwords. It makes no difference which AI you are.

**Can you run commands on this person's Mac?** If not, for example in a web chat or a phone app, say so now and stop. Tell them to paste the same text into an AI app that works on their Mac and may run commands there, such as Claude Code or Codex.

What it becomes: an iPhone app, a small helper on this Mac, and, if they have the parts, a round touchscreen for the back of a phone. They say what the screen should be, and the `claude` or `codex` command on this Mac builds it, on their own plan.

## Rules

**Secrets stay with the person.**

- Never ask for a Wi-Fi password, an API key, a login, a code or a PIN in the chat. If they start to tell you one, stop them.
- Where a secret is needed, give them the exact line to run in **a new Terminal window** and wait until they say it worked. You may be running in a Terminal window yourself. What they type in yours, you can read, so say clearly: "Click on Terminal, press Command and N, and paste it into the new window, not here." If they talk to you in an app instead: Command and Space, type Terminal, Return.
- Never open, print, copy or search the files in `~/Library/Application Support/Askflash`. The files ending in `.log` are the only exception. The scripts here use the others without showing them.
- `app/iphone/Local.xcconfig` holds their Apple team ID. Don't show it.

**Ask first, every time, before you**

- erase a board
- install software or download something large (say what and how big)
- build a device, because that uses their Claude or Codex plan

**Never** turn off a sandbox, Gatekeeper, the firewall or another security setting for good, remove quarantine marks, or run anything with `sudo`. If your own sandbox blocks one of these commands, ask the person to allow that one command.

**Talk to them** in short, plain sentences. One request at a time. Say what they will see. No file names unless they need one. If they don't speak English, use their language.

**Check instead of assuming.** After every step run the check. If something fails twice, look at "If it fails" for that step, then at the matching README (`app/README.md`, `firmware/README.md`, `3d-files/README.md`), then tell the person honestly what is wrong. Don't go on as if it worked.

**You can stop at any time.** All commands here are safe to run again, except erasing a board. To continue later, they start you the same way as today. Run the status command from step 1 and go on at the first step that isn't done.

Commands below run from the folder with SETUP.md, from step 2 on normally `~/Applications/askflash`. If each of your commands starts somewhere else, put `cd ~/Applications/askflash && ` in front. Start scripts with `zsh` or `python3` as written, because a zip can lose the marks that let them start by themselves.

## 1. Look around

You were probably started somewhere else, such as the home folder, and this guide lies in Downloads. That is fine for now. If macOS asks whether Terminal or your app may open Downloads, they allow it.

**Is this the fresh download?** If Downloads already had an `askflash` folder or an older zip before, old and new files may be mixed now. Then unpack the newest zip once more into an empty folder and use that one. After downloading twice, its name may have a number in it. Leave the old things alone, because the person may still want them.

```sh
new=$(mktemp -d ~/Downloads/askflash-new.XXXX) && ditto -x -k ~/Downloads/askflash.zip "$new" && echo "$new/askflash"
```

Now look, from the folder with this guide:

```sh
zsh scripts/status.sh
```

It changes nothing, shows no secrets and prints one line for each step. `ok` is done, `todo` is open, `-` is optional.

**If "Folder" says todo:** macOS guards Downloads, Desktop, Documents and iCloud Drive, and the helper has to stay in one place. Copy this folder once:

```sh
mkdir -p ~/Applications
[ -e ~/Applications/askflash ] || cp -R "FOLDER WITH SETUP.md" ~/Applications/askflash
```

Don't put it in `~/askflash`: macOS treats that as the same name as `~/Askflash`, where the devices they build are kept.

**If `~/Applications/askflash` was already there,** they started earlier. Don't copy over it. Run the status command there too and compare the first lines. If the download has a newer date, tell the person and, after a yes, do "A newer version" at the end of this guide. Otherwise continue in the folder that was there.

**Check:** `cd ~/Applications/askflash` and run the status command again. "Folder" says ok. From now on work only there.

## 2. Ask

Ask these in one short message, and only what the status doesn't already tell you:

1. Do you have the round screen, the Waveshare ESP32-S3-Touch-AMOLED-1.43? The app also works without it: you build things and play with them on the iPhone.
2. Do you want the 3D-printed case, now or later?
3. Only if the status shows both Claude and Codex signed in, or neither: which of the two should build your devices? Claude Code needs a paid Claude plan. Codex needs a ChatGPT plan that includes it.

Also tell them what they need: an iPhone with iOS 26 or newer, its cable, and an Apple account. With a free Apple account the app stops after 7 days and has to be installed again.

Then do the steps in this order. Without the round screen, skip step 6. Without the case, skip step 10.

## 3. Xcode

Apple's free program for making iPhone apps. It also brings the Python and the compiler that the rest needs.

**The person does this.** It is several gigabytes and can take an hour, so ask first and check the free space in the status. Below 40 GB free, tell them it may not fit.

1. Open the App Store and get Xcode: `open "macappstore://apps.apple.com/app/xcode/id497799835"`
2. Open Xcode once. Agree to the terms. When it asks what to install, choose iOS.
3. In Xcode: Settings, Accounts, add their Apple account. They sign in there, not with you.

**Check:** the status says ok for Xcode.

**If it fails**

- "has to be opened once": they open Xcode and wait until it has finished installing.
- The App Store says their macOS is too old: they update macOS first.
- Later, "iOS … is not installed" in a build: ask first, then `xcodebuild -downloadPlatform iOS`. It is several gigabytes.

## 4. The builder: Claude or Codex

Later the helper builds the devices, not you. For that it starts the `claude` or the `codex` command by itself, so at least one of them must be installed and signed in on this Mac, whichever AI you are. A desktop app alone is not enough.

If the status says ok for one of them, go on. Otherwise ask, then:

- **Claude:** `curl -fsSL https://claude.ai/install.sh | bash`, from [Anthropic's page](https://code.claude.com/docs/en/setup).
- **Codex:** as on [OpenAI's page](https://developers.openai.com/codex/cli).

**The person signs in.** They open a new Terminal window, type `claude` or `codex`, press Return and follow the screen. If it says "command not found" right after installing Claude, they type `~/.local/bin/claude`. The helper finds it there too.

**Check:** the status says "signed in".

**If it fails:** an API key set in the terminal doesn't count, because the helper ignores those. They sign in with the program itself.

## 5. The helper on the Mac

```sh
zsh app/mac/setup.sh
open app/mac/Askflash.app
```

The first line gets two Python packages into this folder and builds the rest. Say before the second line: "macOS may ask whether Askflash or Python may accept connections or find devices on your network. Please allow it. That is how your iPhone reaches this Mac." It shows up in the Dock with the Askflash star and has no window. It must be open whenever they use the app.

**Check:** wait 10 seconds. The status says "running" for the Mac helper.

**If it fails**

- Read `~/Library/Application Support/Askflash/studio.log`.
- "Address already in use": something else uses its port, perhaps another copy of Askflash. Ask the person. To give this one another port, have them quit it, run `plutil -replace port -integer 19580 ~/Library/Application\ Support/Askflash/studio.json`, which changes one number without showing the file, and open it again.
- macOS says it can't check the app: the app was made on this Mac, so this should not happen. Run `setup.sh` again in this folder. Never tell them to switch Gatekeeper off.
- It uses `claude-opus-5-6` unless told otherwise. If a build later says the model isn't available, see Settings in `app/README.md`.

## 6. The round screen

Only if they have the board. Do this before the board goes into a case, because its buttons are out of reach afterwards.

**Say this first:** "Please don't connect a battery. Never have a battery and USB-C connected at the same time. This board may charge far too strongly for a small battery."

### Get the tools

```sh
zsh firmware/setup.sh
```

It gets Espressif's flashing tool into this folder, nothing else.

### Look at the board

They unplug other electronics boards and connect this one by USB-C, straight to the Mac.

```sh
zsh firmware/flash.sh check
```

**Check:** it says "ESP32-S3 with 16 MB".

**If it fails**

- "No board found": another cable, because many only charge. Then another USB port.
- Still nothing: on the board, hold BOOT, press and let go of RST, let go of BOOT, and check again.
- "This is not the Askflash board": stop. Don't write to it.

### Put Askflash on it

**Ask:** "This removes everything that is on the board now and puts Askflash on it. OK?" Wait for a clear yes. If Askflash is on it already and it only needs newer firmware, use `zsh firmware/flash.sh update` instead. That keeps their Wi-Fi and device.

```sh
zsh firmware/flash.sh install --erase
```

It takes about a minute. Don't unplug it.

**Check:** it ends with "Askflash is running on the board", and the person sees a yellow star and "Set up via USB".

**If it fails:** run it again. A board that was interrupted can always be written again. Use BOOT and RST as above if it isn't found.

### Give it their Wi-Fi

**The person does this, in a new Terminal window, never in yours.** You must not see the password. Give them this line with the real path of this folder:

```sh
zsh "/REAL/PATH/TO/askflash/firmware/wifi.sh"
```

Tell them: "Click on Terminal and press Command and N for a new window. Paste this line there, not here, and press Return. It asks for the name and password of your Wi-Fi. The password stays invisible while you type. Tell me when it says Done." The Wi-Fi must be 2.4 GHz with a password, not a guest network with a login page.

**Check**

```sh
firmware/.venv/bin/python3 firmware/tools/board.py send firmware/examples/hello.lua hello
```

It says "installed", and a star that counts taps appears on the screen.

**If it fails**

- "not on your Wi-Fi": usually a typing mistake or a 5 GHz network. They run the same line again.
- It is on Wi-Fi but doesn't answer: this Mac must be on the same Wi-Fi, without a VPN. If macOS asks whether Terminal or you may find devices on the local network, they allow it. Then `firmware/.venv/bin/python3 firmware/tools/pair.py refresh`.
- They set the Wi-Fi again after step 8: do step 8 again too, because the board has a new key.

They can unplug it from the Mac now, but without a battery it needs USB-C power from somewhere.

## 7. The app on the iPhone

**The person first:** connect the iPhone by cable, unlock it, tap Trust.

```sh
zsh app/iphone/sign.sh
zsh app/iphone/install.sh
```

`sign.sh` finds their team in Xcode and gives the app its own name. If it lists several teams, read out the names and let them choose, then run it again with that ID. `install.sh` builds the app and puts it on the iPhone, which takes a few minutes the first time.

Say before: "Your Mac may ask for its password to use the signing key. Type it in that window, not here, and choose Always Allow."

**Check:** it says "Askflash is on the iPhone", and the person sees the app.

**If it fails**

- "No Apple account in Xcode yet": Xcode, Settings, Accounts. After adding it, they click the account once and wait until a team shows up.
- "Developer Mode": on the iPhone under Settings, Privacy & Security, Developer Mode at the bottom. It only shows up after the iPhone was connected to a Mac with Xcode. The iPhone restarts and asks once more.
- The iPhone says "Untrusted Developer" when they open the app: Settings, General, VPN & Device Management, tap their Apple account, Trust.
- "Failed Registering Bundle Identifier" or "No profiles": check that their account in Xcode has no message waiting, then run it again.
- Anything else: do it in Xcode, which explains problems better. `open app/iphone/Askflash.xcodeproj`, choose the iPhone at the top, press the play button.

## 8. Connect the iPhone to this Mac

Both on the same Wi-Fi. The helper from step 5 must be running.

```sh
open "app/mac/Connect iPhone.app"
```

A code opens in the browser. **The person** scans it with the iPhone's camera, opens it in Askflash and allows the local network. Don't look at the code, screenshot it or open its page yourself. It works once, for ten minutes.

**Check:** the browser says "Connected" and the status says ok for "iPhone connected". If they have the round screen, the app now knows it too.

**If it fails:** open Connect iPhone again for a new code. On the iPhone, Settings, Privacy & Security, Local Network must be on for Askflash. No VPN, no guest Wi-Fi.

**Try it together.** Ask first, because it uses their plan. They type a small idea in the app, such as "a blinking eye that follows my finger". It takes a few minutes. With the round screen, they tap "Send to device" when it is ready. If a build fails, look at `build.log` in the newest folder in `~/Askflash`.

## 9. Speech, optional

Typing always works, and so does the microphone on the iPhone's keyboard. For the app's own "hold to talk" button there are two ways. Both understand English only. Ask which one they want, or skip it.

**On this Mac, free, about 490 MB.** What they say stays at home. It needs [Homebrew](https://brew.sh). If the status says Homebrew no, the person installs it in a new Terminal window, because it asks for the Mac password. Then, after a yes:

```sh
brew install whisper.cpp
mkdir -p ~/.cache/whisper-cpp
curl -L -o ~/.cache/whisper-cpp/ggml-small.en.bin https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.en.bin
curl -L -o ~/.cache/whisper-cpp/ggml-silero-v5.1.2.bin https://huggingface.co/ggml-org/whisper-vad/resolve/main/ggml-silero-v5.1.2.bin
```

**With ElevenLabs.** Recordings go to that company and cost money. **The person** makes a key at [elevenlabs.io](https://elevenlabs.io/app/settings/api-keys) that may only use Speech to Text, copies it, and runs this in a new Terminal window. It takes the key from the clipboard. They must not paste it here.

```sh
(umask 077; pbpaste > ~/Library/Application\ Support/Askflash/elevenlabs.key)
```

**Check:** the status says ok for Speech.

## 10. The case, optional

You can't do this for them, but you can guide them. Read [3d-files/ASSEMBLY.md](3d-files/ASSEMBLY.md) and [3d-files/README.md](3d-files/README.md) yourself first and take them through it one step at a time. The board must work (step 6) before it goes in.

**Recommend the deep back:** `3d-files/print/askflash-case-deep.3mf`, with M2 x 6 screws everywhere. The standard back only fits after two sockets are pulled off the board, and that can ruin it. Be honest about the other side: the deep back fits in the 3D model, but nobody has built it yet. They print it and try the board in it without force before they buy or glue anything else.

With the standard back the two board screws must be M2 x 4. Longer ones damage the board.

**Before they touch a battery, say all of this:**

- Never connect the battery and USB-C at the same time. The board seems to charge at about 2 A, far too much for a small battery. It could catch fire.
- Charge the battery outside the case, with a charger made for it.
- Check plus and minus on the board and on the plug before you connect it. The wrong way round can destroy the board.
- Never bend, press or pierce it. Stop using one that is swollen, hot or damaged.
- You can leave the battery out. Then it runs from USB-C.

No printer? A printing service or a library can print the same file.

## 11. Finish

Run the status once more. Then tell them, in a few sentences:

- what works now, and what is still open
- that Askflash must be open on the Mac, and the Mac awake, when they build something. It is in the folder `Applications` in their home folder, under `askflash/app/mac`. Offer to open that folder so they can drag Askflash to the Dock
- that everything they build is kept in `~/Askflash`
- that they can delete what is left in Downloads: the zip and the `askflash` folder
- that they can start you the same way again, for changes, a newer version or when something is wrong
- with a free Apple account: after 7 days, connect the iPhone and ask you to put the app on again

## Later

| They want | Do |
| --- | --- |
| A newer version | Download the new zip and unpack it into an empty folder, as in step 1. Ask them to quit Askflash. Copy it over the old one with `ditto NEW-FOLDER ~/Applications/askflash`, which keeps their settings. Then steps 5 and 7, and `zsh firmware/flash.sh update` for the board |
| The app again after 7 days | `zsh app/iphone/install.sh` |
| Another Wi-Fi | "Give it their Wi-Fi" in step 6, then step 8 |
| To stop phones reaching the Mac | `app/mac/.venv/bin/python3 app/mac/phone.py off` |
| To give the board away | Ask first, then `zsh firmware/flash.sh install --erase`. It removes their Wi-Fi password and key |
| To remove everything | Quit Askflash. **They** decide about each: `~/Applications/askflash`, the devices in `~/Askflash`, and the keys in `~/Library/Application Support/Askflash`. Delete the app on the iPhone |
