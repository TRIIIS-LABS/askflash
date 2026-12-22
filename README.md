# Askflash

![The front and back of an Askflash](docs/askflash.webp)

A small round touchscreen that sticks to the back of your phone. Say what it should be, and your own Claude or Codex builds it.

## Set it up

Your AI does the work. You download one file and answer its questions.

1. **[Download askflash.zip](https://github.com/TRIIIS-LABS/askflash/releases/latest/download/askflash.zip)** on your Mac and leave it in Downloads.

2. **Open Claude Code.** Press Command and Space, type `Terminal`, press Return. Then type `claude` and press Return.

   Never used it? Paste this line into Terminal first, then type `claude` and sign in:

   ```sh
   curl -fsSL https://claude.ai/install.sh | bash
   ```

3. **Paste this sentence** and press Return:

   ```
   Set up Askflash for me. Find the askflash zip or folder in my Downloads, open it and follow its SETUP.md step by step.
   ```

If macOS asks whether Terminal may open your Downloads folder, allow it. Your AI asks before it installs or erases anything. You type your passwords yourself, never into the chat.

**This needs Claude Code or Codex on a Mac.** The Claude website and phone app can't do it, because they can't reach your Mac. With Codex, type `codex` instead of `claude` and paste the same sentence.

## What you need

| | |
| --- | --- |
| A Mac | With about 40 GB free, because Apple's Xcode is big |
| An iPhone | With iOS 26 or newer |
| Claude or Codex | A paid Claude plan, or a ChatGPT plan that includes Codex |
| An Apple account | Free works, but then the app has to be installed again every 7 days |
| The round screen, optional | [Waveshare ESP32-S3-Touch-AMOLED-1.43](https://docs.waveshare.com/ESP32-S3-Touch-AMOLED-1.43), the bare board, and a USB-C cable that carries data |
| The case, optional | A 3D printer or a printing service, five small screws and a magnetic ring. [Parts list](3d-files/README.md#parts) |

Without the round screen you can still build things and play with them on the iPhone.

> **Never connect a battery and USB-C to the board at the same time.** It may charge far too strongly for a small battery, which could catch fire. [Read this before you use a battery](3d-files/ASSEMBLY.md#battery)

## How it works

![You talk to the iPhone app, your Mac builds with your own Claude or Codex, and the program goes to the round screen over Wi-Fi](docs/how-it-works.svg)

There is no Askflash account, server or tracking. Your ideas go to Anthropic or OpenAI, whichever you use, under your own plan. An AI writes files and runs commands on your Mac in a sandbox. [What that means and where it ends](app/README.md#security-and-where-it-ends)

## Do it yourself

| | |
| --- | --- |
| [app/](app/README.md) | The iPhone app and the helper on the Mac |
| [firmware/](firmware/README.md) | The software for the round screen, ready-made and as source |
| [3d-files/](3d-files/README.md) | Print files, sizes, drawings and [how to put it together](3d-files/ASSEMBLY.md) |
| [runtime/](runtime/README.md) | Runs the programs, on the phone, the Mac and the screen. [How the parts talk](runtime/PROTOCOL.md) |
| [SETUP.md](SETUP.md) | What your AI reads |

## Licence

Code: [MIT](LICENSE). Case and drawings: [CC BY 4.0](3d-files/LICENSE). Parts made by others keep their own licences, listed in [THIRD_PARTY.md](THIRD_PARTY.md).

Askflash is an independent project. It is not made or supported by Anthropic, OpenAI, Apple, Waveshare, Espressif or ElevenLabs. MagSafe is a trademark of Apple Inc.
