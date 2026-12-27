actor-ezcydc =
    .name = Data Centre
    .description = Links nearby buildings and generates bandwidth.
      Linked buildings work faster: factories build and defences reload quicker.
      Power it down or sell it to cut a worm off.

actor-ezcycmd =
    .name = Cyber Centre
    .description = The only cyber building. Links buildings within ten cells, which then
      work faster, and generates bandwidth for Grid Attack, Ransomware and Drone Takeover.
      Unlocks the Cyber Shield in the Defence tab. One per commander.
      Each attack raises the trace meter; when full, the enemy sees this building.

actor-ezcyfw =
    .name = Cyber Shield
    .description = All cyber defences in one. Shortens grid attacks and ransomware, stops
      blackouts, drone takeovers and GPS spoofing, and traces the first attack
      each enemy aims at your Cyber Centre.
      Lost with the Cyber Centre and off while it has low power.

actor-ezcybak =
    .name = Cyber Upgrade: Offline Backups
    .description = Locked buildings restore themselves quickly after ransomware.

actor-ezcyair =
    .name = Cyber Upgrade: Air-Gap
    .description = Grid hacks cannot black out your power plants.

actor-ezcyenc =
    .name = Cyber Upgrade: Encrypted Uplink
    .description = Your drones cannot be hijacked.

actor-ezcyins =
    .name = Cyber Upgrade: Inertial Guidance
    .description = Your missiles and drones ignore GPS spoofing.

actor-ezcyhoney =
    .name = Cyber Upgrade: Honeypot
    .description = The first attack each enemy aims at one of your Data Centres hits a decoy and traces them.
      A Data Centre they have scouted does not fool them.

actor-ezcy-grid =
    .name = Grid Attack
    .description = Shuts down the enemy's radar, pauses their support powers and blacks
      out their power plants.
      Counter: Cyber Shield keeps the lights on and shortens the rest.

actor-ezcy-ransom =
    .name = Ransomware
    .description = Locks one enemy building and slows every building on their network.
      Counter: Cyber Shield, or an engineer next to a building to clear it.

actor-ezcy-takeover =
    .name = Drone Takeover
    .description = Steals enemy drones in an area and spoofs the GPS of everything else
      there, so their missiles and shells go astray.
      Counter: Cyber Shield.

actor-ezcy-lockdown =
    .name = Network Lockdown
    .description = Ends all attacks against you and blocks new ones for a short time.

notification-cyber-traced = Trace complete: your Cyber Centre has been located.
notification-cyber-attacker-found = Attack traced: enemy Cyber Centre revealed.
notification-cyber-attacked = Cyber attack detected.
notification-cyber-blocked = Attack blocked by the enemy.
notification-cyber-no-target = No valid target.
