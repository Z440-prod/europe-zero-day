# Commander, doctrines and economy

Destroying enemy units and buildings earns combat XP equal to their base price.
Friendly, neutral and noncombatant losses give none. Every 2,000 XP earns one
support credit, even after rank 5. Spending credits preserves rank and individual
unit veterancy. Select a radar station to see rank, remaining credits and XP
needed for the next credit.

## Commander powers

There are two slots: the Recon Sweep and one Commander Strike that is replaced
as your rank rises. A new strike keeps the charge the old one had built up.
One credit buys one use of either. Each timer advances only while a credit is
available and at least one radar station is online. Low power, jamming,
ransomware and Grid Attack can interrupt the uplink. Destroying the last radar
station resets the timers but preserves rank and credits. Times assume normal
game speed.

| Rank | XP | Call | Charge | Warning and response |
|---|---:|---|---:|---|
| 1 | 2,000 | Recon Sweep reveals a 10-cell radius for 12 seconds | 12 s | The alert means an attack may follow. Move launchers and spread out. |
| 2 | 4,000 | Precision Strike sends one cruise missile | 30 s | On the missile warning, relocate mobile targets or intercept with anti-air. |
| 3 | 6,000 | Gun Run replaces it: a gunship fires eight cannon rounds in one pass | 40 s | On the gunship warning, move infantry under flak or SAM cover. |
| 5 | 10,000 | Elite Drop replaces that: two veteran assault soldiers, two veteran missile soldiers, a sniper and a medic | 60 s | On the paratrooper warning, intercept the transport and guard open landing spots with anti-infantry weapons. |

## Doctrines

At rank 2, choose one free doctrine from the Defence tab. The first completed
choice locks the other two for the match. These upgrades are permanent and also
apply to units already in play when the upgrade affects a combat stat.

| Choice | Effect | Response |
|---|---|---|
| Armour doctrine | Ground vehicles reload in 88% of the usual time and take 10% less damage. | Avoid sustained tank duels. Ambush with missile teams. |
| Air and drone doctrine | Aircraft and drones build in 80% of the usual time. | Cover production exits and raid launch sites. |
| Cyber doctrine | The Cyber Centre makes one extra bandwidth per second. | Cut power or destroy the centre. |

## Power and money

| Investment | Return | Risk and response |
|---|---|---|
| Power Plant | 100 power | Cheap and small. |
| Nuclear Plant · $1,450 | 600 power | At destruction a five-cell blast hits both armies. Space plants away from production. |

Refineries store $5,000 of ore each; there are no separate silos.

## Checking it in a running game

`tools/power-test.py` starts a game with all ten countries and issues the orders
a player would: every commander power and doctrine, the signature powers, the
Strategic Command, the Air Base, the naval yard and the nuclear plant. Only the
charge times are shortened. It prints one PASS or FAIL line per effect.
