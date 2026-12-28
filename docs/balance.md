# Balance measurements

## Version 3, 28 December 2026

Later than the tables below, which describe version 2 where they differ. Current numbers are in
[unit-stats.md](unit-stats.md).

- Submarines can leave the naval yard.
- Planes, helicopters and drones are 35% slower. Fighter jets are tougher and rearm faster.
- Cruiser range 20 to 15 cells; destroyers weaker; howitzers hurt ships near shore.
- Elite tanks carry a machine gun against soldiers. Weak national soldiers were strengthened.
- Ground air defence is weaker against aircraft. A large group of SAM sites still destroys jets in one volley.
- A hydrogen bomb is the new last-stage weapon.
- Landmarks animate at half speed.

All of this was measured in an automated arena and computer matches, not in games between people.

`python3 tools/balance-test.py` fights equal-value armies across the roster, about 200
battles in roughly nine minutes. Each battle runs twice with the sides swapped.

    tools/balance-test.py --static                  price and prerequisite checks, no game
    tools/balance-test.py --list                    battles and army sizes, no game
    tools/balance-test.py --only '^tank:'           one family
    tools/balance-test.py --bonus germany           first army gets that country's bonus
    tools/balance-test.py --rules R --weapons W     try a change without editing the mod

**Trade** is value destroyed divided by value lost. 1.0 is even and above 1 favours the
first army. Losses are counted by remaining health, so a damaged unit is partly lost.

Limits of the arena: flat open ground, armies start 14 to 24 cells apart and attack-move,
both sides see the whole fight, and there is no micromanagement, repair, rearming,
veterancy or research. A result of two mirrors that disagree is noisy. Aircraft fight one
load of ammunition. Treat differences under about 0.2 in trade as noise.

## Price, build time and prerequisites

Every country can build exactly one member of each replaced family (tank, IFV, artillery,
flak, rocket artillery, drone carrier, helicopter, UAV, jet, anti-drone laser, sea drone,
submarine). Replacements have the same prerequisites as the unit they replace. Build time
follows price for every unit except the MCV. No country has anything outside these families.

## Applied on 27 December 2026

The proposals from the first measurement are in the rules: assault squad health and rifle,
tank and IFV guns against soldiers, AT team price and missile, and the prices or stats of
the Challenger, Leopard, Centauro, Pizarro, Borsuk, CV90, Skyranger, S-80, Mangusta,
CAESAR and Krab. The rows for retired units were dropped.

Measured after the change (trade):

| Fight (equal value) | Before | Now |
|---|---:|---:|
| Tanks vs assault squads | 0.39 | 2.67 |
| IFV vs assault squads | 0.28 | 1.17 |
| Tanks vs AT teams | 0.10 | 0.46 |
| Centauro II vs shared MBT | 0.54 | 1.06 |
| Challenger / Leopard vs shared MBT | 0.80 | 0.80 / 0.97 |
| Pizarro / Borsuk / CV90 vs shared IFV | 0.68 / 0.65 / 0.51 | 0.75 / 1.01 / 0.85 |

Soldiers form a cycle: AT teams beat tanks, IFVs and light vehicles beat AT teams, and
assault squads hold their own against grenadiers and AT teams.

(Measurements of the first pass. The second pass below replaces its open items.)

## Second pass: pace and counters

### Pace

| Setting | Before | After |
|---|---:|---:|
| Movement multiplier (vehicles, soldiers, ships, aircraft; the troop transport stays at 135%) | 135% | 155% |
| Turning: most vehicles / artillery / tank turrets (per tick, 1024 = full circle) | 20 / 8 / 32 | 32 / 20 / 48 |
| Turning: IFV turret / flak truck and turret / attack helicopter / loiter drone | 48 / 40 / 26 / 40 | 64 / 52, 56 / 36 / 52 |
| Turning: submarine / destroyer / cruiser / stealth jet / Gripen / strike UAV / transport helicopter | 20 / 28 / 12 / 24 / 32 / 20 / 20 | 28 / 36 / 18 / 28 / 36 / 28 / 30 |
| Production time (all queues) | 100% | 75% (a battle tank: 28.8 s to 21.6 s at 25 ticks per second) |
| Ore loading delay per bale | 4 | 3 |
| Starting money | $5000 | $7500 (7500 added to the lobby list) |
| Bot attack squad size, rush / normal | 20 / 40 | 14 / 24 |

