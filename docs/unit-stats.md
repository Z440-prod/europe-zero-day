# Unit and structure reference

Regenerate with `python3 tools/duel-test.py --write-stats`. These are base values from the
active mod manifest and its pinned engine rules. Each row represents one queue entry
with hit points, including scenario-only unlocks. Scripted payloads, disabled legacy
units and research purchases are excluded.

Speed is the base movement value before the shared 155% pace modifier. Prices, armour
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
| Aircraft | Apache Longbow (`ezapache`) | england | 2500 | 25000 | Light | 160 | — | EzLongbowGun · 6c0 · 4×1750 / 30<br>EzLongbowMissile · 7c512 · 2×8000 / 36 |
| Aircraft | Attack Helicopter (`heli`) | — | 1600 | 12000 | Light | 165 | — | HellfireAA · 4c0 · 2×3000 / 30<br>HellfireAG · 5c0 · 2×6000 / 34 |
| Aircraft | Bayraktar TB2 (`eztb2`) | turkey | 1650 | 14000 | Light | 125 | — | EzPatrolMissile · 7c0 · 2×6000 / 48 |
| Aircraft | FPV Drone (`ezfpv`) | — | 300 | 2500 | Light | 180 | — | EzFpvCharge · 0c768 · 1×16000 / 20 |
| Aircraft | Gripen (`ezgripen`) | sweden | 1750 | 9500 | Light | 295 | — | EzhvAirMissile · 8c0 · 2×7000 / 25<br>EzhvStandoffMissile · 8c0 · 2×6000 / 40 |
| Aircraft | Heavy Chinook (`ezchinook`) | — | 1500 | 28000 | Light | 135 | — | — |
| Aircraft | Kizilelma (`ezkizilelma`) | turkey | 2600 | 17000 | Light | 240 | — | EzKizilelmaAir · 9c0 · 2×9000 / 25<br>EzKizilelmaGround · 8c0 · 2×7500 / 40 |
| Aircraft | Loiter Drone (`ezloiter`) | — | 700 | 5000 | Light | 120 | — | EzLoiterCharge · 0c768 · 1×26000 / 20 |
| Aircraft | MQ-9 Reaper (`ezreaper`) | usa | 1900 | 15000 | Light | 130 | — | EzReaperMissile · 7c0 · 2×6000 / 44 |
| Aircraft | Rafale (`ezrafale`) | france, eu | 2100 | 12500 | Light | 265 | — | EzhvAirMissile · 8c0 · 2×7000 / 25<br>EzhvStandoffMissile · 8c0 · 2×6000 / 40 |
| Aircraft | Scout Drone (`ezscout`) | — | 200 | 2000 | Light | 170 | — | — |
| Aircraft | Stealth Jet (`ezhvfighter`) | — | 1800 | 10500 | Light | 250 | — | EzhvAirMissile · 8c0 · 2×7000 / 25<br>EzhvStandoffMissile · 8c0 · 2×6000 / 40 |
| Aircraft | Strike UAV (`ezstrike`) | — | 1400 | 12000 | Light | 110 | — | HellfireAG · 5c0 · 2×6000 / 34 |
| Aircraft | Super Tucano (`eztucano`) | brazil | 1250 | 11000 | Light | 175 | — | EzTucanoGun · 6c0 · 2×1500 / 12<br>EzTucanoRocket · 6c0 · 2×6000 / 30 |
| Aircraft | T129 ATAK (`ezatak`) | turkey | 1800 | 14500 | Light | 172 | — | HellfireAA · 4c0 · 2×3000 / 30<br>HellfireAG · 5c0 · 2×6000 / 34 |
| Aircraft | Transport Helicopter (`tran`) | — | 900 | 16000 | Light | 155 | — | — |
| Building | Air Base (`afld`) | — | 500 | 100000 | Wood | — | -20 | — |
| Building | Barracks (`tent`) | — | 500 | 60000 | Wood | — | -20 | — |
| Building | British Tech Centre (`eztekengland`) | england | 1500 | 80000 | Wood | — | -200 | — |
| Building | Cyber Centre (`ezcycmd`) | — | 2000 | 80000 | Wood | — | -80 | — |
| Building | Drone Hub (`ezhub`) | — | 1000 | 70000 | Wood | — | -30 | — |
| Building | French Tech Centre (`eztekfrance`) | france | 1500 | 80000 | Wood | — | -200 | — |
| Building | German Tech Centre (`eztekgermany`) | germany | 1500 | 80000 | Wood | — | -200 | — |
| Building | Italian Tech Centre (`eztekitaly`) | italy | 1500 | 80000 | Wood | — | -200 | — |
| Building | Naval Yard (`syrd`) | — | 1000 | 100000 | Wood | — | -20 | — |
| Building | Nuclear Plant (`eznuclear`) | — | 1450 | 90000 | Wood | — | 600 | — |
| Building | Ore Refinery (`proc`) | — | 1400 | 90000 | Wood | — | -30 | — |
| Building | Polish Tech Centre (`eztekpoland`) | poland | 1500 | 80000 | Wood | — | -200 | — |
| Building | Power Plant (`powr`) | — | 300 | 40000 | Wood | — | 100 | — |
| Building | Radar Dome (`dome`) | — | 1500 | 100000 | Wood | — | -40 | — |
| Building | Russian Tech Centre (`eztekrussia`) | russia | 1500 | 80000 | Wood | — | -200 | — |
| Building | Service Depot (`fix`) | — | 1200 | 80000 | Wood | — | -30 | — |
| Building | Spanish Tech Centre (`eztekspain`) | spain | 1500 | 80000 | Wood | — | -200 | — |
| Building | Swedish Tech Centre (`ezteksweden`) | sweden | 1500 | 80000 | Wood | — | -200 | — |
| Building | Tech Centre (`atek`) | — | 1500 | 60000 | Wood | — | -200 | — |
| Building | Turkish Tech Centre (`eztekturkey`) | turkey | 1500 | 80000 | Wood | — | -200 | — |
| Building | Ukrainian Tech Centre (`eztekukraine`) | ukraine | 1500 | 80000 | Wood | — | -200 | — |
| Building | War Factory (`weap`) | — | 2000 | 150000 | Wood | — | -30 | — |
| Defense | 76 mm Rapid Gun (`ezrapid76`) | italy | 1600 | 60000 | Heavy | — | -60 | EzRapid76Ground · 8c0 · 1×5800 / 26<br>EzRapid76Air · 9c0 · 1×2200 / 26 |
| Defense | Concrete Wall (`brik`) | — | 200 | 40000 | Concrete | — | — | — |
| Defense | DragonFire (`ezdragonfire`) | england | 1200 | 35000 | Heavy | — | -60 | EzDragonFire · 10c0 · 1×3000 / 9 |
| Defense | FPV Drone Nest (`ezfpvnest`) | ukraine | 1800 | 60000 | Heavy | — | -50 | EzFpvLink · 9c0 · 5×effect / 290 |
| Defense | Fortress Gun (`ezfortgun`) | france | 1800 | 110000 | Heavy | — | -40 | EzFortressShell · 11c512 · 1×25000+750 / 95 |
| Defense | Hydrogen Bomb Silo (`ezhbomb`) | — | 6000 | 100000 | Wood | — | -300 | — |
| Defense | Korkut Turret (`ezkorkut`) | turkey | 1400 | 60000 | Heavy | — | -50 | EzKorkutAir · 9c512 · 1×1000+1500 / 13<br>EzKorkutGround · 7c0 · 3×1900 / 36 |
| Defense | Mortar Bunker (`ezmortarbunker`) | spain | 1300 | 90000 | Heavy | — | -20 | EzBunkerMortar · 10c0 · 3×5200 / 120 |
| Defense | Pantsir Turret (`ezpantsir`) | russia | 1600 | 60000 | Heavy | — | -70 | EzPantsirMissile · 11c0 · 2×5500 / 80<br>EzPantsirGun · 6c512 · 4×1750 / 30 |
| Defense | Pilica Battery (`ezpilica`) | poland | 1200 | 60000 | Heavy | — | -50 | EzPilicaGun · 8c512 · 2×450 / 14<br>EzPilicaMissile · 9c512 · 1×4000 / 110 |
| Defense | Pillbox (`pbox`) | — | 600 | 40000 | Heavy | — | -20 | — |
| Defense | Point Laser (`ezlaser`) | — | 900 | 30000 | Heavy | — | -40 | EzAntiDroneLaser · 8c0 · 1×2500 / 10 |
| Defense | RBS 15 Coastal Battery (`ezrbs15`) | sweden | 1900 | 60000 | Heavy | — | -70 | EzCoastMissile · 18c0 · 2×15000+14000 / 160 |
| Defense | Railgun Turret (`ezrailgun`) | germany | 1700 | 60000 | Heavy | — | -100 | EzRailTurretShot · 8c512 · 1×22000 / 75 |
| Defense | SAM Site (`sam`) | — | 700 | 40000 | Heavy | — | -40 | Nike · 7c512 · 1×2200 / 40 |
| Defense | Sandbag Wall (`sbag`) | — | 30 | 15000 | Wood | — | — | — |
| Defense | Sky Sabre Battery (`ezskysabre`) | england | 1600 | 60000 | Heavy | — | -80 | EzSkySabreMissile · 14c0 · 2×9000 / 110 |
| Defense | Strategic Command (`ezhvcms`) | — | 2500 | 80000 | Wood | — | -120 | — |
| Defense | Turret (`gun`) | — | 800 | 40000 | Heavy | — | -40 | TurretGun · 6c512 · 1×6000 / 30 |
| Infantry | AT Team (`e3`) | — | 400 | 4500 | None | 54 | — | RedEye · 7c512 · 1×2400 / 50<br>EzATGM · 6c512 · 1×5000 / 65<br>RedEye · 7c512 · 1×2400 / 50<br>EzATGM · 6c512 · 1×5000 / 65 |
| Infantry | Arctic Ranger (`ezranger`) | sweden | 600 | 4500 | None | 54 | — | EzRangerRifle · 9c512 · 1×12000 / 55<br>EzRangerRifle · 9c512 · 1×12000 / 55 |
| Infantry | Assault Squad (`e1`) | — | 150 | 5500 | None | 54 | — | EzRifleBurst · 5c0 · 3×800 / 28<br>Vulcan · 6c0 · 1×1000+1000+1000+1000+1000+1000 / 50 |
| Infantry | Bersagliere (`ezbersag`) | italy | 200 | 7500 | None | 98 | — | EzRifleBurst · 5c0 · 3×800 / 28<br>Vulcan · 6c0 · 1×1000+1000+1000+1000+1000+1000 / 50 |
| Infantry | Engineer (`e6`) | — | 400 | 3500 | None | 63 | — | — |
| Infantry | GROM Operator (`ezgrom`) | poland | 400 | 9000 | None | 60 | — | EzRifleBurst · 5c0 · 3×800 / 28<br>Vulcan · 6c0 · 1×1000+1000+1000+1000+1000+1000 / 50<br>EzGromMissile · 9c512 · 1×2600 / 80<br>EzGromMissile · 9c512 · 1×2600 / 80 |
| Infantry | Giant Ant (`ant`) | — | 300 | 75000 | None | 92 | — | mandible · 1c512 · 2×6000 / 10 |
| Infantry | Legionnaire (`ezlegion`) | france | 350 | 11000 | None | 54 | — | EzLegionRifle · 5c0 · 3×1250 / 28<br>Vulcan · 6c0 · 1×1000+1000+1000+1000+1000+1000 / 50 |
| Infantry | Maroon Beret (`ezberet`) | turkey | 700 | 13000 | None | 66 | — | EzSilencedSmg · 4c512 · 3×2600 / 28<br>Vulcan · 6c0 · 1×1000+1000+1000+1000+1000+1000 / 50 |
| Infantry | Medic (`medi`) | — | 200 | 6000 | None | 49 | — | Heal · 4c0 · 1×-5000 / 80 |
| Infantry | Mortar Team (`ezmortar`) | spain | 450 | 5000 | None | 46 | — | EzTeamMortar · 9c0 · 1×9000 / 80<br>EzTeamMortar · 9c0 · 1×9000 / 80 |
| Infantry | Panzergrenadier (`ezpzgren`) | germany | 400 | 10500 | None | 54 | — | EzPzRifle · 5c0 · 3×1200 / 28<br>Vulcan · 6c0 · 1×1000+1000+1000+1000+1000+1000 / 50<br>EzPanzerfaust · 5c0 · 1×2500 / 90<br>EzPanzerfaust · 5c0 · 1×2500 / 90 |
| Infantry | Royal Marine (`ezmarine`) | england | 450 | 11000 | None | 60 | — | EzMarineRifle · 5c0 · 3×1900 / 24<br>Vulcan · 6c0 · 1×1000+1000+1000+1000+1000+1000 / 50 |
| Infantry | Shmel Trooper (`ezflamer`) | russia | 400 | 6500 | None | 54 | — | EzShmelRocket · 5c512 · 1×15000 / 115<br>EzShmelRocket · 5c512 · 1×15000 / 115 |
| Infantry | Sniper (`ezsniper`) | — | 500 | 3000 | None | 54 | — | EzMarksman · 9c0 · 1×10500 / 55<br>EzMarksman · 9c0 · 1×10500 / 55 |
| Infantry | Stugna Team (`ezstugna`) | ukraine | 600 | 5500 | None | 44 | — | EzStugnaMissile · 9c0 · 1×14000 / 95<br>EzStugnaMissile · 9c0 · 1×14000 / 95<br>EzCrewRifle · 4c0 · 3×500 / 28 |
| Infantry | Zombie (`zombie`) | — | 100 | 25000 | None | 39 | — | claw · 1c512 · 1×3000 / 30 |
| Ship | Aegis Destroyer (`ezaegis`) | japan | 1500 | 65000 | Heavy | 88 | — | EzAegisMissile · 9c0 · 2×1400+1500 / 52<br>EzAegisDepthCharge · 6c0 · 1×14000 / 30<br>EzAegisInterceptor · 11c0 · 2×3000 / 45 |
| Ship | Cruiser (`ca`) | — | 2400 | 80000 | Heavy | 44 | — | 8Inch · 15c0 · 2×2500 / 250<br>8Inch · 15c0 · 2×2500 / 250 |
| Ship | Destroyer (`dd`) | — | 1000 | 45000 | Heavy | 92 | — | EzNavalMissile · 7c512 · 2×1800+700 / 60<br>DepthCharge · 6c0 · 1×14000 / 40<br>StingerAA · 7c512 · 2×1650 / 60 |
| Ship | Magura (`ezmagura`) | ukraine | 550 | 6500 | Light | 195 | — | EzMaguraCharge · 1c512 · 1×37500 / 20 |
| Ship | S-80 (`ezs80`) | spain | 1200 | 28000 | Light | 95 | — | TorpTube · 9c0 · 2×14000 / 130 |
| Ship | Sea Drone (`ezsea`) | — | 450 | 5500 | Light | 175 | — | EzSeaCharge · 1c512 · 1×30000 / 20 |
| Ship | Submarine (`ss`) | — | 1100 | 25000 | Light | 78 | — | TorpTube · 9c0 · 2×14000 / 130 |
| Ship | Transport (`lst`) | — | 500 | 40000 | Heavy | 115 | — | — |
| Vehicle | AHS Krab (`ezkrab`) | poland | 1100 | 20000 | Light | 75 | — | EzKrabShell · 11c0 · 2×16000+1500 / 120 |
| Vehicle | Abrams (`ezabrams`) | usa | 1300 | 63000 | Heavy | 83 | — | EzSmoothbore · 5c768 · 1×6800 / 52 |
| Vehicle | Ariete C2 (`ezariete`) | italy | 2600 | 103000 | Heavy | 85 | — | EzArieteGun · 5c768 · 1×10750 / 37<br>EzCoaxGun · 6c0 · 5×450 / 25 |
| Vehicle | Arjun (`ezarjun`) | india | 1250 | 63000 | Heavy | 72 | — | EzArjunGun · 5c768 · 1×6800 / 52 |
| Vehicle | Artillery (`arty`) | — | 850 | 10000 | Light | 72 | — | 155mm · 12c0 · 1×20000+750 / 85 |
| Vehicle | Battle Tank (`ezmbt`) | — | 1200 | 55000 | Heavy | 85 | — | EzSmoothbore · 5c768 · 1×6800 / 52 |
| Vehicle | Borsuk IFV (`ezborsuk`) | poland | 900 | 27500 | Light | 107 | — | EzAutocannon · 5c512 · 3×1750 / 36 |
| Vehicle | BrahMos Launcher (`ezbrahmos`) | india | 1900 | 20000 | Light | 88 | — | EzBrahmosMissile · 20c0 · 1×39000 / 340 |
| Vehicle | CAESAR (`ezcaesar`) | france | 950 | 12500 | Light | 120 | — | EzCaesarShell · 14c0 · 1×21000+1500 / 100 |
| Vehicle | CV90 (`ezcv90`) | sweden | 900 | 31500 | Light | 111 | — | EzCv90Gun · 6c0 · 3×1750 / 40 |
| Vehicle | Centauro II (`ezcentauro`) | italy | 900 | 42000 | Heavy | 128 | — | EzCentauroGun · 6c512 · 1×6800 / 65 |
| Vehicle | Challenger 3 (`ezchallenger`) | england | 1300 | 70000 | Heavy | 72 | — | EzSmoothbore · 5c768 · 1×6800 / 52 |
| Vehicle | FPV Swarm Truck (`ezfpvtruck`) | ukraine | 1450 | 14500 | Light | 118 | — | EzFpvLink · 9c0 · 5×effect / 290 |
| Vehicle | Flak Truck (`ftrk`) | — | 600 | 15000 | Light | 113 | — | FLAK-23-AA · 8c0 · 1×1050 / 14<br>FLAK-23-AG · 6c0 · 1×2000 / 10 |
| Vehicle | Guarani IFV (`ezguarani`) | brazil | 850 | 27000 | Light | 122 | — | EzAutocannon · 5c512 · 3×1750 / 36 |
| Vehicle | Infantry Fighting Vehicle (`ezifv`) | — | 900 | 30000 | Light | 112 | — | EzAutocannon · 5c512 · 3×1750 / 36 |
| Vehicle | Jammer Truck (`mrj`) | — | 900 | 22000 | Heavy | 68 | — | — |
| Vehicle | K2 Black Panther (`ezk2`) | poland | 2700 | 122000 | Heavy | 92 | — | EzK2Gun · 5c768 · 1×13500 / 42<br>EzCoaxGun · 6c0 · 5×450 / 25<br>EzK2AirShell · 8c0 · 2×4500 / 60 |
| Vehicle | KF51 Panther (`ezpanther`) | germany | 3000 | 120000 | Heavy | 82 | — | Ez130mm · 6c0 · 1×27000 / 78<br>EzCoaxGun · 6c0 · 5×450 / 25 |
| Vehicle | Lancet Launcher (`ezlancet`) | russia | 1400 | 15500 | Light | 98 | — | EzLancetLink · 15c0 · 1×effect / 290 |
| Vehicle | Leclerc XLR (`ezleclerc`) | france | 2600 | 111000 | Heavy | 122 | — | EzLeclercGun · 5c768 · 1×9200 / 30<br>EzCoaxGun · 6c0 · 5×450 / 25 |
| Vehicle | Leopard 2A8 (`ezleopard`) | germany, eu | 1350 | 56000 | Heavy | 90 | — | EzSmoothbore · 5c768 · 1×6800 / 52 |
| Vehicle | Leopard 2E (`ezleo2e`) | spain | 2700 | 126000 | Heavy | 88 | — | EzLongGun · 7c512 · 1×14000 / 46<br>EzCoaxGun · 6c0 · 5×450 / 25 |
| Vehicle | Mobile Construction Vehicle (`mcv`) | — | 2000 | 60000 | Light | 60 | — | — |
| Vehicle | Neptune Launcher (`ezneptune`) | ukraine | 2500 | 26000 | Light | 88 | — | EzNeptuneMissile · 22c0 · 1×62000+55000 / 330 |
| Vehicle | Ore Truck (`harv`) | — | 1100 | 60000 | Heavy | 72 | — | — |
| Vehicle | Pizarro IFV (`ezpizarro`) | spain | 1000 | 38000 | Light | 104 | — | EzAutocannon · 5c512 · 3×1750 / 36 |
| Vehicle | Rocket Battery (`ezhvmlrs`) | — | 1800 | 18000 | Light | 95 | — | EzhvRocketSalvo · 18c0 · 8×7000 / 300 |
| Vehicle | Skyranger (`ezskyranger`) | germany | 800 | 22000 | Light | 108 | — | EzSkyrangerGun · 9c0 · 1×1500 / 14<br>FLAK-23-AG · 6c0 · 1×2000 / 10 |
| Vehicle | Strv 122 (`ezstrv122`) | sweden | 2700 | 160000 | Heavy | 72 | — | EzStrvGun · 5c768 · 1×11500 / 50<br>EzCoaxGun · 6c0 · 5×450 / 25 |
| Vehicle | Swarm Carrier (`ezswarm`) | — | 1300 | 16500 | Light | 105 | — | EzSwarmLink · 11c0 · 4×effect / 290 |
| Vehicle | T-14 Armata (`ezarmata`) | russia | 2800 | 126000 | Heavy | 84 | — | EzArmataGun · 5c768 · 1×14000 / 44<br>EzCoaxGun · 6c0 · 5×450 / 25 |
| Vehicle | TOS-1A (`eztos`) | russia | 1750 | 35000 | Heavy | 70 | — | EzThermobaricSalvo · 11c0 · 10×6500 / 260 |
| Vehicle | Type 10 (`eztype10`) | japan | 1250 | 53000 | Heavy | 102 | — | EzSmoothbore · 5c768 · 1×6800 / 52 |
| Vehicle | Type 99A (`ez99a`) | china | 1100 | 46000 | Heavy | 88 | — | EzSmoothbore · 5c768 · 1×6800 / 52 |
| Vehicle | Wing Swarm Carrier (`ezwingswarm`) | china | 1500 | 18000 | Light | 95 | — | EzWingLink · 13c0 · 3×effect / 330 |
