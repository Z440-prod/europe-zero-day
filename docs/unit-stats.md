# Unit and structure reference

Regenerate with `python3 tools/duel-test.py --write-stats`. These are base values from the
active mod manifest and its pinned engine rules. Each row represents one queue entry
with hit points, including scenario-only unlocks. Scripted payloads, disabled legacy
units and research purchases are excluded.

Speed is the base movement value before the shared 135% pace modifier. Prices, armour
and weapons omit bonuses, upgrades, veterancy, terrain, and conditional modifiers.
Range uses cells with 1,024 subunits per cell. Weapon entries give range, burst × raw
damage per shot and reload in ticks at 25 ticks per second. Armour, splash, projectile
travel, burst gaps and reload modifiers affect actual damage. Effect weapons can trigger
secondary attacks. A dash in Country means no positive country prerequisite.

Run `python3 tools/duel-test.py` in a built checkout for mirrored peer fights.
The provisional limit is a 25 percentage point average remaining-health gap.
Use `--max-gap 20` to tighten it. Any missing result or untouched pair fails.
Dedicated counter matchups are covered separately by `tools/drone-test.py`.

| Queue | Name (actor) | Country | Price | HP | Armour | Speed | Power | Weapon · range · burst × damage / reload |
|---|---|---|---:|---:|---|---:|---:|---|
| Aircraft | A129 Mangusta (`ezmangusta`) | italy | 1500 | 13000 | Light | 180 | — | HellfireAA · 4c0 · 2×3000 / 30<br>EzPatrolMissile · 7c0 · 2×6000 / 48 |
| Aircraft | Attack helicopter (`heli`) | — | 1600 | 12000 | Light | 165 | — | HellfireAA · 4c0 · 2×3000 / 30<br>HellfireAG · 5c0 · 2×6000 / 34 |
| Aircraft | Bayraktar TB2 (`eztb2`) | turkey | 1750 | 14000 | Light | 125 | — | EzPatrolMissile · 7c0 · 2×6000 / 48 |
| Aircraft | FPV Drone (`ezfpv`) | — | 300 | 2500 | Light | 180 | — | EzFpvCharge · 0c768 · 1×16000 / 20 |
| Aircraft | Gripen (`ezgripen`) | sweden | 1750 | 7800 | Light | 315 | — | EzhvAirMissile · 8c0 · 2×7000 / 25<br>EzhvStandoffMissile · 8c0 · 2×6000 / 40 |
| Aircraft | Loiter Drone (`ezloiter`) | — | 700 | 5000 | Light | 120 | — | EzLoiterCharge · 0c768 · 1×26000 / 20 |
| Aircraft | Rafale (`ezrafale`) | france | 2100 | 11000 | Light | 275 | — | EzhvAirMissile · 8c0 · 2×7000 / 25<br>EzhvStandoffMissile · 8c0 · 2×6000 / 40 |
| Aircraft | Scout Drone (`ezscout`) | — | 200 | 2000 | Light | 170 | — | — |
| Aircraft | Stealth Jet (`ezhvfighter`) | — | 2000 | 9000 | Light | 270 | — | EzhvAirMissile · 8c0 · 2×7000 / 25<br>EzhvStandoffMissile · 8c0 · 2×6000 / 40 |
| Aircraft | Strike UAV (`ezstrike`) | — | 1400 | 12000 | Light | 110 | — | HellfireAG · 5c0 · 2×6000 / 34 |
| Aircraft | T129 ATAK (`ezatak`) | turkey | 1800 | 14500 | Light | 172 | — | HellfireAA · 4c0 · 2×3000 / 30<br>HellfireAG · 5c0 · 2×6000 / 34 |
| Aircraft | Transport helicopter (`tran`) | — | 900 | 14000 | Light | 155 | — | — |
| Building | Air Base (`afld`) | — | 500 | 100000 | Wood | — | -20 | — |
| Building | Allied Barracks (`tent`) | — | 500 | 60000 | Wood | — | -20 | — |
| Building | Cyber Centre (`ezcycmd`) | — | 2000 | 80000 | Wood | — | -80 | — |
| Building | Drone Hub (`ezhub`) | — | 1000 | 70000 | Wood | — | -30 | — |
| Building | Naval Yard (`syrd`) | — | 1000 | 100000 | Wood | — | -20 | — |
| Building | Nuclear Plant (`eznuclear`) | — | 1450 | 90000 | Wood | — | 600 | — |
| Building | Ore Refinery (`proc`) | — | 1400 | 90000 | Wood | — | -30 | — |
| Building | Power Plant (`powr`) | — | 300 | 40000 | Wood | — | 100 | — |
| Building | Radar Dome (`dome`) | — | 1500 | 100000 | Wood | — | -40 | — |
| Building | Service Depot (`fix`) | — | 1200 | 80000 | Wood | — | -30 | — |
| Building | Tech Centre (`atek`) | — | 1500 | 60000 | Wood | — | -200 | — |
| Building | War Factory (`weap`) | — | 2000 | 150000 | Wood | — | -30 | — |
| Defense | Concrete Wall (`brik`) | — | 200 | 40000 | Concrete | — | — | — |
| Defense | DragonFire (`ezdragonfire`) | england | 1200 | 35000 | Heavy | — | -60 | EzDragonFire · 10c0 · 1×3000 / 9 |
| Defense | Pillbox (`pbox`) | — | 600 | 40000 | Heavy | — | -20 | — |
| Defense | Point Laser (`ezlaser`) | — | 900 | 30000 | Heavy | — | -40 | EzAntiDroneLaser · 8c0 · 1×2500 / 10 |
| Defense | SAM Site (`sam`) | — | 700 | 40000 | Heavy | — | -40 | Nike · 7c512 · 1×4500 / 15 |
| Defense | Sandbag Wall (`sbag`) | — | 30 | 15000 | Wood | — | — | — |
| Defense | Strategic Command (`ezhvcms`) | — | 2500 | 80000 | Wood | — | -120 | — |
| Defense | Turret (`gun`) | — | 800 | 40000 | Heavy | — | -40 | TurretGun · 6c512 · 1×6000 / 30 |
| Infantry | AT Team (`e3`) | — | 400 | 4500 | None | 54 | — | RedEye · 7c512 · 1×2400 / 50<br>EzATGM · 6c512 · 1×5000 / 65<br>RedEye · 7c512 · 1×2400 / 50<br>EzATGM · 6c512 · 1×5000 / 65 |
| Infantry | Assault squad (`e1`) | — | 150 | 5500 | None | 54 | — | EzRifleBurst · 5c0 · 3×800 / 28<br>Vulcan · 6c0 · 1×1000+1000+1000+1000+1000+1000 / 35 |
| Infantry | Engineer (`e6`) | — | 400 | 3500 | None | 63 | — | — |
| Infantry | Giant Ant (`ant`) | — | 300 | 75000 | None | 92 | — | mandible · 1c512 · 2×6000 / 10 |
| Infantry | Medic (`medi`) | — | 200 | 6000 | None | 49 | — | Heal · 4c0 · 1×-5000 / 80 |
| Infantry | Sniper (`ezsniper`) | — | 550 | 3000 | None | 54 | — | EzMarksman · 9c0 · 1×10500 / 100<br>EzMarksman · 9c0 · 1×10500 / 100 |
| Infantry | Tanya (`e7`) | — | 1800 | 10000 | None | 68 | — | Colt45 · 7c0 · 1×10000 / 7<br>Colt45 · 7c0 · 1×10000 / 7 |
| Infantry | Zombie (`zombie`) | — | 100 | 25000 | None | 39 | — | claw · 1c512 · 1×3000 / 30 |
| Ship | Cruiser (`ca`) | — | 2400 | 80000 | Heavy | 44 | — | 8Inch · 20c0 · 2×2500 / 250<br>8Inch · 20c0 · 2×2500 / 250 |
| Ship | Destroyer (`dd`) | — | 1000 | 40000 | Heavy | 92 | — | Stinger · 7c512 · 2×2500 / 60<br>DepthCharge · 5c0 · 1×6000 / 60<br>StingerAA · 7c512 · 2×1650 / 60 |
| Ship | Magura (`ezmagura`) | ukraine | 550 | 6500 | Light | 195 | — | EzMaguraCharge · 1c512 · 1×37500 / 20 |
| Ship | S-80 (`ezs80`) | spain | 1050 | 28000 | Light | 95 | — | TorpTube · 9c0 · 2×18000 / 100 |
| Ship | Sea drone (`ezsea`) | — | 450 | 5500 | Light | 175 | — | EzSeaCharge · 1c512 · 1×30000 / 20 |
| Ship | Submarine (`ss`) | — | 950 | 25000 | Light | 78 | — | TorpTube · 9c0 · 2×18000 / 100 |
| Ship | Transport (`lst`) | — | 500 | 40000 | Heavy | 115 | — | — |
| Vehicle | AHS Krab (`ezkrab`) | poland | 1100 | 20000 | Light | 75 | — | EzKrabShell · 11c0 · 2×19000 / 135 |
| Vehicle | Artillery (`arty`) | — | 850 | 10000 | Light | 72 | — | 155mm · 12c0 · 1×23000 / 85 |
| Vehicle | Battle Tank (`ezmbt`) | — | 1200 | 55000 | Heavy | 85 | — | EzSmoothbore · 5c768 · 1×6800 / 52 |
| Vehicle | Borsuk IFV (`ezborsuk`) | poland | 900 | 27500 | Light | 107 | — | EzAutocannon · 5c512 · 3×1750 / 36 |
| Vehicle | CAESAR (`ezcaesar`) | france | 1000 | 11500 | Light | 120 | — | EzCaesarShell · 14c0 · 1×23000 / 100 |
| Vehicle | CV90 (`ezcv90`) | sweden | 950 | 31500 | Light | 111 | — | EzCv90Gun · 6c0 · 3×1750 / 40 |
| Vehicle | Centauro II (`ezcentauro`) | italy | 900 | 42000 | Heavy | 128 | — | EzCentauroGun · 6c512 · 1×6800 / 65 |
| Vehicle | Challenger 3 (`ezchallenger`) | england | 1300 | 70000 | Heavy | 72 | — | EzSmoothbore · 5c768 · 1×6800 / 52 |
| Vehicle | FPV swarm truck (`ezfpvtruck`) | ukraine | 1650 | 14500 | Light | 118 | — | EzFpvLink · 9c0 · 4×effect / 320 |
| Vehicle | Infantry fighting vehicle (`ezifv`) | — | 900 | 30000 | Light | 112 | — | EzAutocannon · 5c512 · 3×1750 / 36 |
| Vehicle | Jammer Truck (`mrj`) | — | 900 | 22000 | Heavy | 68 | — | — |
| Vehicle | Lancet launcher (`ezlancet`) | russia | 1600 | 15500 | Light | 98 | — | EzLancetLink · 15c0 · 1×effect / 310 |
| Vehicle | Leopard 2A8 (`ezleopard`) | germany | 1350 | 56000 | Heavy | 90 | — | EzSmoothbore · 5c768 · 1×6800 / 52 |
| Vehicle | Mobile Construction Vehicle (`mcv`) | — | 2000 | 60000 | Light | 60 | — | — |
| Vehicle | Mobile Flak (`ftrk`) | — | 600 | 15000 | Light | 113 | — | FLAK-23-AA · 8c0 · 1×1200 / 10<br>FLAK-23-AG · 6c0 · 1×2000 / 10 |
| Vehicle | Ore Truck (`harv`) | — | 1100 | 60000 | Heavy | 72 | — | — |
| Vehicle | Pizarro IFV (`ezpizarro`) | spain | 1000 | 35000 | Light | 104 | — | EzAutocannon · 5c512 · 3×1750 / 36 |
| Vehicle | Rocket Battery (`ezhvmlrs`) | — | 1800 | 18000 | Light | 95 | — | EzhvRocketSalvo · 18c0 · 8×7000 / 300 |
| Vehicle | Skyranger (`ezskyranger`) | germany | 800 | 22000 | Light | 108 | — | EzSkyrangerGun · 9c0 · 1×1650 / 10<br>FLAK-23-AG · 6c0 · 1×2000 / 10 |
| Vehicle | Swarm carrier (`ezswarm`) | — | 1550 | 16500 | Light | 105 | — | EzSwarmLink · 11c0 · 3×effect / 320 |
| Vehicle | TOS-1A (`eztos`) | russia | 1900 | 35000 | Heavy | 70 | — | EzThermobaricSalvo · 11c0 · 10×5200 / 260 |