A map or lobby that sets its own starting money overrides the new default.

### Units

| Unit or weapon | Before | After |
|---|---|---|
| Jammed drones | 40% speed, cannot attack, lose health | 40% speed, 50% damage, lose health. Boats and the loiter, FPV, carrier and strike drones can attack. The Ukrainian raid still cannot |
| Swarm Carrier | $1550, 3 drones per 320 ticks | $1400, 4 per 290 |
| FPV Swarm Truck | $1650, 4 per 320 | $1550, 5 per 290 |
| Lancet Launcher | $1600, reload 310, loiter drone warhead (26000) | $1500, reload 290, own warhead: 32000, 40% against soldiers |
| Carrier drone warhead | 9000 | 12500, 35% against soldiers |
| Pizarro | 35000 HP | 38000 HP (price unchanged at $1000) |
| CV90 | $950 | $900 |
| CAESAR | $1000 | $950 |
| Submarine / S-80 | $950 / $1050, torpedo reload 100 | $1100 / $1200, reload 130 (also the cruiser-facing torpedo) |
| Destroyer | 40000 HP | 60000 HP |

The Challenger 3 price is unchanged: it measured 0.95 against the shared battle tank before this pass, and
a $50 cut pushed it to 1.27.

### Measured

Full run of 161 battles after the changes. Army sizes are whole units, so a small price change can move a
result a lot; rows marked "mirrors differ" by the tool are noise.

| Fight (equal value) | Before | After |
|---|---:|---:|
| Swarm Carrier / FPV truck / Lancet vs battle tanks | 0.50 / 0.48 / 0.56 | 0.82 / 0.78 / 0.82 |
| The same vs tanks with flak escort | 0.40 / 0.40 / 0.49 | 0.55 / 0.61 / 0.68 |
| The same vs tanks with a jammer | 0.00 / 0.00 / 0.00 | 0.56 / 0.45 / 0.40 |
| FPV drones / loiter drones / strike UAV vs tanks with a jammer | 0.01 / 0.00 / 0.38 | 0.71 / 0.52 / 0.38 |
| Pizarro / CV90 / Borsuk vs shared IFV | 0.79 / 0.78 / 0.88 | 0.94 / 0.99 / 0.96 |
| Challenger / Leopard / Centauro vs shared tank | 0.95 / 0.98 / 1.07 | 1.02 / 1.02 / 1.08 |
| Submarine / S-80 vs destroyers (first is the submarine) | 3.66 / 2.28 | 1.17 / 1.96 |
| Sea Drone / Magura vs destroyers | 0.99 / 1.20 | 0.88 / 0.77 |
| CAESAR vs Krab | 0.71 | 1.25 |

Still outside 0.8 to 1.25 without being a planned counter:

- Carriers against soldiers are now 1.23 to 1.39. The Magura (0.77) and the FPV truck vs tanks (0.78) sit just under.
- S-80 against destroyers: 1.96.
- Rafale against Gripen: 0.66. France pays 15% less for aircraft, which the arena does not apply.
- FPV drones against unescorted IFVs (1.88) and tanks (1.45). Drones are meant to need an anti-air escort.
- Gripen against helicopters (2.04) and the shared stealth jet against helicopters (0.71 to 0.84) depend heavily on who fires first.
- Rows involving the CAESAR, rocket artillery and soldiers against artillery swing between mirrors.

Countries were not compared over a series of full matches in this pass. `tools/match-test.py` rotates them
around the start positions; two matches before the changes showed eliminations following the start position
more than the country.
One 9000-tick match after the changes ran cleanly: all nine bots were still in, with $29,000 to $36,500 harvested.

