using System;
using System.Collections.Generic;
using System.Linq;
using OpenRA.Graphics;
using OpenRA.Mods.Common.Traits;
using OpenRA.Mods.Common.Traits.Radar;
using OpenRA.Mods.Common.Traits.Render;
using OpenRA.Mods.Ezd.Cyber;
using OpenRA.Primitives;
using OpenRA.Traits;

namespace OpenRA.Mods.Ezd.Traits
{
	[TraitLocation(SystemActors.World)]
	[Desc("Plays the scan, strikes, national powers and economy and prints PASS or FAIL.",
		"Only for the test map of tools/power-test.py.")]
	public class PowerTestInfo : TraitInfo
	{
		public override object Create(ActorInitializer init) { return new PowerTest(); }
	}

	public class PowerTest : IWorldLoaded, ITick
	{
		IEnumerator<int> script;
		WorldRenderer worldRenderer;
		World world;
		Player hero, foe;
		int wait = 5;
		string section = "start";

		void IWorldLoaded.WorldLoaded(World w, WorldRenderer wr)
		{
			world = w;
			worldRenderer = wr;
		}

		void ITick.Tick(Actor self)
		{
			if (--wait > 0)
				return;

			script ??= Script().GetEnumerator();
			try
			{
				if (script.MoveNext())
				{
					wait = script.Current;
					return;
				}
			}
			catch (Exception e)
			{
				Console.WriteLine($"HARNESS POWER FAIL script threw in {section}: {e.GetType().Name}: {e.Message} {e.StackTrace}");
			}

			Console.WriteLine("HARNESS POWER done");
			Game.Exit();
			wait = int.MaxValue;
		}

		void Check(string name, bool passed, object detail = null)
		{
			Console.WriteLine($"HARNESS POWER {(passed ? "PASS" : "FAIL")} {section}: {name} ({detail})");
		}

		void Section(string name)
		{
			section = name;
			Console.WriteLine($"HARNESS POWER note: {name} at tick {world.WorldTick}");
		}

		Actor Named(string name) { return world.WorldActor.Trait<SpawnMapActors>().Actors[name]; }
		Player Country(string name) { return world.Players.First(p => p.InternalName == name); }

		Actor Spawn(string type, Player owner, int x, int y)
		{
			return world.CreateActor(type, new TypeDictionary { new LocationInit(new CPos(x, y)), new OwnerInit(owner) });
		}

		IEnumerable<Actor> Owned(Player p, string type) =>
			world.Actors.Where(a => a.Owner == p && a.IsInWorld && !a.IsDead && a.Info.Name == type);

		static int HP(Actor a) { return a.IsDead ? 0 : a.Trait<IHealth>().HP; }
		static SupportPowerManager Powers(Player p) { return p.PlayerActor.Trait<SupportPowerManager>(); }
		static SupportPowerInstance Power(Player p, string key)
		{
			return Powers(p).Powers.TryGetValue(key, out var power) ? power : null;
		}

		static bool Ready(Player p, string key) { return Power(p, key)?.Ready == true; }
		static bool Offered(Player p, string key) { return Power(p, key) != null && !Power(p, key).Disabled; }

		static ProductionQueue Queue(Player p, string type) =>
			p.PlayerActor.TraitsImplementing<ProductionQueue>().First(q => q.Info.Type == type);

		static bool Buildable(Player p, string queue, string item) => Queue(p, queue).BuildableItems().Any(a => a.Name == item);

		int BuildTime(Player p, string queue, string item)
		{
			var info = world.Map.Rules.Actors[item];
			return Queue(p, queue).GetBuildTime(info, info.TraitInfo<BuildableInfo>());
		}

		static IEnumerable<int> Until(Func<bool> done, int limit)
		{
			for (var i = 0; i < limit && !done(); i += 5)
				yield return 5;
		}

		/// <summary>Clicks the sidebar icon and then the map, through the power's own order generator.</summary>
		IEnumerable<int> Use(Player p, string key, CPos cell)
		{
			foreach (var t in Until(() => Ready(p, key), 600))
				yield return t;

			if (!Ready(p, key))
			{
				Console.WriteLine($"HARNESS POWER note: {p.InternalName} {key} never became ready");
				yield break;
			}

			// Input handling runs outside the synced simulation, as it does for a real click.
			Unsynced(() => Click(p, key, cell));
			yield return 10;
		}

