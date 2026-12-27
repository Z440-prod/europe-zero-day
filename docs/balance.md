# Balance measurements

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

Still open:

- The jammer truck is a complete counter to drones: nothing gets through it.
- Drone carriers without a screen trade 0.4 to 0.6 against tanks.
- The Challenger (0.80) and Pizarro (0.75) are still a little expensive.
