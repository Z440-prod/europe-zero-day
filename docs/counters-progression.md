# Strikes and economy

## Recon Sweep and strikes

Every Radar Dome offers the Recon Sweep. A Tech Centre adds three strikes. They
cost nothing and recharge on their own timers, which advance only while at least
one radar station is online: low power, jamming, ransomware and Grid Attack
interrupt it. Losing the last radar station takes all four away and resets their
timers; losing the last Tech Centre does so for the strikes only. Times assume normal game speed.

| Call | Needs | Charge | Warning and response |
|---|---|---:|---|
| Recon Sweep reveals a 10-cell radius for 12 seconds | Radar Dome | 2 min | The alert means an attack may follow. Move launchers and spread out. |
| Precision Strike sends one cruise missile | Tech Centre, Radar Dome | 3 min | On the missile warning, relocate mobile targets or intercept with anti-air. |
| Gun Run: a gunship fires eight cannon rounds in one pass | Tech Centre, Radar Dome | 3 min | On the gunship warning, move infantry under flak or SAM cover. |
| Elite Drop: two veteran assault soldiers, a veteran missile soldier and a medic | Tech Centre, Radar Dome | 4 min | On the paratrooper warning, intercept the transport and guard open landing spots with anti-infantry weapons. |

## Power and money

| Investment | Return | Risk and response |
|---|---|---|
| Power Plant | 100 power | Cheap and small. |
| Nuclear Plant · $1,450 | 600 power | At destruction a five-cell blast hits both armies. Space plants away from production. |

Refineries store $5,000 of ore each; there are no separate silos.
Cash per kill (a tenth of the price) is a lobby option, off by default.

## Checking it in a running game

`tools/power-test.py` starts a game with all ten countries and issues the orders
a player would: the scan, every strike, the signature powers, the
Strategic Command, the Air Base, the naval yard and the nuclear plant. Only the
charge times are shortened. It prints one PASS or FAIL line per effect.
