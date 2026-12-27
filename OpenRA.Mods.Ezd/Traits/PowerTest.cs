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
	[Desc("Plays commander powers, research, national powers and economy and prints PASS or FAIL.",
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
		static int Cash(Player p) { return p.PlayerActor.Trait<PlayerResources>().GetCashAndResources(); }
		static Commander Rank(Player p) { return p.PlayerActor.Trait<Commander>(); }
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

		/// <summary>Destroys enemy equipment in the player's name until they have earned that much combat XP.</summary>
		void Earn(Player p, int credits)
		{
			while (Rank(p).Available < credits)
			{
				var victim = Spawn("mcv", foe, 170, 120);
				victim.Kill(p.PlayerActor);
			}
		}

		IEnumerable<int> Buy(Player p, string item)
		{
			world.IssueOrder(Order.StartProduction(p.PlayerActor, item, 1));
			foreach (var t in Until(() => Owned(p, item).Any(), 1500))
				yield return t;

			yield return 10;
		}

		IEnumerable<int> Script()
		{
			hero = world.Players.First(p => p == world.LocalPlayer);
			foe = Country("Foe");
			foreach (var p in world.Players)
				p.Shroud.ExploreAll();

			hero.PlayerActor.Trait<PlayerResources>().GiveCash(200000);
			yield return 20;

			foreach (var t in Ranks())
				yield return t;
			foreach (var t in Doctrines())
				yield return t;
			foreach (var t in Economy())
				yield return t;
			foreach (var t in Plants())
				yield return t;
			foreach (var t in National())
				yield return t;
		}

		// --- Commander ranks and their five powers ---
		static readonly string[] RankPowers = { "EzScan", "EzPrecision", "EzGunrun", "EzElite" };

		// The commander strikes share one slot: rank 3 replaces precision, rank 5 replaces the gun run.
		static readonly string[][] AtRank =
		{
			new[] { "EzScan" }, new[] { "EzScan", "EzPrecision" }, new[] { "EzScan", "EzGunrun" },
			new[] { "EzScan", "EzGunrun" }, new[] { "EzScan", "EzElite" }
		};

		IEnumerable<int> Ranks()
		{
			Section("commander");
			Check("no rank and no power at the start", Rank(hero).Rank == 0 && RankPowers.All(k => !Offered(hero, k)),
				string.Join(" ", RankPowers.Where(k => Offered(hero, k))));

			// Friendly and neutral losses are worth nothing.
			Spawn("mcv", hero, 170, 118).Kill(hero.PlayerActor);
			Spawn("mcv", Country("england"), 170, 118).Kill(hero.PlayerActor);
			Check("own and neutral losses give no XP", Rank(hero).ToNextCredit == 2000, Rank(hero).ToNextCredit);

			// One real weapon kill, so XP is not only proven through the script.
			var tank = Spawn("ezmbt", hero, 150, 100);
			var prey = Spawn("jeep", foe, 153, 100);
			yield return 5;
			world.IssueOrder(new Order("Attack", tank, Target.FromActor(prey), false));
			foreach (var t in Until(() => prey.IsDead, 600))
				yield return t;
			var value = world.Map.Rules.Actors["jeep"].TraitInfo<ValuedInfo>().Cost;
			Check("a tank kill pays the victim's price in XP", prey.IsDead && Rank(hero).ToNextCredit == 2000 - value,
				$"{2000 - Rank(hero).ToNextCredit} XP");
			tank.Dispose();

			var scanAt = new CPos(140, 70);
			var spot = new CPos(30, 40);

			// Each strike is used at the rank that offers it; the weapon checks follow the unlocks.
			for (var rank = 1; rank <= 5; rank++)
			{
				var chargedBefore = rank >= 2 && Offered(hero, AtRank[rank - 2].Last()) && Ready(hero, AtRank[rank - 2].Last());
				// Earn kills until the rank, not the credit count, is reached: earlier strikes spent some.
				while (Rank(hero).Rank < rank)
					Spawn("mcv", foe, 170, 120).Kill(hero.PlayerActor);
				yield return 3;
				var offered = RankPowers.Where(k => Offered(hero, k)).ToArray();
				Check($"rank {rank} offers {string.Join(" and ", AtRank[rank - 1])}",
					Rank(hero).Rank == rank && offered.SequenceEqual(AtRank[rank - 1]), string.Join(" ", offered));
				if (rank is 3 or 5)
					Check($"rank {rank}: the charged strike stays charged when it is replaced", chargedBefore && Ready(hero, AtRank[rank - 1].Last()),
						Power(hero, AtRank[rank - 1].Last()).RemainingTicks);

				foreach (var t in Until(() => AtRank[rank - 1].All(k => Ready(hero, k)), 300))
					yield return t;

				if (rank == 2)
				{
					var block = Spawn("powr", foe, 90, 70);
					var full = HP(block);
					foreach (var t in Use(hero, "EzPrecision", block.Location))
						yield return t;
					foreach (var t in Until(() => HP(block) < full, 900))
						yield return t;
					Check("precision strike damages the building", HP(block) < full, $"{full} -> {HP(block)}");
					block.Dispose();
					foreach (var t in Until(() => Ready(hero, "EzPrecision"), 300))
						yield return t;
				}

				if (rank == 3)
				{
					var squad = Enumerable.Range(0, 9).Select(i => Spawn("e1", foe, 88 + i % 3, 80 + i / 3)).ToList();
					yield return 5;
					var health = squad.Sum(HP);
					foreach (var t in Use(hero, "EzGunrun", new CPos(89, 81)))
						yield return t;
					yield return 600;
					Check("gun run hits the infantry", squad.Sum(HP) < health, $"{health} -> {squad.Sum(HP)}, {squad.Count(a => a.IsDead)} of 9 killed");
					foreach (var a in squad.Where(a => !a.IsDead))
						a.Dispose();
					foreach (var t in Until(() => Ready(hero, "EzGunrun"), 300))
						yield return t;
				}
			}

			world.RenderPlayer = hero;
			worldRenderer.Viewport.Center(world.Map.CenterOfCell(new CPos(20, 108)));
			world.Selection.Combine(world, new[] { Named("h_dome") }, false, false);
			yield return 20;
			Game.TakeScreenshot();
			yield return 10;
			world.Selection.Clear();
			world.RenderPlayer = null;

			// Radar loss interrupts the uplink but keeps rank and credits.
			var credit = Rank(hero).Available;
			var domeAt = Named("h_dome").Location;
			Named("h_dome").Dispose();
			yield return 20;
			Check("without radar no power is offered", RankPowers.All(k => !Ready(hero, k)) && Rank(hero).Rank == 5 && Rank(hero).Available == credit,
				$"credits {Rank(hero).Available}");
			var dome = Spawn("dome", hero, domeAt.X, domeAt.Y);
			foreach (var t in Until(() => Ready(hero, "EzScan"), 300))
				yield return t;
			Check("a new radar restores them", Ready(hero, "EzScan"));
			world.IssueOrder(new Order("PowerDown", dome, false));
			yield return 20;
			Check("a powered down radar stops the powers", !Ready(hero, "EzScan"));
			world.IssueOrder(new Order("PowerDown", dome, false));

			// Sector scan
			var hidden = hero.Shroud.IsVisible(scanAt);
			var credits = Rank(hero).Available;
			foreach (var t in Use(hero, "EzScan", scanAt))
				yield return t;
			Check("sector scan reveals the area", !hidden && hero.Shroud.IsVisible(scanAt) && hero.Shroud.IsVisible(scanAt + new CVec(8, 0)));
			Check("a use costs one credit and keeps the rank", Rank(hero).Available == credits - 1 && Rank(hero).Rank == 5, Rank(hero).Available);
			yield return 320;
			Check("the scan ends", !hero.Shroud.IsVisible(scanAt));

			// Spend down to the last credit.
			while (Rank(hero).Available > 1)
			{
				foreach (var t in Use(hero, "EzScan", spot))
					yield return t;
			}

			// Elite drop: the last credit.
			var drop = new CPos(60, 90);
			var had = Infantry(hero, drop).Length;
			Check("one credit is left for the elite drop", Rank(hero).Available == 1, Rank(hero).Available);
			foreach (var t in Until(() => Ready(hero, "EzElite") && Ready(hero, "EzScan"), 600))
				yield return t;
			Unsynced(() =>
			{
				Click(hero, "EzElite", drop);
				Click(hero, "EzScan", scanAt);
			});
			yield return 10;
			Check("one credit cannot pay for two powers ordered together", Rank(hero).Available == 0 && !hero.Shroud.IsVisible(scanAt),
				$"credits {Rank(hero).Available}");
			Check("with no credit left nothing is ready", RankPowers.All(k => !Ready(hero, k)));
			foreach (var t in Until(() => Infantry(hero, drop).Length >= had + 6, 1200))
				yield return t;
			var landed = Infantry(hero, drop);
			Check("elite drop lands six soldiers", landed.Length == had + 6, string.Join(" ", landed.Select(a => a.Info.Name)));
			var veterans = landed.Where(a => a.Info.Name is "e1r1" or "e3r1").ToArray();
			Check("four of them are veterans", veterans.Length == 4 && veterans.All(a => a.Trait<GainsExperience>().Level >= 1),
				string.Join(" ", veterans.Select(a => a.Info.Name + ":" + a.Trait<GainsExperience>().Level)));

			Earn(hero, 1);
			foreach (var t in Until(() => Ready(hero, "EzElite"), 300))
				yield return t;
			Check("a new credit after rank 5 re-arms the powers", Ready(hero, "EzElite") && Rank(hero).Rank == 5);
		}

		Actor[] Infantry(Player p, CPos at) => world.FindActorsInCircle(world.Map.CenterOfCell(at), WDist.FromCells(9))
			.Where(a => a.Owner == p && !a.IsDead && a.Info.HasTraitInfo<WithInfantryBodyInfo>()).ToArray();

		static int Firepower(Actor a) => a.TraitsImplementing<IFirepowerModifier>()
			.Aggregate(100, (v, m) => v * m.GetFirepowerModifier() / 100);

		int Hurt(Actor a)
		{
			var hp = HP(a);
			a.InflictDamage(Named("f_fact"), new Damage(10000));
			var dealt = hp - HP(a);
			a.InflictDamage(a, new Damage(-100000000));
			return dealt;
		}

		// --- Doctrines ---
		static readonly string[] AllDoctrines = { "ezarmour", "ezair", "ezcyber" };
		static bool NoneOffered(Player p) => AllDoctrines.All(d => !Buildable(p, "Defense", d));

		List<int> shots;

		IEnumerable<int> MeasureReload(Actor tank, Actor target)
		{
			shots = new List<int>();
			target.InflictDamage(target, new Damage(-100000000));
			world.IssueOrder(new Order("Attack", tank, Target.FromActor(target), false));
			var last = HP(target);
			for (var i = 0; i < 900 && shots.Count < 7; i++)
			{
				yield return 1;
				if (HP(target) < last)
					shots.Add(world.WorldTick);
				last = HP(target);
			}

			world.IssueOrder(new Order("Stop", tank, false));
		}

		int Interval() => shots.Count < 2 ? 0 : (shots[^1] - shots[0]) / (shots.Count - 1);

		IEnumerable<int> Doctrines()
		{
			Section("doctrine");
			// A refinery's free harvester would add income while the doctrine price is measured.
			foreach (var harvester in Owned(hero, "harv").ToArray())
				harvester.Dispose();
			yield return 5;
			var germany = Country("germany");
			var sweden = Country("sweden");
			Check("a player below rank 2 is offered no doctrine", NoneOffered(germany));
			Earn(germany, 1);
			yield return 20;
			Check("rank 1 is not enough", NoneOffered(germany) && Rank(germany).Rank == 1);
			Earn(germany, 2);
			Earn(sweden, 2);
			yield return 20;
			Check("rank 2 offers all three", AllDoctrines.All(d => Buildable(germany, "Defense", d)));

			// Armour: a tank that already exists.
			var tank = Spawn("ezmbt", hero, 120, 100);
			var target = Spawn("fact", foe, 124, 99);
			var damage = Hurt(tank);
			foreach (var t in MeasureReload(tank, target))
				yield return t;
			var slow = Interval();

			// Click all three at once: the first to finish locks the rest.
			var cash = Cash(hero);
			foreach (var d in AllDoctrines)
				world.IssueOrder(Order.StartProduction(hero.PlayerActor, d, 1));
			foreach (var t in Until(() => Owned(hero, "ezarmour").Any(), 600))
				yield return t;
			yield return 100;
			var owned = AllDoctrines.Where(d => Owned(hero, d).Any()).ToArray();
			Check("only one doctrine can be completed, for free", owned.SequenceEqual(new[] { "ezarmour" }) && Cash(hero) == cash &&
				NoneOffered(hero) && !Queue(hero, "Defense").AllQueued().Any(), $"{string.Join(" ", owned)} cost {cash - Cash(hero)}");
			foreach (var t in MeasureReload(tank, target))
				yield return t;
			var fast = Interval();
			Check("armour doctrine shortens vehicle reload to 88%", slow > 0 && fast > 0 && fast < slow && Math.Abs(fast - slow * 88 / 100) <= 2,
				$"{slow} -> {fast} ticks between shots");
			var armoured = Hurt(tank);
			Check("armour doctrine takes 10% off damage to existing vehicles",
				damage > 0 && Math.Abs(armoured - damage * 90 / 100) <= 2, $"{damage} -> {armoured}");
			tank.Dispose();
			target.Dispose();

			// Air and drones
			var names = world.Map.Rules.Actors.Values
				.Where(a => a.HasTraitInfo<AircraftInfo>() && a.HasTraitInfo<BuildableInfo>() && a.TraitInfo<BuildableInfo>().Queue.Count > 0 &&
					!a.TraitInfo<BuildableInfo>().Prerequisites.Contains("~disabled"))
				.Select(a => (a.Name, Queue: a.TraitInfo<BuildableInfo>().Queue.First())).ToArray();
			var times = names.Select(n => BuildTime(germany, n.Queue, n.Name)).ToArray();
			foreach (var t in Buy(germany, "ezair"))
				yield return t;
			var quick = names.Select(n => BuildTime(germany, n.Queue, n.Name)).ToArray();
			var wrong = Enumerable.Range(0, names.Length).Where(i => Math.Abs(quick[i] - times[i] * 80 / 100) > 1)
				.Select(i => $"{names[i].Name} {times[i]}->{quick[i]}").ToArray();
			Check("air doctrine builds every aircraft and drone in 80% of the time",
				Owned(germany, "ezair").Any() && names.Length > 0 && wrong.Length == 0, $"{names.Length} types; {string.Join(" ", wrong)}");
			Check("it locks out the other doctrines", NoneOffered(germany));

			// Cyber
			var state = sweden.PlayerActor.Trait<CyberState>();
			state.Bandwidth = 0;
			yield return 250;
			var gained = state.Bandwidth;
			foreach (var t in Buy(sweden, "ezcyber"))
				yield return t;
			yield return 30;
			state.Bandwidth = 0;
			yield return 250;
			Check("cyber doctrine adds one bandwidth per second to the cyber centre",
				Owned(sweden, "ezcyber").Any() && state.Bandwidth == gained + 10, $"{gained} -> {state.Bandwidth} in 10 s");
			Check("it locks out the other doctrines", NoneOffered(sweden));
		}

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
			{ "turkey", "EzPatrol" }, { "sweden", "CyberLockdown" }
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
				(Country: "ukraine", Type: "ezraid", Count: 7)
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
