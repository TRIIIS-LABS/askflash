# Askflash

**A small round screen that becomes whatever you need. Just ask for it.**

![Someone asks "count my push-ups and remember my record", and a moment later the round screen counts push-ups. Then it becomes a dog that shows if it was fed, a frog and a level](docs/demo.webp)

Hold a button, say what you need, let go. Your own AI writes a brand new little program for it. You try it on your iPhone first. Then one tap sends it to the round screen, on the back of your phone or anywhere else.

There is no app store and no list to pick from. If you can describe it, you can try to have it.

**[Copy the prompt ↓](#get-your-own)**

## What can it be?

Something useful. Each of these started as one sentence. They are real programs, and this is how they move.

| | | |
| :---: | :---: | :---: |
| <img src="docs/examples/pushups.webp" width="220" alt="A man does push-ups while the number goes from 18 to 21 and a star shows a new best"> | <img src="docs/examples/list.webp" width="220" alt="A yellow shopping list with milk, eggs, bread and dog food gets ticked off"> | <img src="docs/examples/dog.webp" width="220" alt="A dog waits at an empty bowl, eats, and the screen says Fed at 17:43"> |
| *"Count my push-ups and remember my record"* | *"My shopping list: milk, eggs, bread and dog food"* | *"Did anyone feed the dog today?"* |
| <img src="docs/examples/water.webp" width="220" alt="A drop falls, the water rises from glass 3 to 5 of 8 and a rubber duck floats up with it"> | <img src="docs/examples/level.webp" width="220" alt="A brass spirit level with a green bubble and a bell"> | <img src="docs/examples/tea.webp" width="220" alt="A sleeping mint green teapot with a timer around it"> |
| *"Count my glasses of water, 8 a day"* | *"An old ship's level for hanging pictures"* | *"A tea timer with a sleepy teapot"* |

Or something just for fun.

| | | |
| :---: | :---: | :---: |
| <img src="docs/examples/frog.webp" width="220" alt="A green frog with a crown catches a fly with its tongue"> | <img src="docs/examples/koi.webp" width="220" alt="A grumpy orange koi fish with a black top hat swims around"> | <img src="docs/examples/cat.webp" width="220" alt="A red cat closes its eyes while hearts float up"> |
| *"A hungry frog that catches a fly with his tongue wherever I tap"* | *"A grumpy koi fish. Give him a tiny black top hat"* | *"A red cat"* |

Not quite right? Just say so. "Make it 10 glasses." "Give the frog a little golden crown." It changes that one and keeps the old version.

It feels taps, swipes, tilting and shaking, it knows the time, and it remembers things when you switch it off. It has no sound, and it can't look things up on the internet, so no live weather or messages.

## How it works

![Your voice goes from the iPhone app to your Mac, your own AI writes a small program, and the program goes back to the phone and on to the round screen](docs/how-it-works.svg)

1. **You talk.** Hold the button in the app and describe it.
2. **Your AI builds.** A helper on your Mac asks your own AI to write the program and draw everything in it. This usually takes a few minutes.
3. **You try it.** It runs on your iPhone right away. Ask for changes until you like it.
4. **You send it.** It goes to the round screen over your Wi-Fi and stays there.

## Get your own

You copy one prompt. Your AI does the rest.

**1. Copy the prompt** with the button on the right.

```
Set up Askflash for me.
Download https://github.com/TRIIIS-LABS/askflash/releases/latest/download/askflash.zip
to my Downloads folder, unzip it, and follow its SETUP.md step by step.
```

**2. Paste it into your AI** on your Mac. Claude Code, Codex or any other one that can run commands there.

**3. Answer its questions.** That's it.

![What your AI does: it looks at your Mac, sets up the helper, puts the software on the round screen, puts the app on your iPhone and connects them all](docs/setup.svg)

It tells you when it needs you, for the things only you can do: plug in a cable, sign in, type your Wi-Fi password, and say yes before it installs or erases something. Passwords never go into the chat.

<details>
<summary><b>Which AI can I use?</b></summary>

**To set it up:** any AI that can run commands on your Mac. A chat on a website or a phone can't, because it can't reach your Mac.

**To build things with it:** Claude Code or Codex for now, with your own Claude or ChatGPT plan. The helper starts one of those two each time you ask for something.

</details>

<details>
<summary><b>I don't have one yet</b></summary>

Get [Claude Code](https://code.claude.com/docs/en/setup) or [Codex](https://developers.openai.com/codex/cli), whichever plan you already have. Open it, sign in, and paste the prompt.

</details>

<details>
<summary><b>I'd rather download it myself</b></summary>

[Download askflash.zip](https://github.com/TRIIIS-LABS/askflash/releases/latest/download/askflash.zip) and leave it in Downloads. Then give your AI this prompt:

```
Set up Askflash for me. Find the askflash zip or folder in my Downloads, open it and follow its SETUP.md step by step.
```

</details>

## What you need

| | |
| --- | --- |
| A Mac | With about 40 GB free, because Apple's Xcode is big |
| An iPhone | With iOS 26 or newer |
| Your own AI | Claude Code with a paid Claude plan, or Codex with a ChatGPT plan that includes it |
| An Apple account | Free works, but then the app has to be installed again every 7 days |
| The round screen, optional | [Waveshare ESP32-S3-Touch-AMOLED-1.43](https://www.waveshare.com/esp32-s3-touch-amoled-1.43.htm?&aff_id=134369), the bare board without a case, and a USB-C cable that carries data. This is our referral link, we may earn a little if you buy |
| The case, optional | A 3D printer or a printing service, five small screws and a magnetic ring. [Parts list](3d-files/README.md#parts) |

**No round screen? Start anyway.** You can build things and play with them on the iPhone.

> **Never connect a battery and USB-C to the board at the same time.** It may charge far too strongly for a small battery, which could catch fire. [Read this before you use a battery](3d-files/ASSEMBLY.md#battery)

## Where it goes

| On your phone | On your keys |
| :---: | :---: |
| <img src="docs/on-phone.webp" width="400" alt="The round screen flies in, snaps onto the back of a phone and a shopping list gets ticked off"> | <img src="docs/on-keys.webp" width="400" alt="The round screen swings on a keyring next to two keys and shows floor 3, row C, with a small red car"> |
| Magnets snap it onto a MagSafe iPhone or case. Pull it off when you want it somewhere else. | *"Remember where I parked, the floor and the row."* **Still an idea:** our printed case has no loop for a keyring yet. |

The case is open too, so you can change it. A loop for your keys, a stand for your desk, a clip for your bike: ask your AI, and print it.

![The front and back of the printed case](docs/askflash.webp)

Away from a cable it needs a small battery, and that part isn't easy yet. Read the warning above first.

## Why

Anyone can make an app now by describing it. We wanted that for little gadgets too: something you can hold, that is one thing today and another thing tomorrow. We call it vibe electronics.

## Good to know

- **It's early.** We built one and use it. The setup hasn't been tried from start to finish on a second device yet, so expect a rough edge or two.
- **It's yours.** There is no Askflash account, server or tracking. Your ideas go to the AI you use, and count toward your own plan.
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

**Use it, change it, build on it, even sell what you make.** The code and the case are [Apache 2.0](LICENSE).

**Just don't use our branding as yours.** The name Askflash, the yellow star and the app icon have their [own terms](LICENSE). Keep them on your own device and when you share Askflash. If you release your own product, give it its own name, star and icon.

Parts made by others keep their own licences, listed in [THIRD_PARTY.md](THIRD_PARTY.md).

Askflash is an independent project. It is not made or supported by Anthropic, OpenAI, Apple, Waveshare, Espressif or ElevenLabs. MagSafe is a trademark of Apple Inc.