		void Unsynced(Action input)
		{
			Game.RunAfterTick(() => Sync.RunUnsynced(true, world, () =>
			{
				input();
				return 0;
			}));
		}

		void Click(Player p, string key, CPos cell)
		{
			var before = world.OrderGenerator;
			Power(p, key).Target();
			var generator = world.OrderGenerator;
			if (generator == before)
				return;

			var screen = worldRenderer.Viewport.WorldToViewPx(worldRenderer.ScreenPxPosition(world.Map.CenterOfCell(cell)));
			foreach (var e in new[] { MouseInputEvent.Down, MouseInputEvent.Up })
			{
				var input = new MouseInput(e, MouseButton.Left, screen, int2.Zero, Modifiers.None, 1);
				foreach (var order in generator.Order(world, cell, screen, input).ToArray())
					world.IssueOrder(order);
			}

			world.CancelInputMode();
		}

		IEnumerable<int> Script()
		{
			hero = world.Players.First(p => p == world.LocalPlayer);
			foe = Country("Foe");
			foreach (var p in world.Players)
				p.Shroud.ExploreAll();

			hero.PlayerActor.Trait<PlayerResources>().GiveCash(200000);
			yield return 20;

			foreach (var t in Strikes())
				yield return t;
			foreach (var t in Economy())
				yield return t;
			foreach (var t in Plants())
				yield return t;
			foreach (var t in National())
				yield return t;
			foreach (var t in WorldPowers())
				yield return t;
		}

		// --- The recon sweep and the tech centre's three strikes ---
		static readonly string[] StrikePowers = { "EzPrecision", "EzGunrun", "EzElite" };

		IEnumerable<int> Strikes()
		{
			Section("strikes");
			Check("a radar station and a tech centre offer everything", Offered(hero, "EzScan") && StrikePowers.All(k => Offered(hero, k)));

			var atekAt = Named("h_atek").Location;
			Named("h_atek").Dispose();
			yield return 20;
			Check("without a tech centre only the scan is left", Offered(hero, "EzScan") && !StrikePowers.Any(k => Offered(hero, k)));
			Spawn("atek", hero, atekAt.X, atekAt.Y);
			yield return 20;
			Check("a new tech centre restores the strikes", StrikePowers.All(k => Offered(hero, k)));

			var domeAt = Named("h_dome").Location;
			Named("h_dome").Dispose();
			yield return 20;
			Check("without radar nothing is ready", !Ready(hero, "EzScan") && !StrikePowers.Any(k => Ready(hero, k)));
			var dome = Spawn("dome", hero, domeAt.X, domeAt.Y);
			foreach (var t in Until(() => Ready(hero, "EzScan"), 300))
				yield return t;
			Check("a new radar restores them", Ready(hero, "EzScan"));
			world.IssueOrder(new Order("PowerDown", dome, false));
			yield return 20;
			Check("a powered down radar stops the powers", !Ready(hero, "EzScan"));
			world.IssueOrder(new Order("PowerDown", dome, false));

			// Recon sweep
			var scanAt = new CPos(140, 70);
			var hidden = hero.Shroud.IsVisible(scanAt);
			foreach (var t in Use(hero, "EzScan", scanAt))
				yield return t;
			Check("the scan reveals the area", !hidden && hero.Shroud.IsVisible(scanAt) && hero.Shroud.IsVisible(scanAt + new CVec(8, 0)));
			yield return 320;
			Check("the scan ends", !hero.Shroud.IsVisible(scanAt));
			Check("it recharges by itself", Ready(hero, "EzScan"));

			// Precision strike
			var block = Spawn("powr", foe, 90, 70);
			var full = HP(block);
			foreach (var t in Use(hero, "EzPrecision", block.Location))
				yield return t;
			foreach (var t in Until(() => HP(block) < full, 900))
				yield return t;
			Check("precision strike damages the building", HP(block) < full, $"{full} -> {HP(block)}");
			block.Dispose();

			// Gun run
			var squad = Enumerable.Range(0, 9).Select(i => Spawn("e1", foe, 88 + i % 3, 80 + i / 3)).ToList();
			yield return 5;
			var health = squad.Sum(HP);
			foreach (var t in Use(hero, "EzGunrun", new CPos(89, 81)))
				yield return t;
			foreach (var t in Until(() => squad.Sum(HP) < health, 1500))
				yield return t;
			yield return 100;
			Check("gun run hits the infantry", squad.Sum(HP) < health, $"{health} -> {squad.Sum(HP)}, {squad.Count(a => a.IsDead)} of 9 killed");
			foreach (var a in squad.Where(a => !a.IsDead))
				a.Dispose();

			// Elite drop
			var drop = new CPos(60, 90);
			var had = Infantry(hero, drop).Length;
			foreach (var t in Use(hero, "EzElite", drop))
				yield return t;
			foreach (var t in Until(() => Infantry(hero, drop).Length >= had + 4, 1200))
				yield return t;
			var landed = Infantry(hero, drop);
			Check("elite drop lands four soldiers", landed.Length == had + 4, string.Join(" ", landed.Select(a => a.Info.Name)));
			var veterans = landed.Where(a => a.Info.Name is "e1r1" or "e3r1").ToArray();
			Check("three of them are veterans", veterans.Length == 3 && veterans.All(a => a.Trait<GainsExperience>().Level >= 1),
				string.Join(" ", veterans.Select(a => a.Info.Name + ":" + a.Trait<GainsExperience>().Level)));

			foreach (var t in Until(() => StrikePowers.All(k => Ready(hero, k)), 300))
				yield return t;
			Check("every strike recharges by itself", StrikePowers.All(k => Ready(hero, k)),
				string.Join(" ", StrikePowers.Where(k => !Ready(hero, k))));
		}

