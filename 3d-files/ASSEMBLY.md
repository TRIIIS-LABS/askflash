# Put it together

Read it once from start to finish before you begin. Parts and sizes are in the [parts list](README.md).

**You need:** the parts, a small hex or Phillips screwdriver that fits your M2 screws, a craft knife, and something soft to work on. For a battery also thin plastic film, scissors and maybe tape.

![All the parts pulled apart](drawings/exploded.svg)

## Battery

Read this even if you know batteries.

- **Never connect the battery and USB-C at the same time.** The charging part on this board looks set for about 2 A. That is far too much for a small battery like ours and could start a fire. We worked this out from Waveshare's circuit drawing and have not measured it.
- **So charge the battery outside the case**, with a charger made for it. That means opening the case and peeling off the ring each time. It is a real drawback, and the reason to think twice about a battery for now.
- **Check plus and minus before you plug it in.** The board marks + and − next to the BAT socket. Battery sellers don't all wire their plugs the same way. The wrong way round can destroy the board.
- Use a battery with its own protection circuit and a plug that fits the BAT socket. Never bend, press or pierce it. It must slide in without force.
- Stop using a battery that is swollen, hot or damaged.

Not sure? Leave the battery out. The Askflash runs from USB-C.

## 1. Test the board first

Put the firmware on and pair it, as in the [firmware README](../firmware/README.md). The buttons on the board are out of reach once the case is closed.

Then unplug it.

## 2. Print

**We recommend `print/askflash-case-deep.3mf`.** With the deep back every socket stays on the board. It fits in the 3D model, but nobody has built it yet. So lay the board in it before you buy the other parts, and don't force anything. The one we built ourselves is `print/askflash-case-standard.3mf`, and that one needs step 3.

Here are the [print settings](README.md#print-it).

Take off all the supports, also inside the screw holes and the USB-C opening. We used a craft knife. Cut away from your fingers.

Try the three M2 x 6 screws in the empty case and take them out again.

## 3. Only with the standard back: take off two sockets

![Which two sockets come off](drawings/sockets.svg)

The white I2C and UART sockets next to USB-C are too tall for the standard back. With the [deep back](README.md#two-backs) you skip this step.

**This can ruin the board, and it can't be undone.** We softened the plastic with a soldering iron and pulled the sockets off with pliers. Our board still worked afterwards, but that is one board. If you know somebody who solders often, ask them.

- Unplug everything. No battery, no USB-C.
- Remove only these two. BAT, USB-C and everything else stays.
- Don't pull hard. That tears the copper off the board.
- Cut down any pins that stick up, and make sure no loose bits of metal are left on the board.

Plug in USB-C and see that the screen still works. Unplug it again.

## 4. Put in the battery

Skip this if you don't use one.

1. Try the printed `battery-dummy.stl` in the pocket, or measure your battery.
2. Print `print/insulating-sheet-standard.svg` (or `-deep`) at 100 %. Measure the line on it. It must be 20 mm.
3. Cut the shape out of thin plastic film.
4. Lay the battery in the pocket with the wires at the open corner.
5. Put the sheet over it, so that no part of the board can touch the battery. The end marked USB-C goes toward the USB-C opening. If the notches don't line up, turn it over.

![The battery pocket](drawings/pocket.svg)

## 5. Screw the board to the back

1. Hold the back with USB-C at the bottom and lay the board into it, screen facing you.
2. Check plus and minus, then plug the battery into BAT. Leave USB-C unplugged from now on. Keep the wires away from the screw posts.
3. The board must lie flat without pushing. If it doesn't, find out what is in the way.
4. Turn it over. Put the two short screws into the holes next to the star. **M2 x 4 for the standard back, M2 x 6 for the deep one.**
5. Tighten both a little at a time. Stop as soon as they are snug.

## 6. Close it

1. Put the front over the screen. Line up the USB-C opening.
2. Put the three M2 x 6 screws into the holes around the edge and tighten them gently.
3. Check that the glass moves freely in its opening and that nothing is pressed or bent.
4. Turn it on. Try the screen, touch and, without a battery, the USB-C cable.

## 7. Stick on the ring

1. Hold the ring to your phone and find the side that pulls. That side must point away from the case.
2. Lay it on the step without removing the paper. It should lie flat and cover all three screws.
3. Clean the step, take off the paper and press the ring down.
4. Follow the waiting time of your glue before you hang it on a phone.

Hold a hand under it the first few times.

## Open it again

Peel off the ring, take out the three outer screws and lift off the front.