## World map powers

Measured on 27 December 2026 with `tools/balance-test.py`, both mirrors, no country bonuses (the arena is described
at the top). Germany's and France's units also serve the EU and are unchanged.

| Fight (equal value) | Trade |
|---|---:|
| Abrams / Type 99A / Arjun / Type 10 vs shared battle tank | 1.03 / 1.06 / 1.17 / 1.04 |
| Abrams vs Type 99A / Arjun / Type 10 / Leopard / Challenger | 1.23 / 1.09 / 1.09 / 1.06 / 1.03 |
| Type 99A vs Arjun / Type 10, Arjun vs Type 10 | 0.84 / 1.16, 1.07 |
| Guarani vs shared IFV / Borsuk / CV90 | 1.04 / 1.11 / 1.12 |
| Aegis vs destroyers / submarines / sea drones | 0.99 / 0.59 / 1.07 (shared destroyer vs submarines 0.76) |
| Super Tucano vs attack helicopters (two runs) | 0.70 and 0.87 |
| Wing Swarm Carrier vs battle tanks / AT teams (shared carrier) | 0.78 / 1.23 (0.70 / 1.49) |
| BrahMos vs battle tanks (shared rocket artillery) | 0.36 (0.27) |

Aircraft that fly one load without loss have no trade. Value destroyed per value sent against battle tanks: Reaper
0.51, TB2 0.40, Strike UAV 0.37; Super Tucano 0.66, shared attack helicopter 0.62.

Outside 0.8 to 1.25 between units that are not a planned counter:

- The Aegis loses to submarines more clearly than the shared destroyer. It is an air defence ship: helicopters lose 4.55 to 1.
- Guarani against assault squads: 1.38 to 1.54 in three runs (shared IFV 0.95 to 1.06). Not tuned further.
- Wing Swarm Carrier against battle tanks, 0.78, as for the other carriers.
- Stealth jet against Super Tucano: 0.49, in a small fight of 2 against 3. Against attack helicopters the jet gets 0.62
  and 0.72 in two runs, so it is weak against both.

Strikes on three construction yards in `tools/power-test.py`, damage and charge time in ticks: Storm Shadow 53,000 / 5700,
precision cruise 33,000 / 4500, drone raid 52,000 to 71,000 / 6450, stealth bomber 62,000 / 6600, ballistic missile
56,000 / 6300.

## Start positions

`python3 tools/mapgen/fairness.py [europe] [central-europe]` measures the saved maps (`--maps DIR` for another
version). Distances are walking distances in cells. Income is what all capturable places within that distance pay
together, in credits a minute at normal speed. Ore counts cells within 30 cells, room counts free buildable cells
within 20.

Garrison houses (`garrisons` in `tools/mapgen/regions.py`): every start has one within 40 cells and three within 60,
and `check.py` fails if a map gives anyone more or fewer. `python3 tools/garrison-test.py SCRATCH_DIR [MAP]` plays them.

| Europe | Nearest enemy | Income within 40 | Income within 60 | Ore | Room |
|---|---:|---:|---:|---:|---:|
| United Kingdom | 55 to 74 (France) | 1360 to 2640 | 4840 to 6020 | 169 to 184 | 920 to 968 |
| France | 55 to 74 (UK) | 3380 to 2700 | 8740 to 7340 | 161 to 180 | 956 to 1021 |
| Germany | 64 to 77 (Poland) | 3060 to 2540 | 6120 to 6200 | 144 to 184 | 992 to 1021 |
| Italy | 132 to 114 (France) | 880 to 2840 | 1840 to 5520 | 178 to 156 | 591 to 815 |
| Spain | 130 to 119 (France) | 880 to 2720 | 2860 to 5580 | 168 to 174 | 1063 to 1055 |
| Poland | 64 to 77 (Germany) | 2360 to 2600 | 6120 to 7240 | 160 to 194 | 963 to 1046 |
| Ukraine | 82 to 88 (Poland) | 400 to 2840 | 4220 to 5880 | 144 to 168 | 991 to 1004 |
| Russia | 93 to 111 (Ukraine) | 2160 to 3120 | 3440 to 5440 | 144 to 160 | 820 to 1006 |
| Turkey | 173 to 129 (Ukraine) | 2780 to 2660 | 2780 to 5700 | 171 to 193 | 1050 to 988 |
| Sweden | 259 to 127 (Poland) | 880 to 2660 | 2660 to 5480 | 146 to 168 | 436 to 881 |