		Actor[] Infantry(Player p, CPos at) => world.FindActorsInCircle(world.Map.CenterOfCell(at), WDist.FromCells(9))
			.Where(a => a.Owner == p && !a.IsDead && a.Info.HasTraitInfo<WithInfantryBodyInfo>()).ToArray();

		// --- Refinery storage, the air base and the naval yard ---
		IEnumerable<int> Economy()
		{
			Section("base");
			var resources = hero.PlayerActor.Trait<PlayerResources>();
			var storage = resources.ResourceCapacity;
			var proc = Spawn("proc", hero, 4, 100);
			yield return 10;
			Check("a refinery stores $5000", resources.ResourceCapacity - storage == 5000, resources.ResourceCapacity - storage);
			proc.Dispose();
			foreach (var harvester in Owned(hero, "harv").ToArray())
				harvester.Dispose();

			var retired = new[] { "ezfinance", "ezfusion", "apwr", "silo", "stek", "spen", "hpad", "ezcydc" };
			var listed = retired.Where(i => Buildable(hero, "Building", i)).ToArray();
			Check("the retired buildings are not offered", listed.Length == 0, string.Join(" ", listed));
			var defences = new[] { "hbox", "agun", "fenc", "ezhvsam", "eznet", "mslo", "ezhvhsm", "ezhvbmb", "ezrefining", "ezcomposite", "ezoptics" }
				.Where(i => Buildable(hero, "Defense", i)).ToArray();
			Check("nor the retired defences and research", defences.Length == 0, string.Join(" ", defences));

			Check("the air base builds jets and helicopters",
				Buildable(hero, "Aircraft", "tran") && Buildable(hero, "Aircraft", "heli") && Buildable(hero, "Aircraft", "ezrafale"));
			var had = Owned(hero, "tran").Count();
			world.IssueOrder(Order.StartProduction(hero.PlayerActor, "tran", 1));
			foreach (var t in Until(() => Owned(hero, "tran").Count() > had, 1500))
				yield return t;
			Check("a helicopter leaves the air base", Owned(hero, "tran").Count() == had + 1);

			// An empty helicopter flies home and rearms there.
			var heli = Spawn("heli", hero, 40, 100);
			yield return 5;
			var ammo = heli.Trait<AmmoPool>();
			while (ammo.TakeAmmo(heli, 1)) { }
			world.IssueOrder(new Order("ReturnToBase", heli, false));
			foreach (var t in Until(() => ammo.HasFullAmmo, 1500))
				yield return t;
			Check("and a helicopter rearms at it", ammo.HasFullAmmo, $"{ammo.CurrentAmmoCount}/{ammo.Info.Ammo} at {heli.Location}");
			heli.Dispose();

			var yard = Spawn("syrd", hero, 120, 40);
			yield return 10;
			Check("the naval yard offers ships and submarines",
				Buildable(hero, "Ship", "dd") && Buildable(hero, "Ship", "ss") && Buildable(hero, "Ship", "ezsea"),
				string.Join(" ", Queue(hero, "Ship").BuildableItems().Select(a => a.Name)));
			yard.Dispose();
		}

