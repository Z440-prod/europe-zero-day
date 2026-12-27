actor-eznuclear =
    .name = Nuclear Plant
    .description = Generates 600 power.
      The plant explodes on destruction. Keep five cells clear.

actor-ezfusion =
    .name = Fusion Plant
    .description = Generates 1,500 power without a meltdown.
      One per commander. Cannot be captured.
      A single grid hack can shut down the entire plant.

actor-ezfinance =
    .name = Financial Centre
    .description = Pays $40 every two seconds while powered.
      Limit two. Cannot be captured. Ransomware stops payments.

actor-ezautoharv =
    .name = Automated Harvester
    .description = Seeks distant ore and gems automatically.
      Carries 28 loads, gathers faster and has lighter armour.
      Escort it when nearby ore runs out.

actor-ezrefining =
    .name = Ore Reprocessing
    .description = All refineries pay 20% more for ore and gems.
      Permanent research.

actor-ezcomposite =
    .name = Composite Plating
    .description = Ground vehicles take 10% less damage.
      Permanent research.

actor-ezoptics =
    .name = Thermal Optics
    .description = Infantry see 20% farther.
      Permanent research.

actor-ezarmour =
    .name = Armour Doctrine
    .description = Ground vehicles reload 12% faster and take 10% less damage.
      Choose one doctrine for this match.

actor-ezair =
    .name = Air and Drone Doctrine
    .description = Aircraft and drones take 20% less time to build.
      Choose one doctrine for this match.

actor-ezcyber =
    .name = Cyber Doctrine
    .description = Your Cyber Centre generates one extra bandwidth per second.
      Choose one doctrine for this match.

actor-ezscan =
    .name = Recon Sweep
    .description = Reveal the target area for 12 seconds.
      Rank 1. Costs one shared support credit.

actor-ezprecision =
    .name = Precision Strike
    .description = Fire one cruise missile at the target.
      Air defences can intercept it.
      Rank 2. Becomes the Gun Run at rank 3. Costs one support credit.

actor-ezgunrun =
    .name = Gun Run
    .description = Send a gunship on a single cannon pass.
      Best against infantry away from flak.
      Rank 3. Becomes the Elite Drop at rank 5. Costs one support credit.

actor-ezelite =
    .name = Elite Drop
    .description = Drop four veterans, a sniper and a medic.
      Choose an open landing zone away from air defences.
      Rank 5. Costs one shared support credit.

label-ez-commander = Rank { $rank }   Credits { $credits }   Next in { $xp } XP
notification-ez-credit = Support credit earned. Select a radar station to check your rank and credits.
notification-ez-doctrine = Rank 2 reached. Choose a free doctrine in the Defence tab.
notification-ez-scan = Enemy recon sweep active. Move exposed units.
notification-ez-precision = Enemy precision missile inbound. Move or intercept.
notification-ez-gunrun = Enemy gunship approaching. Seek anti-air cover.
notification-ez-elite = Enemy paratroopers approaching. Protect your landing zones.
