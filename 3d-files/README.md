# 3D files, sizes and parts

Everything you need to print the case and put an Askflash together. All sizes are in millimeters.

![All the parts pulled apart](drawings/exploded.svg)

Step by step: **[ASSEMBLY.md](ASSEMBLY.md)**

## Parts

| Part | How many | Notes |
| --- | --- | --- |
| [Waveshare ESP32-S3-Touch-AMOLED-1.43](https://www.waveshare.com/esp32-s3-touch-amoled-1.43.htm?&aff_id=134369) | 1 | The bare board with the round touchscreen, not the version in a case. Our referral link, we may earn a little if you buy. [Technical page](https://docs.waveshare.com/ESP32-S3-Touch-AMOLED-1.43) |
| Front, printed in white | 1 | `print/standard/front.stl` |
| Back with star, printed in white and yellow | 1 | `back.stl` and `star.stl`, printed together. Choose [standard or deep](#two-backs) |
| Screw M2 x 6 | 3 | Hold the case together. Flat under the head, head at most 4 wide and 2 high |
| Screw M2 x 4 (deep back: M2 x 6) | 2 | Hold the board to the back. Same kind of head |
| Magnetic ring | 1 | 55 outside, 44.6 inside, about 0.8 thick, sticky on one side. [What to look for](#the-magnetic-ring) |
| Battery, 1 cell lithium polymer, 3.7 V | 1, optional | Ours is a 402728, sold as 400 mAh. It measures 26 x 22.24 x 3.46 without wires. [Read this first](ASSEMBLY.md#battery) |
| Insulating sheet | 1, with a battery | Thin plastic film, 0.2 thick or less with its glue. Cut it with the [template](print) |

Without a battery the Askflash runs from USB-C.

## Sizes

| Front | Back |
| --- | --- |
| ![Front view with sizes](drawings/front.svg) | ![Back view with ring and screws](drawings/back.svg) |

![Side view with the total thickness](drawings/side.svg)

| | Standard back | Deep back |
| --- | --- | --- |
| Across | 55 | 55 |
| Thick, with the ring | 14.50 | 15.85 |
| Thick, without the ring | 14.20 | 15.55 |
| Front part | 7.55 | 7.55 |
| Back part | 6.65 | 8.00 |
| Board screws | M2 x 4 | M2 x 6 |

These are the sizes of the 3D model. A print can differ by a few tenths.

### Where the numbers come from

- **From the 3D model:** the case, the holes, the pocket and the thickness. The drawings are generated from `case.py`.
- **Measured by us:** the ring and the battery.
- **From Waveshare's drawing:** the glass (46) and the picture (36.75).

## Two backs

| | Standard | Deep |
| --- | --- | --- |
| Printed and built by us | Yes | **No. Only checked in the 3D model** |
| I2C and UART sockets on the board | Have to come off, which can ruin the board | Can stay on, with 0.9 to spare in the 3D model |
| Thickness with the ring | 14.50 | 15.85 |

**We recommend the deep back.** It is 1.35 thicker and you would be the first to build it, but it saves you the riskiest step.

**Never put M2 x 6 screws into the board with the standard back.** They would push into the board.

## The magnetic ring

![The ring seat, enlarged](drawings/ring.svg)

The case works with magnetic rings of the kind sold for putting MagSafe-style magnets on a phone case. Askflash is not made, tested or certified by Apple.

- Look for 55 outside, about 44.6 inside, 0.8 thick or thinner, with glue on one side. Measure it before you buy or stick it on. Sizes differ between sellers.
- It needs real **magnets**. Some rings are plain steel and only stick to a magnet.
- Magnets have a direction. Hold the ring to your phone first and see which side pulls. That side must face the phone, and the glue must be on the other side.
- We used a full ring. We have not tried rings with an extra bar below them.
- It covers the three case screws. To open the case you have to peel it off.

## Battery pocket

![The battery pocket inside the back](drawings/pocket.svg)

The pocket is 27.6 x 23.8 x 4.5 and sits 2.75 closer to USB-C than the middle. Measure your battery. The same type can differ between sellers, and batteries swell as they age, so leave room.

`print/battery-dummy.stl` is a plastic block the size of our battery. Print it to try the fit without risk.

## Print it

`print/askflash-case-standard.3mf` holds both parts with their colors, already the right way up. There is one for the deep back too. They contain shapes and colors only, so choose your own printer and filament. The STL files are in `print/standard` and `print/deep`.

What we used for ours, on a Bambu Lab P2S:

| | |
| --- | --- |
| Material | PLA, white and yellow |
| Nozzle | 0.4 |
| Layers | 0.15, the first one 0.20 |
| Walls | 3 |
| Top and bottom | 5 and 3 layers |
| Infill | 15 %, grid |
| Supports | Yes, from the plate only, threshold 18° |
| Scale | 100 %. Don't resize it |

It took about 40 minutes and 12 g. The front prints with its face down, the back with the star down.

With one color you can leave out `star.stl`. The star is then a shape 0.35 deep in the back.

## Change it

The case is one Python file with all sizes at the top. We used Python 3.13.

```sh
cd 3d-files
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python case.py              # writes the STL files
.venv/bin/python sections.py          # checks them
.venv/bin/python plate.py             # writes the 3MF, template and dummy
.venv/bin/python drawings/draw.py     # redraws the pictures
```

Put `ASKFLASH_LID=deep` in front of the first three for the deep back.

`check.py` tests the case against Waveshare's own 3D model of the board. That file is theirs, so download it from [their page](https://docs.waveshare.com/ESP32-S3-Touch-AMOLED-1.43) and run:

```sh
.venv/bin/pip install cadquery-ocp-novtk==8.0.1.1.0
.venv/bin/python check.py path/to/their-model.stp
```

It assumes the I2C and UART sockets are gone.

## Not tested

- How strong the ring's glue is over time, and how the case survives a fall
- Water. It is not waterproof
- Charging. See the [battery warning](ASSEMBLY.md#battery)
- The deep back in real life

## Licence

The case, print files, drawings and Python files: [Apache 2.0](../LICENSE), also for your own products. The name Askflash, the star and the icon have [their own terms](../LICENSE): use them as they are, but give a product of your own its own. The star is `MARK` in `case.py`.

The board, its 3D model, drawings and photos belong to Waveshare and are not included here.