		// --- Nuclear and fusion plants ---
		IEnumerable<int> Plants()
		{
			Section("nuclear");
			Check("nuclear plant is in the building tab", Buildable(hero, "Building", "eznuclear"));
			var power = hero.PlayerActor.Trait<PowerManager>();
			var baseline = power.PowerProvided;
			var plant = Spawn("eznuclear", hero, 40, 70);
			yield return 60;
			Check("it gives 600 power", power.PowerProvided - baseline == 600, power.PowerProvided - baseline);
			var healthy = HP(plant);
			Check("it has no overcharge", !plant.Info.HasTraitInfo<GrantConditionOnDeployInfo>());
			var now = HP(plant);
			yield return 100;
			Check("and stays healthy", HP(plant) == now, now - HP(plant));

			var own = Spawn("powr", hero, 44, 70);
			var enemy = Spawn("powr", foe, 36, 70);
			var clear = Spawn("powr", foe, 50, 70);
			yield return 10;
			plant.Kill(plant);
			yield return 10;
			Check("a destroyed plant damages both armies", HP(own) < own.Trait<IHealth>().MaxHP && HP(enemy) < enemy.Trait<IHealth>().MaxHP,
				$"own {Percent(own)}% enemy {Percent(enemy)}%");
			Check("and nothing beyond five cells", Percent(clear) == 100, $"{Percent(clear)}%");
			own.Dispose();
			enemy.Dispose();
			clear.Dispose();
		}

		static int Percent(Actor a) => a.IsDead ? 0 : (int)(100L * HP(a) / a.Trait<IHealth>().MaxHP);

		// --- National powers ---
		static readonly Dictionary<string, string> Signature = new()
		{
			{ "england", "EzStormShadow" }, { "france", "EzFrenchCruise" }, { "germany", "EzSurge" }, { "italy", "EzLanding" },
			{ "spain", "EzAirlift" }, { "poland", "EzMobilise" }, { "ukraine", "EzRaid" }, { "russia", "EzBlackout" },
			{ "turkey", "EzPatrol" }, { "sweden", "CyberLockdown" }, { "usa", "EzBomber" }, { "china", "EzBallistic" },
			{ "eu", "EzSurge" }, { "india", "EzAirdrop" }, { "japan", "EzShield" }, { "brazil", "EzAmbush" }
		};