| Central Europe | Nearest enemy | Income within 40 | Income within 60 | Ore | Room |
|---|---:|---:|---:|---:|---:|
| France | 63 to 64 | 2940 to 4300 | 4780 to 7340 | 175 to 177 | 1013 to 1020 |
| Germany | 63 to 64 | 4740 to 6020 | 7720 to 9000 | 185 to 201 | 946 to 979 |
| Italy | 64 to 64 | 3540 to 4420 | 5640 to 6920 | 145 to 183 | 858 to 871 |
| Poland | 69 to 69 | 4760 to 4360 | 6260 to 7220 | 194 to 209 | 995 to 1000 |

What changed on Europe:

- Most starts moved a few cells to spread them out; Kyiv moved about 20 cells south and Ankara about 26 west.
- A causeway runs from Stockholm over Saaremaa to Latvia and Estonia. It closes the gulfs of Bothnia, Finland and
  Riga to ships. The Baltic keeps its way to the ocean.
- A crossing at Canakkale is a second way into Turkey. It closes the Sea of Marmara to ships; the Black Sea was closed before.
- The shores of central Italy are a few cells further out.

The generator tops up the poorest starts to the `floors` in `tools/mapgen/regions.py` (ore, income, open ground).

## National tech centre units

Measured on 28 December 2026 with `tools/balance-test.py`, equal value, both mirrors, no country bonuses. The arena does
not know the limit of three elite units, and its armies attack-move, so long range counts for little.

| Fight | Trade |
|---|---:|
| Leclerc / Panther / Ariete / Leopard 2E / K2 / Armata / Strv 122 vs battle tanks | 0.96 / 1.22 / 0.94 / 0.96 / 0.85 / 1.06 / 0.97 |
| The same vs AT teams (battle tank 0.47) | 0.25 to 0.53 |
| Marine / Legionnaire / Bersagliere / Mortar / Shmel vs assault squads | 0.68 / 0.81 / 0.84 / 0.83 / 0.87 |
| Panzergrenadier / GROM / Stugna / Beret / Ranger vs assault squads (Sniper 0.54) | 0.25 / 0.31 / 0.05 / 0.33 / 0.49 |
| Panzergrenadier / Stugna / Shmel vs battle tanks | 2.05 / 1.82 / 0.48 |
| Railgun / FPV Nest / Rapid Gun / Fortress Gun / Mortar Bunker / RBS 15 vs battle tanks (Turret 1.50) | 1.17 / 1.75 / 0.77 / 0.62 / 0.60 / 0.47 |
| Pantsir / Korkut vs battle tanks | 0.19 / 0.10 |
| Railgun / RBS 15 / Fortress Gun vs assault squads (Turret 2.95) | 1.06 / 1.81 / 11.9 |
| Sky Sabre / Pilica / Rapid Gun / Pantsir / Korkut vs attack helicopters (SAM 6.96) | 3.31 / 6.45 / 4.55 / 2.49 / 5.39 |
| RBS 15 / Rapid Gun / Neptune vs destroyers | 1.28 / 1.01 / 0.46 |
| FPV Nest vs tanks with a jammer | 1.10 |
| Kizilelma vs Stealth Jet / attack helicopters / tanks with a jammer | 1.07 / 0.66 / 0.59 |

Soldiers that are more than riflemen lose to the same money in assault squads on purpose: explosives, missiles and
hiding are what they cost. Every soldier but the Stugna team beats AT teams, as assault squads do (22).
