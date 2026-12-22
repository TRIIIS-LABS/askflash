# The app and the Mac helper

This is the way to set it up by hand. Most people let their AI do it, as in the [main README](../README.md).

Hold a button in the app and say what it should be, such as "a goldfish that follows my finger". Your own Claude or Codex writes the program. You try it on the phone first, then send it to the screen.

![How the parts work together](../docs/how-it-works.svg)

You can use the app without the device. You build things and play with them on the phone, but can't send them anywhere.

## What you need

- A Mac. Xcode brings the Python it needs
- An iPhone with iOS 26 or newer
- Xcode 26 or newer, from the App Store, opened once so it can finish installing. We used Xcode 27.2
- An Apple account to put the app on your iPhone. With a free account the app stops after 7 days and you install it again
- At least one of these, installed and signed in on your Mac with your own account:
  - [Claude Code](https://code.claude.com/docs/en/setup)
  - [Codex](https://developers.openai.com/codex/cli). It is also what paints pictures. Without it, Claude draws everything with shapes
- The Mac and iPhone on the same Wi-Fi

Building devices counts toward the limits or costs of your Claude or Codex plan.

## Set it up

If you have the device, [set up its board](../firmware/README.md#put-it-on-the-board) first, on the same Mac.

1. Check that Claude or Codex works. Run `claude` or `codex` in a terminal, sign in and ask it something. Then close it.

2. Get Askflash and prepare the Mac helper. Don't put it in Downloads, Desktop or Documents, because macOS guards those, and don't call it `~/askflash`, because the devices you build go into `~/Askflash`.

   ```sh
   mkdir -p ~/Applications && cd ~/Applications
   git clone https://github.com/TRIIIS-LABS/askflash.git
   cd askflash
   zsh app/mac/setup.sh
   ```

3. Start the helper. It must stay open while you use the app.

   ```sh
   open app/mac/Askflash.app
   ```

   If macOS asks whether Python may accept connections, allow it. That is how the iPhone reaches the helper.

4. Tell Xcode who you are. Open Xcode, then Settings, Accounts, and add your Apple account. Then:

   ```sh
   zsh app/iphone/sign.sh
   ```

   It finds your team and gives the app a name of its own, both in `app/iphone/Local.xcconfig`. To choose them yourself, copy `Local.xcconfig.example` to that name and edit it.

5. Put the app on your iPhone. Connect it by cable, unlock it and tap Trust.

   ```sh
   zsh app/iphone/install.sh
   ```

   Or open `app/iphone/Askflash.xcodeproj`, choose your iPhone at the top and press Run. The first time, the iPhone asks for two things in Settings: Developer Mode under Privacy & Security, and with a free account also to trust you under General, VPN & Device Management.

6. Connect the phone to your Mac.

   ```sh
   open "app/mac/Connect iPhone.app"
   ```

   A code opens in your browser. Scan it with the iPhone's camera and open the link in Askflash. This also gives the phone the key to your device.

7. Hold the button and say what you want. A build takes a few minutes.

## Speech

You can always type instead. To talk, choose one of these. **Both understand English only.**

**On your Mac, free.** Nothing you say leaves your Mac and phone. The download is about 490 MB and needs [Homebrew](https://brew.sh).

```sh
brew install whisper.cpp
mkdir -p ~/.cache/whisper-cpp && cd ~/.cache/whisper-cpp
curl -LO https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.en.bin
curl -LO https://huggingface.co/ggml-org/whisper-vad/resolve/main/ggml-silero-v5.1.2.bin
```

For better results also get [ggml-large-v3-turbo-q5_0.bin](https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo-q5_0.bin) (570 MB) into the same folder. It is used when it is there.

**With ElevenLabs.** Your recordings go to ElevenLabs, and [they charge for it](https://elevenlabs.io/pricing/api). Make a [key](https://elevenlabs.io/app/settings/api-keys) that may only use Speech to Text, copy it, and run:

```sh
(umask 077; pbpaste > ~/Library/Application\ Support/Askflash/elevenlabs.key)
```

If ElevenLabs doesn't answer, your Mac takes over when Whisper is installed. Delete the file to stop using ElevenLabs.

## Settings

The helper keeps its settings in `~/Library/Application Support/Askflash/studio.json`. You can add these. Quit and open Askflash on your Mac afterwards.

| Setting | What it does |
| --- | --- |
| `"claude_model": "sonnet"` | Another Claude model. Without it, `claude-opus-5-6` is used. Change this if your plan doesn't include that one |
| `"claude_profile": "~/.claude-work"` | Another Claude Code settings folder, if you have several logins |
| `"port": 19480` | Another port. The phone uses the next one up. Connect the phone again after changing it |

Don't share this file. It also holds the helper's key.

If you have both Claude and Codex, you choose in the app. Everything you build is in `~/Askflash`.

## If something goes wrong

The helper writes to `studio.log` in `~/Library/Application Support/Askflash`. Every device has a `build.log` in its folder in `~/Askflash`.

**The helper finds no builder.** Look for "Builders" in `studio.log`. Run `claude` or `codex` in a new terminal window. If that works there, quit Askflash on your Mac and open it again. The helper ignores API keys set in your terminal, so sign in with the program itself.

**The phone can't reach the Mac.** Both must be on the same Wi-Fi, not a guest network. Askflash must be open on the Mac and the Mac awake. On the iPhone look in Settings, Privacy & Security, Local Network. Then open Connect iPhone again.

**"That code has expired".** A code works once and for ten minutes. Open Connect iPhone again.

**The app can't find the device.** Hold a finger on its screen for 4 seconds. If the address is different from the one under Connections in the app, type the new one in.

**You paired the board after connecting the phone.** Open Connect iPhone again.

**"Keep holding while you talk" or "I couldn't hear anything".** Hold the button until you have finished, and check that the app may use the microphone.

**"Speech recognition is not available right now".** Whisper or its model is missing. See [Speech](#speech), or type.

**Xcode says "Signing for Askflash requires a development team".** Run `zsh app/iphone/sign.sh`, or choose a team under Signing & Capabilities.

**The app stopped opening after a week.** That is the limit of free Apple accounts. Run `install.sh` again.

## Security, and where it ends

**An AI works on your Mac.** The helper starts Claude or Codex, which writes files and runs commands by itself. Both run in their own sandbox. They can only change things inside the folder of that device. Know the limits:

- They can still **read** other files your account can read. For Claude we block the folders for SSH, AWS, GnuPG, Codex and Askflash keys. For Codex we rely on its own sandbox.
- They can search and open web pages. A page could try to trick them.
- A sandbox can have mistakes. If your Mac holds things that must never get out, use another Mac or user account.

**What is sent where.** There is no Askflash server, account or tracking.

| What | Goes to |
| --- | --- |
| Your recording | Your Mac. ElevenLabs only if you added a key |
| Your idea as text, and the files of that device | Anthropic if Claude builds it, OpenAI if Codex builds it or paints for it |
| Web searches and pictures it looks for | Websites the AI chooses |
| The finished program | Your phone, then your device over Wi-Fi |

**The connections.**

- The helper only opens to your network after you use Connect iPhone. One phone at a time, with its own key, over an encrypted connection to exactly this Mac.
- To close it again, run `app/mac/.venv/bin/python3 app/mac/phone.py off`.
- Use it at home, not on public Wi-Fi, and don't open its port to the internet.
- The keys are in `~/Library/Application Support/Askflash`, readable by your Mac account only, and in the iPhone's Keychain.
- Programs run in a closed box, on the phone and on the device. They have no files and no network.

Nobody outside this project has checked the security. The device has [its own limits](../firmware/README.md#security-and-where-it-ends).

Everyone needs their own Claude or Codex login. Read their terms before you build a product or service on this.

## Update it

```sh
cd ~/Applications/askflash
git pull
zsh app/mac/setup.sh
zsh app/iphone/install.sh
```

Quit Askflash on your Mac before this and open it again afterwards. If the firmware changed too, run `zsh firmware/flash.sh update` with the board connected.

## What is in here

| | |
| --- | --- |
| `iphone/` | The iPhone app, in SwiftUI |
| `mac/` | The Mac helper, in Python. `guide.md` is what the AI reads about making a device |
| [`../runtime/`](../runtime/README.md) | Runs the programs, here and on the board |

[PROTOCOL.md](../runtime/PROTOCOL.md) explains how the app, the Mac and the board talk to each other, if you want to connect something else.

To try the app in the iPhone simulator, open Askflash on your Mac once, start a simulator and run `zsh app/iphone/Tests/simulator.sh booted`. Don't share the app it makes, because your keys are inside.

## Licence

[Apache 2.0](../LICENSE), also for your own products. The name Askflash, the star and the icon have [their own terms](../LICENSE): use them as they are, but give a product of your own its own. Parts made by others keep their own licences, listed in [THIRD_PARTY.md](../THIRD_PARTY.md).