		IEnumerable<int> National()
		{
			Section("national");
			foreach (var pair in Signature)
			{
				var p = Country(pair.Key);
				var others = Signature.Values.Where(v => v != pair.Value && Offered(p, v)).ToArray();
				Check($"{pair.Key} is offered {pair.Value} and no other signature power", Offered(p, pair.Value) && others.Length == 0,
					string.Join(" ", others));
			}

			// Strategic Command: one slot, the hypersonic strike at the unrestricted tech level.
			Section("strategic");
			var command = Spawn("ezhvcms", hero, 40, 90);
			yield return 10;
			Check("one strategic strike is offered", Offered(hero, "EzhvHypersonicStrike") && !Offered(hero, "EzhvCruiseStrike"));
			command.Dispose();

			// Missiles: two for England, one for France, seven drones for Ukraine.
			foreach (var strike in new[]
			{
				(Country: "england", Type: "ezhvcruise", Count: 2), (Country: "france", Type: "ezprecisionmissile", Count: 1),
				(Country: "ukraine", Type: "ezraid", Count: 7), (Country: "usa", Type: "ezb2", Count: 1)
			})
			{
				Section(strike.Country);
				var p = Country(strike.Country);
				var targets = Enumerable.Range(0, 3).Select(i => Spawn("fact", foe, 84 + 4 * i, 70)).ToList();
				yield return 10;
				var full = targets.Sum(HP);
				foreach (var t in Use(p, Signature[strike.Country], new CPos(89, 71)))
					yield return t;
				var flying = Owned(p, strike.Type).Count();
				Check($"launches {strike.Count} {strike.Type}", flying == strike.Count, flying);
				foreach (var t in Until(() => !Owned(p, strike.Type).Any(), 1500))
					yield return t;
				yield return 20;
				Check("damages the target", targets.Sum(HP) < full, $"{full} -> {targets.Sum(HP)}");
				foreach (var a in targets.Where(a => !a.IsDead))
					a.Dispose();
			}

			// Germany
			Section("germany");
			var germany = Country("germany");
			var items = new[] { (Queue: "Vehicle", Item: "ezmbt"), (Queue: "Infantry", Item: "e1"), (Queue: "Aircraft", Item: "tran") };
			var normal = items.Select(i => BuildTime(germany, i.Queue, i.Item)).ToArray();
			foreach (var t in Use(germany, "EzSurge", new CPos(60, 25)))
				yield return t;
			var surged = items.Select(i => BuildTime(germany, i.Queue, i.Item)).ToArray();
			Check("surge builds vehicles, soldiers and aircraft in 65% of the time",
				Enumerable.Range(0, 3).All(i => Math.Abs(surged[i] - normal[i] * 65 / 100) <= 1),
				string.Join(" ", Enumerable.Range(0, 3).Select(i => $"{items[i].Item} {normal[i]}->{surged[i]}")));
			yield return 1150;
			Check("the surge ends", BuildTime(germany, "Vehicle", "ezmbt") == normal[0], BuildTime(germany, "Vehicle", "ezmbt"));

			// Italy and Poland: a loaded transport leaves the factory.
			foreach (var convoy in new[] { (Country: "italy", Type: "ezlanding", Load: 5), (Country: "poland", Type: "ezmobilise", Load: 6) })
			{
				Section(convoy.Country);
				var p = Country(convoy.Country);
				foreach (var t in Use(p, Signature[convoy.Country], new CPos(1, 1)))
					yield return t;
				yield return 100;
				var transport = Owned(p, convoy.Type).FirstOrDefault();
				Check($"delivers {convoy.Type} with {convoy.Load} soldiers",
					transport != null && transport.Trait<Cargo>().PassengerCount == convoy.Load,
					transport == null ? "nothing produced" : transport.Trait<Cargo>().PassengerCount.ToString());
				if (transport == null)
					continue;

				// The landing craft sails to the near shore; the carrier drives off its ramp.
				var goal = convoy.Country == "italy" ? new CPos(transport.Location.X + 3, 15) : transport.Location + new CVec(0, 6);
				var from = transport.Location;
				world.IssueOrder(new Order("Move", transport, Target.FromCell(world, goal), false));
				yield return 150;
				Check("which can be driven away", transport.Location != from, $"{from} -> {transport.Location}");
				world.IssueOrder(new Order("Unload", transport, false));
				yield return 250;
				Check("and unloads them", transport.Trait<Cargo>().PassengerCount == 0, $"{transport.Trait<Cargo>().PassengerCount} aboard at {transport.Location}");
			}

			// Spain
			Section("spain");
			var spain = Country("spain");
			var dz = new CPos(60, 70);
			foreach (var t in Use(spain, "EzAirlift", dz))
				yield return t;
			foreach (var t in Until(() => Infantry(spain, dz).Length >= 6, 1500))
				yield return t;
			var troops = Infantry(spain, dz);
			Check("airlift drops six soldiers at the target", troops.Length == 6, string.Join(" ", troops.Select(a => a.Info.Name)));

			// Turkey
			Section("turkey");
			var turkey = Country("turkey");
			var watched = new CPos(130, 70);
			turkey.Shroud.ExploreAll();
			var seen = turkey.Shroud.IsVisible(watched);
			foreach (var t in Use(turkey, "EzPatrol", watched))
				yield return t;
			yield return 20;
			var scout = Owned(turkey, "ezpatrol").FirstOrDefault();
			Check("patrol drone reveals the area", !seen && scout != null && turkey.Shroud.IsVisible(watched));
			yield return 100;
			Check("it takes move orders", scout != null && MoveOrder(scout, watched + new CVec(10, 0)));
			yield return 150;
			Check("and flies there", scout != null && !scout.IsDead && scout.Location != watched, scout?.Location);
			yield return 900;
			Check("its battery runs out", scout != null && scout.IsDead);

			// Russia
			Section("russia");
			var russia = Country("russia");
			var radar = Spawn("dome", foe, 84, 90);
			Spawn("apwr", foe, 80, 90);
			Spawn("apwr", foe, 76, 90);
			var turret = Spawn("gun", foe, 88, 90);
			var drone = Spawn("ezscout", foe, 87, 92);
			yield return 20;
			var up = !radar.Trait<ProvidesRadar>().IsTraitDisabled;
			var reload = Reload(turret);
			var speed = drone.Trait<Aircraft>().MovementSpeed;
			foreach (var t in Use(russia, "EzBlackout", new CPos(86, 91)))
				yield return t;
			yield return 10;
			Check("blackout jams the radar", up && radar.Trait<ProvidesRadar>().IsTraitDisabled);
			Check("slows defences to 250% reload", Reload(turret) == reload * 250 / 100, $"{reload} -> {Reload(turret)}");
			Check("and drones to 40% speed", drone.Trait<Aircraft>().MovementSpeed == speed * 40 / 100, $"{speed} -> {drone.Trait<Aircraft>().MovementSpeed}");
			yield return 320;
			Check("it ends", !radar.Trait<ProvidesRadar>().IsTraitDisabled && Reload(turret) == reload && drone.Trait<Aircraft>().MovementSpeed == speed);

			// Sweden
			Section("sweden");
			var sweden = Country("sweden");
			sweden.PlayerActor.Trait<CyberState>().Bandwidth = 200;
			foreach (var t in Use(sweden, "CyberLockdown", new CPos(1, 1)))
				yield return t;
			Check("lockdown starts", sweden.PlayerActor.Trait<CyberState>().LockdownTicks > 0, sweden.PlayerActor.Trait<CyberState>().LockdownTicks);
		}

