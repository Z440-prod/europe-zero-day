# Performance measurements

Same PC and method each time: `Launch.Benchmark`, SDL offscreen, 9 computer players on Europe, 15000 ticks
with `tools/testmap.py europe 15000 "" 1`. Offscreen draw times are not the real frame rate; compare runs
only with each other. Times in milliseconds.

## Baseline, 27 December 2026 (commit e386f9a, Europe 384x336)

| Sample | Ticks | Mean | 99th percentile | Max |
|---|---|---:|---:|---:|
| tick_time | 0-3000 | 5.4 | 12.1 | 425 |
| tick_time | 11000-15000 | 12.5 | 26.4 | 64 |
| tick_actors | 11000-15000 | 3.9 | 9.8 | 50 |
| bot_tick | 11000-15000 | 0.8 | 7.5 | 49 |
| render | 11000-15000 | 5.9 | 10.7 | 42 |

About 2050 actors late in the match. Game speed "default" is one tick per 40 ms, so the simulation is not
what makes the game feel slow on this machine.

## Europe map size, 27 December 2026

9 computer players, ticks 11000 and up, SDL offscreen. Other work loaded the machine at times; the 384 and
512 rows were run back to back.

| Size | Map actors | Tick mean / 99th percentile (ms) | World load | Peak RAM | Result |
|---|---:|---|---:|---:|---|
| 384x336 | 1269 | 13.1 / 26.6 | 3.3 s | 1.02 GB | previous size |
| 512x448 | 1578 | 13.6 / 29.1 | 4.5 s | 1.33 GB | **chosen** (thin p99 margin) |
| 640x560 | 2398 | 20.5 / 46.1 | 5.8 s | 1.73 GB | over the limit |
| 768x672 | 2998 | 21.1 / 52.0 | 10.5 s | 2.2 GB | over the limit |

The 640 and 768 runs had denser scenery than the final map. The limit is a mean under 15 ms and a 99th
percentile under 30 ms.

## Less work per tick, 27 December 2026

`rules/performance.yaml` and `weapons/performance.yaml`, measured on Europe 512x448 with 9 computer players
and the screen following one of them through fog, before and after back to back (one run each, wall time,
machine load 3 to 5). Fixed random seed in a private engine copy. Mean / 99th percentile in milliseconds:

| Ticks | tick_time before | tick_time after | Mean |
|---|---:|---:|---:|
| 0-3000 | 6.66 / 12.3 | 4.62 / 9.7 | -31% |
| 3000-7000 | 7.67 / 12.1 | 5.58 / 10.5 | -27% |
| 7000-11000 | 9.53 / 17.4 | 7.57 / 14.7 | -21% |
| 11000-15000 | 14.43 / 41.3 | 12.13 / 35.3 | -16% |

Late single ticks still pass 30 ms (86 before, 60 after, of 4000). They are .NET garbage collections and
computer players searching paths for idle harvesters, not map content.

- The engine keeps a remembered copy per player of every `FrozenUnderFog` actor. Decorative houses no longer use it.
- Every scenery building queued a "wipe scorch marks" job per cell and layer, 7000 in all, rechecked every tick
  until explored. A benchmark with the whole map revealed hides this cost.
- `RevealsShroud@GAPGEN` doubled sight updates for gap generators that this mod does not have. Sight work fell
  from 14% to 8% of the tick in one profile each; the gain in total tick time was too small to separate from noise.
- After 5000 ticks both versions had the same actors, buildings and cash for every computer player.

The benchmark writes `tick_time` one row late: row N holds tick N-1. Keep maps at or under 512 cells per side: above
that the radar texture, uploaded every frame, grows from 1024x1024 to 2048x2048.

## World map package, 27 December 2026

`tools/bot-match.py DIR --map world --edition map --spawns 0,1,2,3,4,5,6,7 --bots rush,normal,turtle,naval --ticks 16000
--bench`, 8 computer players in stock Red Alert, one run each, machine load 2.1 to 2.2, pinned to four cores. The engine
copy had its default game speed set to 1 ms per tick. tick_time, mean / 99th percentile in milliseconds:

| Ticks | World | Europe, 8 computer players |
|---|---:|---:|
| 0-4000 | 7.7 / 22.8 | 8.1 / 23.9 |
| 4000-8000 | 11.5 / 24.9 | 11.9 / 26.0 |
| 8000-12000 | 14.2 / 30.6 | 14.3 / 33.8 |
| 12000-16000 | 15.7 / 35.3 | 15.4 / 44.9 |
| Whole match | 12.2 / 28.7 | 12.4 / 32.1 |

The whole match is within the limit, the last quarter just over it. A profile shows no single cause: unit orders, scripted
proximity triggers, animation and sight. `Launch.Map` forces the normal game speed (40 ms) whatever the map says. At that
pace and without pinning the same ticks measured about 50% slower on both maps (world 24.1 / 61.6 in ticks 12000-15000),
probably because the processor clocks down between ticks. Compare only runs of the same pace.

## Late game with 10 computer players, 28 December 2026

`tools/bot-match.py DIR --map europe --edition map --spawns 0,1,2,3,4,5,6,7,8,9 --bots rush,normal,turtle,naval --ticks 20000
--bench` in stock Red Alert, one tick per 1 ms, one run each. tick_time, mean / 99th percentile in milliseconds:

| Run | Machine load | 8000-12000 | 12000-16000 | 16000-20000 |
|---|---|---:|---:|---:|
| Before | 15 to 19 | 20.5 / 57 | 24.9 / 74 | 27.6 / 89 |
| Before, again | 3.0 to 3.5 | 16.3 / 46 | 20.2 / 60 | 19.0 / 53 |
| After | 9 to 15 | 17.7 / 46 | 23.0 / 63 | 24.6 / 62 |

The load differed too much for these times to show a gain. Not yet measured: the new package on a quiet machine. Shares of the
tick in a 40 s profile from tick 15000 depend less on the load: the script's proximity triggers fell from 6.8% (before, again) to
3.6% (after).

- The map plays at 30 ms per tick, and late in the match 6 to 27% of ticks took longer than that before the change.
- Every computer player's search for a new ore field took 40 to 60 ms on average, in a single tick.
- Not solved: a unit that chases a target it cannot reach may search the whole continent, up to 400 ms in one tick
  (`MoveWithinRange`). That is engine code. No rule limits it.
- About 2100 of the 2900 actors are neutral, most of them scenery.

## Europe 2.0 (ranks removed, national content), 28 December 2026

Same method, `--map europe`, 8 computer players, machine load 2.8 to 2.9. Whole match 12.9 / 31.5 ms (was 12.4 / 32.1
at load 2.1 to 2.2); ticks 12000-16000 15.1 / 36.2 ms (was 15.4 / 44.9).
