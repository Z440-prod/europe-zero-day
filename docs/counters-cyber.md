# Cyber warfare and its counters

## One building

| Building | Cost | What it does |
|---|---|---|
| Cyber Centre (`ezcycmd`) | 2000, 80 power | Links buildings within 10 cells, +3 bandwidth per second, launches the attacks and unlocks the Cyber Shield; one per player |

It needs radar. The Internet Exchange (map building, capture it) gives +1 bandwidth per second.

Linked factories build about 20% faster and linked defences reload 15% faster. A ransomed or
unpowered Cyber Centre links nothing.

## Attacks

| Attack | Bandwidth / trace | What it does | With a Cyber Shield |
|---|---|---|---|
| Grid Attack | 80 / 55 | Radar down and support powers stop charging for 30 s; power plants blacked out for 20 s | 10 s, no blackout |
| Ransomware | 70 / 45 | Locks one building (no selling it) and slows every building on the victim's network for 60 s | Lock lasts 10 s, nothing is slowed |
| Drone Takeover | 60 / 40 | In a 6-cell area, takes enemy drones for 30 s and spoofs everything else there for 40 s: missiles go astray, shells scatter, drones hit for 40% | Immune |

There is no ransom to pay. The lock and the slowdown run out, or an engineer within 2 cells of a
building clears them from it.

## The Cyber Shield

One upgrade, $1200, bought in the Defence tab once you have a Cyber Centre. It is installed into the
centre: it stops while the centre is on low power and is lost if the centre is destroyed, sold or
captured. It also turns the Cyber Centre into a decoy: the first attack each enemy aims at it traces
them at once and does nothing else. An enemy unit that comes within 4 cells sees through the decoy.

## Trace meter

Each attack raises the attacker's trace; it fades by 1 per second. At 100 the victim sees the attacker's
Cyber Centre for 30 s and the attacker cannot attack for 60 s. The meter and bandwidth are shown in the
tooltip of each cyber power.

## Countries

- Sweden: attacks against it last 70% as long and add 150% trace. Only Sweden has Network Lockdown
  (80 bandwidth): ends every running attack and blocks new ones for 30 s.
- England: gains 75% of the normal trace.

Attacks can only target explored ground. An order with no valid target costs nothing.
Seconds assume normal game speed (25 ticks per second).