		int Cost(Player p, string queue, string item)
		{
			return Queue(p, queue).GetProductionCost(world.Map.Rules.Actors[item]);
		}

		// --- The powers of the world map ---
		IEnumerable<int> WorldPowers()
		{
			Section("world");
			var england = Country("england");
			var own = new Dictionary<string, string[]>
			{
				{ "usa", new[] { "ezabrams", "ezreaper" } }, { "china", new[] { "ez99a", "ezwingswarm" } },
				{ "eu", new[] { "ezleopard", "ezrafale" } }, { "india", new[] { "ezarjun", "ezbrahmos" } },
				{ "japan", new[] { "eztype10", "ezaegis" } }, { "brazil", new[] { "ezguarani", "eztucano" } },
				{ "germany", new[] { "ezleopard" } }, { "france", new[] { "ezrafale" } }
			};
			var all = own.Values.SelectMany(u => u).Distinct().ToArray();
			var types = new[] { "Vehicle", "Aircraft", "Ship" };
			var tech = new Dictionary<string, Actor[]>();
			var column = 0;
			foreach (var country in own.Keys)
			{
				var p = Country(country);
				var x = 130 + 14 * (column % 4);
				var y = 30 + 14 * (column++ / 4);
				tech[country] = new[] { "weap", "fix", "atek", "afld", "ezhub", "syrd" }
					.Select((b, i) => Spawn(b, p, x + 4 * (i % 3), y + 5 * (i / 3))).ToArray();
			}

			yield return 20;
			foreach (var pair in own)
			{
				var p = Country(pair.Key);
				var offered = types.SelectMany(t => Queue(p, t).BuildableItems()).Select(a => a.Name).Intersect(all).OrderBy(n => n).ToArray();
				Check($"{pair.Key} builds its own units and no other world unit",
					offered.SequenceEqual(pair.Value.OrderBy(n => n)), string.Join(" ", offered));
			}

			Check("China builds buildings in 80% of the time",
				Math.Abs(BuildTime(Country("china"), "Building", "powr") - BuildTime(england, "Building", "powr") * 80 / 100) <= 1);
			Check("India pays 90% for infantry", Cost(Country("india"), "Infantry", "e3") == Cost(england, "Infantry", "e3") * 90 / 100,
				Cost(Country("india"), "Infantry", "e3"));
			var refinery = Spawn("proc", Country("eu"), 150, 100);
			var plain = Spawn("proc", england, 156, 100);
			var guns = new[] { Spawn("gun", Country("japan"), 162, 100), Spawn("gun", england, 164, 100) };
			var movers = new[] { Spawn("e1", Country("brazil"), 150, 108), Spawn("e1", england, 152, 108) };
			yield return 10;
			static int Value(Actor a) => a.TraitsImplementing<IResourceValueModifier>().Aggregate(100, (v, m) => v * m.GetResourceValueModifier() / 100);
			static int Speed(Actor a) => a.TraitsImplementing<ISpeedModifier>().Aggregate(1000, (v, m) => v * m.GetSpeedModifier() / 100);
			Check("EU refineries pay 110%", Value(refinery) == 110 && Value(plain) == 100, $"{Value(refinery)} {Value(plain)}");
			Check("Japanese defences reload in 88%", Reload(guns[0]) == 88 && Reload(guns[1]) == 100, $"{Reload(guns[0])} {Reload(guns[1])}");
			Check("Brazilian infantry moves at 110%", Speed(movers[0]) == Speed(movers[1]) * 110 / 100, $"{Speed(movers[0])} {Speed(movers[1])}");
			foreach (var a in tech.Values.SelectMany(t => t).Concat(new[] { refinery, plain }).Concat(guns).Concat(movers))
				a.Dispose();

			Section("eu");
			var eu = Country("eu");
			var normal = BuildTime(eu, "Vehicle", "ezleopard");
			foreach (var t in Use(eu, "EzSurge", new CPos(60, 25)))
				yield return t;
			Check("the EU has the industrial surge", Math.Abs(BuildTime(eu, "Vehicle", "ezleopard") - normal * 65 / 100) <= 1);

			Section("china");
			var targets = Enumerable.Range(0, 3).Select(i => Spawn("fact", foe, 84 + 4 * i, 70)).ToList();
			yield return 10;
			var full = targets.Sum(HP);
			foreach (var t in Use(Country("china"), "EzBallistic", new CPos(89, 71)))
				yield return t;
			yield return 300;
			Check("the ballistic missile damages the target", targets.Sum(HP) < full, $"{full} -> {targets.Sum(HP)}");
			foreach (var a in targets)
				a.Dispose();

			foreach (var drop in new[]
			{
				(Country: "india", Units: new[] { "e1", "e1", "e1", "e3", "e3", "ezifv" }, Cell: new CPos(60, 90)),
				(Country: "brazil", Units: new[] { "ezjungle", "ezjungle", "ezjungle", "ezjungle", "ezjungleat", "ezjungleat" }, Cell: new CPos(100, 90))
			})
			{
				Section(drop.Country);
				var p = Country(drop.Country);
				string[] Landed() => world.Actors.Where(a => a.Owner == p && a.IsInWorld && !a.IsDead && drop.Units.Contains(a.Info.Name)
					&& world.Map.DistanceAboveTerrain(a.CenterPosition).Length == 0).Select(a => a.Info.Name).OrderBy(n => n).ToArray();
				foreach (var t in Use(p, Signature[drop.Country], drop.Cell))
					yield return t;
				foreach (var t in Until(() => Landed().Length >= drop.Units.Length, 1500))
					yield return t;
				Check("the whole drop lands", Landed().SequenceEqual(drop.Units), string.Join(" ", Landed()));
			}

			yield return 200;
			var hidden = world.Actors.Where(a => a.Owner == Country("brazil") && a.IsInWorld && a.Info.Name.StartsWith("ezjungle", StringComparison.Ordinal)).ToArray();
			Check("the ambush is hidden from the enemy", hidden.Length == 6 && hidden.All(a => !a.CanBeViewedByPlayer(foe)),
				hidden.Count(a => a.CanBeViewedByPlayer(foe)));
			var bait = Spawn("ezifv", foe, 100, 93);
			yield return 5;
			foreach (var a in hidden)
				world.IssueOrder(new Order("Attack", a, Target.FromActor(bait), false));
			var shown = false;
			for (var i = 0; i < 60 && !shown; i++)
			{
				shown = hidden.Any(a => !a.IsDead && !a.TraitsImplementing<Cloak>().Any(c => c.Cloaked));
				yield return 5;
			}

			Check("and shows itself when it fires", shown);
			if (!bait.IsDead)
				bait.Dispose();

			Section("japan");
			var japan = Country("japan");
			var site = new CPos(130, 90);
			var aim = site + new CVec(1, 1);
			var target = world.Map.CenterOfCell(aim);
			var radar = Spawn("dome", foe, 160, 60);
			var plant = Spawn("eznuclear", foe, 160, 66);
			var home = Spawn("fact", japan, site.X, site.Y);
			var friend = Spawn("ezmbt", japan, site.X + 4, site.Y);
			var outside = Spawn("ezmbt", japan, site.X + 14, site.Y);
			yield return 10;
			static int Taken(Actor a) => a.TraitsImplementing<IDamageModifier>().Aggregate(100, (v, m) => v * m.GetDamageModifier(a, new Damage(100)) / 100);
			// Several salvos: one lucky interception proves nothing.
			for (var round = 1; round <= 4; round++)
			{
				var before = HP(home);
				foreach (var t in Use(foe, "EzStormShadow", aim))
					yield return t;
				var missiles = Owned(foe, "ezhvcruise").ToArray();
				var health = missiles.Select(a => a.Trait<IHealth>()).ToArray();

				// Launches from distant edges can outlast the shield, so activate it on approach.
				foreach (var t in Until(() => missiles.Any(a => a.IsInWorld && !a.IsDead && (a.CenterPosition - target).HorizontalLength <= WDist.FromCells(20).Length), 750))
					yield return t;
				foreach (var t in Use(japan, "EzShield", aim))
					yield return t;

				if (round == 1)
					Check("the shield halves damage to units and buildings inside", Taken(home) == 50 && Taken(friend) == 50 && Taken(outside) == 100,
						$"{Taken(home)} {Taken(friend)} {Taken(outside)}");

				foreach (var t in Until(() => missiles.All(a => !a.IsInWorld), 400))
					yield return t;

				// Falling debris still scratches the building; one warhead would take 11000 through the shield.
				var downed = health.Count(h => h.IsDead);
				Check("it shoots down both Storm Shadow missiles, salvo " + round, missiles.Length == 2 && downed == 2 && before - HP(home) < 3000,
					$"{missiles.Length} launched, {downed} shot down, {before} -> {HP(home)}");
				foreach (var t in Until(() => !Owned(japan, "ezshield").Any(), 600))
					yield return t;
			}

			Check("and it ends", Taken(home) == 100 && !Owned(japan, "ezshield").Any(), Taken(home));
			home.Dispose();
			friend.Dispose();
			outside.Dispose();
			radar.Dispose();
			plant.Dispose();
		}

		static int Reload(Actor a) => a.TraitsImplementing<IReloadModifier>()
			.Aggregate(100, (v, m) => v * m.GetReloadModifier() / 100);

		bool MoveOrder(Actor a, CPos cell)
		{
			var mobile = a.TraitsImplementing<IIssueOrder>().SelectMany(o => o.Orders).Any(o => o.OrderID == "Move");
			if (mobile)
				world.IssueOrder(new Order("Move", a, Target.FromCell(world, cell), false));
			return mobile;
		}
	}
}
