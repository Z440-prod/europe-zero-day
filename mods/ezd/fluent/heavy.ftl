actor-ezhvmlrs =
    .name = Rocket Battery
    .description = Very long range rocket salvo. Firing reveals it.
      Strong vs Buildings, Infantry. Weak up close.
      Stopped by: fast raids, aircraft, drones, jammer truck.

actor-ezhvrail =
    .name = Railgun Tank
    .generic-name = Tank
    .description = Piercing shot that hits everything in a line.
      Strong vs Tanks, Vehicles. Weak vs Infantry, Buildings.
      Stopped by: rocket soldiers, aircraft, drones, artillery.

actor-ezhvgunship =
    .name = Gunship
    .description = Heavy helicopter with cannon and missiles.
      Weak vs Buildings. Stopped by: flak, SAM, interceptor drones, fighters.

actor-ezhvfighter =
    .name = Stealth Jet
    .description = Fast hidden jet for air combat and light strikes. Unseen until it fires.
      Stopped by: SAM, scout drones, anti-air once it is detected.

actor-ezhvbomber =
    .name = Stealth Bomber

actor-ezhvcruise =
    .name = Cruise Missile

actor-ezhvsam =
    .name = Long-Range SAM
    .description = Shoots aircraft and cruise missiles far away and detects stealth.
      Cannot hit close targets or the ground. Needs power.
      Stopped by: ground units, rocket artillery, jammer truck, power cuts.

actor-ezhvcms =
    .name = Strategic Command
    .description = Your one strategic weapon: a salvo of three cruise missiles, or a
      hypersonic strike when the tech level is unrestricted. The enemy is warned.
      Stopped by: destroying it, power cuts, anti-air (cruise missiles only).
    .power-name = Cruise Salvo
    .power-description = Three missiles fly in from the map edge. Anti-air can shoot them down.

actor-ezhvhsm =
    .name = Hypersonic Missile Site
    .description = One devastating warhead that cannot be shot down. The enemy is warned.
      Stopped by: destroying the site, power cuts, moving units away.
    .power-name = Hypersonic Strike
    .power-description = Destroys a small area after a short warning.

actor-ezhvbmb =
    .name = Bomber Command
    .description = Calls a stealth bomber raid. The enemy is warned.
      Stopped by: SAM, detected anti-air, destroying the command, power cuts.
    .power-name = Stealth Bomber Raid
    .power-description = A hidden bomber drops a line of heavy bombs.

notification-ezhv-mlrs-detected = Enemy rocket artillery detected.
notification-ezhv-cruise-incoming = Cruise missiles incoming.
notification-ezhv-hypersonic-incoming = Hypersonic missile incoming.
notification-ezhv-bomber-incoming = Enemy bomber raid incoming.
