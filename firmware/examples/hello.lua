-- Tap the star to count. The number survives unplugging.
local count = load("count", 0)
local squash = 0

function draw(t, dt)
  squash = squash * math.max(0, 1 - 9 * dt)
  clear(0x2F66FF)
  oval(233, 372, 96 + squash * 40, 16, 0x1B45CC)
  burst(233, 205 + 7 * math.sin(t * 2), 230 + squash * 60, 5 * math.sin(t * 1.3))
  text(count, 233, 205 + 7 * math.sin(t * 2), 84, 0x0B0B0B)
  text(count == 0 and "Tap me" or "taps", 233, 412, 34, 0xFFFFFF)
end

function tap(x, y)
  count = count + 1
  squash = 1
  save("count", count)
end
