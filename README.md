# Askflash

**A tiny round screen for the back of your phone. It becomes whatever you ask for.**

![You say "a hungry frog that catches flies with his tongue", and a moment later the frog is on the round screen](docs/demo.webp)

Hold a button, say what you want, let go. Your own Claude or Codex writes a brand new little program for it. You play with it on your iPhone first. Then one tap sends it to the round screen on the back.

There is no app store and no list to pick from. If you can describe it, you can try to have it.

**[Get your own ↓](#get-your-own)**

## What can it be?

Every one of these started as a sentence. They are real, and this is how they really move.

| | | |
| :---: | :---: | :---: |
| <img src="docs/examples/frog.webp" width="220" alt="A green frog with a crown catches a fly with its tongue"> | <img src="docs/examples/koi.webp" width="220" alt="A grumpy orange koi fish with a black top hat swims around"> | <img src="docs/examples/tea.webp" width="220" alt="A sleeping mint green teapot with a timer around it"> |
| *"A hungry frog that catches a fly with his tongue wherever I tap"* | *"A grumpy koi fish. Give him a tiny black top hat"* | *"A tea timer with a sleepy teapot"* |
| <img src="docs/examples/level.webp" width="220" alt="A brass spirit level with a green bubble and a bell"> | <img src="docs/examples/cat.webp" width="220" alt="A red cat closes its eyes while hearts float up"> | <img src="docs/examples/smiley.webp" width="220" alt="A blue smiley with a red bow tie winks"> |
| *"An old brass ship's level for hanging pictures"* | *"A red cat"* | *"A round smiley that winks when I tap it"* |

Not quite right? Just say so. "Make him mint green." "Give the frog a little golden crown." It changes that one and keeps the old version.

The screen feels taps, swipes, tilting and shaking. So it can be a pet, a game, a timer or a tool.

## How it works

![Your voice goes from the iPhone app to your Mac, your own Claude or Codex writes a small program, and the program goes back to the phone and on to the round screen](docs/how-it-works.svg)

1. **You talk.** Hold the button in the app and describe it.
2. **Your AI builds.** A helper on your Mac asks your own Claude or Codex to write the program and draw everything in it. This usually takes a few minutes.
3. **You try it.** It runs on your iPhone right away. Ask for changes until you like it.
4. **You send it.** It goes to the round screen over your Wi-Fi and stays there.

## Why

Anyone can make an app now by describing it. We wanted that for little gadgets too: something you can hold, that is one thing today and another thing tomorrow. We call it vibe electronics.

## Get your own

You copy one line. Claude does the rest.

**1. Copy this** with the button on the right.

```sh
claude "Set up Askflash for me. Download https://github.com/TRIIIS-LABS/askflash/releases/latest/download/askflash.zip to my Downloads folder, unzip it, and follow its SETUP.md step by step."
```

**2. Paste it into Terminal** on your Mac and press Return. To find it, press Command and Space and type `Terminal`.

**3. Answer its questions.** That's it.

![What Claude does: it looks at your Mac, sets up the helper, puts the software on the round screen, puts the app on your iPhone and connects them all](docs/setup.svg)

It tells you when it needs you, for the things only you can do: plug in a cable, sign in, type your Wi-Fi password, and say yes before it installs or erases something. Passwords never go into the chat.

<details>
<summary><b>I don't have Claude Code yet</b></summary>

Paste this into Terminal first. Then type `claude`, press Return and sign in. After that, go back to step 1.

```sh
curl -fsSL https://claude.ai/install.sh | bash
```

</details>

<details>
<summary><b>I use Codex</b></summary>

```sh
codex "Set up Askflash for me. Download https://github.com/TRIIIS-LABS/askflash/releases/latest/download/askflash.zip to my Downloads folder, unzip it, and follow its SETUP.md step by step."
```

</details>

<details>
<summary><b>I'd rather download it myself</b></summary>

[Download askflash.zip](https://github.com/TRIIIS-LABS/askflash/releases/latest/download/askflash.zip) and leave it in Downloads. Then paste this into Claude Code or Codex:

```
Set up Askflash for me. Find the askflash zip or folder in my Downloads, open it and follow its SETUP.md step by step.
```

</details>

**This needs Claude Code or Codex on a Mac.** The Claude website and phone app can't do it, because they can't reach your Mac.

## What you need

| | |
| --- | --- |
| A Mac | With about 40 GB free, because Apple's Xcode is big |
| An iPhone | With iOS 26 or newer |
| Claude or Codex | A paid Claude plan, or a ChatGPT plan that includes Codex |
| An Apple account | Free works, but then the app has to be installed again every 7 days |
| The round screen, optional | [Waveshare ESP32-S3-Touch-AMOLED-1.43](https://docs.waveshare.com/ESP32-S3-Touch-AMOLED-1.43), the bare board, and a USB-C cable that carries data |
| The case, optional | A 3D printer or a printing service, five small screws and a magnetic ring. [Parts list](3d-files/README.md#parts) |

**No round screen? Start anyway.** You can build things and play with them on the iPhone.

![The front and back of the printed case](docs/askflash.webp)

> **Never connect a battery and USB-C to the board at the same time.** It may charge far too strongly for a small battery, which could catch fire. [Read this before you use a battery](3d-files/ASSEMBLY.md#battery)

## Good to know

- **It's early.** We built one and use it. The setup hasn't been tried from start to finish on a second device yet, so expect a rough edge or two.
- **It's yours.** There is no Askflash account, server or tracking. Your ideas go to Anthropic or OpenAI, whichever you use, and count toward your own plan.
- **An AI works on your Mac.** It writes files and runs commands in a sandbox. [What that means and where it ends](app/README.md#security-and-where-it-ends)
- **Talking works in English for now.** You can type in any language.

## What's in here

| | |
| --- | --- |
| [app/](app/README.md) | The iPhone app and the helper on the Mac |
| [firmware/](firmware/README.md) | The software for the round screen, ready-made and as source |
| [3d-files/](3d-files/README.md) | Print files, sizes, drawings and [how to put it together](3d-files/ASSEMBLY.md) |
| [runtime/](runtime/README.md) | Runs the programs, on the phone, the Mac and the screen. [How the parts talk](runtime/PROTOCOL.md) |
| [SETUP.md](SETUP.md) | What your AI reads |

You can also do every step by hand. Each folder explains how.

## Licence

Code: [MIT](LICENSE). Case and drawings: [CC BY 4.0](3d-files/LICENSE). Parts made by others keep their own licences, listed in [THIRD_PARTY.md](THIRD_PARTY.md).

Askflash is an independent project. It is not made or supported by Anthropic, OpenAI, Apple, Waveshare, Espressif or ElevenLabs. MagSafe is a trademark of Apple Inc.
