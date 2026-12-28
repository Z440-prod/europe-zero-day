# Counters

Use a scout to reveal distant targets and order the armed drones to attack with right-click. Loiter drones can also target clear ground with Ctrl-right-click.

| Drone | What it does | Stopped by |
|---|---|---|
| Scout Drone | long sight, detects hidden units | jammer truck, laser, anti-air |
| FPV Drone | dives into one ground or water target | jammer truck, laser, anti-air |
| Loiter Drone | heavy one-way blast | laser, flak, jammer truck |
| Strike UAV | four missiles, rearms at the Drone Hub or Air Base | anti-air, aircraft, laser |

| Counter | Effect |
|---|---|
| Jammer Truck (8 cells) | enemy drones slow to half speed, hit for half and lose health until they fall. Sustained attacks still get through, so add flak or a laser. The Ukrainian raid cannot fire at all inside it |
| Point Laser (8 cells) | fast beam, drones only, needs power |
| Flak truck, SAM | drones are ordinary air targets |

`tools/drone-test.py` scripts these fights and fails if a drone or a counter stops working.
