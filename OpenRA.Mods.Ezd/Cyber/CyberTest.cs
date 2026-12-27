using System;
using System.Collections.Generic;
using System.Linq;
using OpenRA.Graphics;
using OpenRA.Mods.Common.Traits;
using OpenRA.Mods.Common.Traits.Radar;
using OpenRA.Mods.Common.Widgets;
using OpenRA.Primitives;
using OpenRA.Traits;
using OpenRA.Widgets;

namespace OpenRA.Mods.Ezd.Cyber
{
	[TraitLocation(SystemActors.World)]
	[Desc("Plays every cyber attack and counter and prints PASS or FAIL. Only for the test map of tools/cyber-test.py.")]
	public class CyberTestInfo : TraitInfo
	{
		public override object Create(ActorInitializer init) { return new CyberTest(); }
	}

	public class CyberTest : IWorldLoaded, ITick
	{
		IEnumerator<int> script;
		readonly HashSet<string> reported = new();
		WorldRenderer worldRenderer;
		World world;
		Player red, blue, green;
		int wait = 5;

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
				Console.WriteLine($"HARNESS CYBER FAIL script threw {e.GetType().Name}: {e.Message} {e.StackTrace}");
			}

			Console.WriteLine("HARNESS CYBER done");
			Game.Exit();
			wait = int.MaxValue;
		}

		static void Check(string name, bool passed, object detail = null)
		{
			Console.WriteLine($"HARNESS CYBER {(passed ? "PASS" : "FAIL")} {name} ({detail})");
		}

		Actor Named(string name) { return world.WorldActor.Trait<SpawnMapActors>().Actors[name]; }

		Actor Spawn(string type, Player owner, CPos cell)
		{
			return world.CreateActor(type, new TypeDictionary { new LocationInit(cell), new OwnerInit(owner) });
		}

		static CyberState State(Player p) { return p.PlayerActor.Trait<CyberState>(); }
		static CyberAffected Affected(Actor a) { return a.Trait<CyberAffected>(); }
		static SupportPowerInstance Power(Player p, string key)
		{
			return p.PlayerActor.Trait<SupportPowerManager>().Powers[key];
		}

		static int Cash(Player p) { return p.PlayerActor.Trait<PlayerResources>().GetCashAndResources(); }

		/// <summary>Waits for the power, then orders it at the actor. Attacks start with full bandwidth and no trace.</summary>
		IEnumerable<int> Use(Player p, string key, CPos cell, bool refill = true)
		{
			if (refill)
			{
				State(p).Bandwidth = State(p).Info.MaxBandwidth;
				State(p).Trace = 0;
				State(p).LockoutTicks = 0;
			}

			for (var i = 0; i < 100 && !Power(p, key).Ready; i++)
				yield return 5;

			if (!Power(p, key).Ready)
				Console.WriteLine($"HARNESS CYBER note: {p.InternalName} {key} not ready ({Power(p, key).RemainingTicks})");

			world.IssueOrder(new Order(key, p.PlayerActor, Target.FromCell(world, cell), false));
			yield return 15;
		}

		static ProductionQueue DefenceQueue(Player p) =>
			p.PlayerActor.TraitsImplementing<ProductionQueue>().First(q => q.Info.Type == "Defense");

		static string[] Offered(Player p) => DefenceQueue(p).BuildableItems()
			.Where(a => a.HasTraitInfo<CyberUpgradeInfo>()).Select(a => a.Name).OrderBy(n => n).ToArray();

		/// <summary>Buys the cyber shield through the Defence tab, as a player does.</summary>
		IEnumerable<int> Buy(Player p, Actor command)
		{
			var queue = DefenceQueue(p);
			world.IssueOrder(Order.StartProduction(queue.Actor, "ezcyfw", 1));
			for (var i = 0; i < 200 && !command.Trait<CyberUpgradeHost>().Installed; i++)
				yield return 5;

			// Report the first purchase and any failed repeat.
			var bought = State(p).Shielded && !Offered(p).Contains("ezcyfw");
			if (reported.Add("ezcyfw") || !bought)
				Check("the shield can be bought and then leaves the sidebar", bought, string.Join(" ", Offered(p)));
		}

		static void Drop(Actor command) { command.Trait<CyberUpgradeHost>().Uninstall(command); }

		void Calm(Player p)
		{
			State(p).Purge();
			State(p).LockdownTicks = 0;
			foreach (var a in world.ActorsWithTrait<CyberAffected>())
				if (a.Actor.Owner == p)
					a.Trait.CureWorm(0);
		}

		IEnumerable<int> Script()
		{
			red = world.Players.First(p => p.InternalName == "Red");
			blue = world.Players.First(p => p.InternalName == "Blue");
			green = world.Players.First(p => p.InternalName == "Green");
			red.Shroud.ExploreAll();
			blue.Shroud.ExploreAll();
			green.Shroud.ExploreAll();
			blue.PlayerActor.Trait<PlayerResources>().GiveCash(20000);

			var command = Named("b_cmd");
			var tent = Named("b_tent");
			var weap = Named("b_weap");
			var dome = Named("b_dome");
			var far = Named("b_far");
			var plant = Named("b_powr0");
			var drone = Named("b_drone");
			var cmd = Named("r_cmd");
			var home = command.Location;
			var area = drone.Location;

			// --- Network and bandwidth ---
			var before = State(red).Bandwidth;
			yield return 250;
			Check("bandwidth from the cyber centre and an exchange", State(red).Bandwidth - before == 40, State(red).Bandwidth - before);
			Check("the cyber centre links the buildings around it",
				Affected(tent).Linked && Affected(command).Linked && !Affected(far).Linked);
			Check("a cyber centre offers the one shield", Offered(blue).SequenceEqual(new[] { "ezcyfw" }), string.Join(" ", Offered(blue)));
			Check("the retired cyber powers are gone", new[] { "CyberDdos", "CyberSpoof", "CyberHijack", "CyberWorm", "CyberScan",
				"CyberBackdoor", "CyberPayRansom" }.All(k => !blue.PlayerActor.Trait<SupportPowerManager>().Powers.ContainsKey(k)));

			// Same build twice: linked, then without the cyber centre.
			var queue = blue.PlayerActor.TraitsImplementing<ProductionQueue>().First(q => q.Info.Type == "Infantry");
			world.IssueOrder(Order.StartProduction(queue.Actor, "e6", 1));
			yield return 50;
			var linkedLeft = queue.CurrentItem()?.RemainingTime ?? 0;
			var total = queue.CurrentItem()?.TotalTime ?? 0;
			world.IssueOrder(new Order("CancelProduction", queue.Actor, false) { TargetString = "e6", ExtraData = 1 });
			var commandAt = command.Location;
			command.Dispose();
			yield return 30;
			Check("losing the cyber centre unlinks its buildings", !Affected(tent).Linked);
			world.IssueOrder(Order.StartProduction(queue.Actor, "e6", 1));
			yield return 50;
			var unlinkedLeft = queue.CurrentItem()?.RemainingTime ?? 0;
			Check("linked factory builds faster", total > 0 && linkedLeft < unlinkedLeft, $"linked {linkedLeft}, unlinked {unlinkedLeft} of {total}");
			world.IssueOrder(new Order("CancelProduction", queue.Actor, false) { TargetString = "e6", ExtraData = 1 });
			command = Spawn("ezcycmd", blue, commandAt);
			yield return 30;

			// --- Grid attack: radar, support powers and power plants ---
			var power = blue.PlayerActor.Trait<PowerManager>();
			var provided = power.PowerProvided;
			foreach (var t in Use(red, "CyberGridAttack", dome.Location)) yield return t;
			var full = State(blue).DdosTicks;
			Check("grid attack takes radar down", full > 600 && dome.Trait<ProvidesRadar>().IsTraitDisabled, full);
			Check("grid attack pauses support powers", !Power(blue, "CyberGridAttack").Active && !Power(blue, "EzhvHypersonicStrike").Active);
			Check("grid attack blacks out the power plants", power.PowerProvided == 0 && power.PowerState != PowerState.Normal,
				$"{provided} -> {power.PowerProvided}");
			Check("it spends bandwidth and raises trace (england -25%)",
				State(red).Bandwidth < 200 - 60 && State(red).Trace is >= 40 and <= 42, $"bw {State(red).Bandwidth} trace {State(red).Trace}");
			yield return 520;
			Check("power returns while the radar is still down", power.PowerProvided == provided && State(blue).DdosTicks > 0, power.PowerProvided);
			Calm(blue);
			yield return 5;
			Check("radar returns afterwards", !dome.Trait<ProvidesRadar>().IsTraitDisabled && Power(blue, "CyberGridAttack").Active);
			foreach (var t in Buy(blue, command)) yield return t;
			foreach (var t in Use(red, "CyberGridAttack", dome.Location)) yield return t;
			Check("the shield shortens the attack and keeps the lights on",
				State(blue).DdosTicks > 0 && State(blue).DdosTicks < full / 2 && power.PowerProvided == provided,
				$"{State(blue).DdosTicks} ticks, {power.PowerProvided} power");
			Drop(command);
			Calm(blue);

			// --- Ransomware: lock, slow the network, engineer ---
			var cash = Cash(blue);
			foreach (var t in Use(red, "CyberRansomware", weap.Location)) yield return t;
			Check("ransomware locks the building", Affected(weap).Ransomed && weap.TraitsImplementing<Production>().All(p => p.IsTraitPaused),
				Affected(weap).RansomTicks);
			Check("and slows the linked buildings only", Affected(tent).Infected && Affected(command).Infected && !Affected(far).Infected);
			var stalls = 0;
			for (var i = 0; i < 100; i++)
			{
				stalls += tent.Trait<Production>().IsTraitPaused ? 1 : 0;
				yield return 1;
			}

			Check("a slowed factory works at half speed", stalls is >= 40 and <= 60, $"paused {stalls} of 100 ticks");
			var engineer = Spawn("e6", blue, weap.Location + new CVec(-1, 0));
			yield return 15;
			Check("an engineer unlocks it", !Affected(weap).Ransomed && !Affected(weap).Infected);
			engineer.Dispose();
			Check("nothing was paid", Cash(blue) == cash, cash - Cash(blue));
			Calm(blue);

			foreach (var t in Use(red, "CyberRansomware", weap.Location)) yield return t;
			yield return 1520;
			Check("the lock and the slowdown expire by themselves", !Affected(weap).Ransomed && !Affected(tent).Infected);
			foreach (var t in Buy(blue, command)) yield return t;
			foreach (var t in Use(red, "CyberRansomware", weap.Location)) yield return t;
			Check("the shield shortens the lock and stops the slowdown",
				Affected(weap).Ransomed && Affected(weap).RansomTicks <= 250 && !Affected(tent).Infected, Affected(weap).RansomTicks);
			yield return 260;
			Drop(command);
			Calm(blue);

			// --- Drone takeover: steal drones, spoof the rest of the area ---
			// Artillery cannot shoot the stolen drone down, unlike a missile team.
			var rocket = Spawn("arty", blue, area + new CVec(2, 0));
			var outside = Spawn("arty", blue, area + new CVec(12, 0));
			yield return 5;
			foreach (var t in Use(red, "CyberTakeover", area)) yield return t;
			Check("takeover steals the drone", drone.Owner == red, drone.Owner.InternalName);
			Check("and spoofs the other units in the area", Affected(rocket).SpoofTicks > 0 &&
				!rocket.TraitsImplementing<JamsMissiles>().First().IsTraitDisabled, Affected(rocket).SpoofTicks);
			Check("but nothing outside it", Affected(outside).SpoofTicks == 0);
			yield return 800;
			Check("the drone comes back", !drone.IsDead && drone.Owner == blue, drone.Owner.InternalName);
			yield return 250;
			Check("the spoofing wears off", Affected(rocket).SpoofTicks == 0);
			rocket.Dispose();
			outside.Dispose();
			Calm(blue);

			// Spoofed rockets miss.
			var range = home + new CVec(0, 22);
			var victim = Spawn("mcv", red, range);
			var health = victim.Trait<Health>();
			var damage = new int[2];
			for (var spoofed = 0; spoofed < 2; spoofed++)
			{
				victim.InflictDamage(victim, new Damage(-health.MaxHP));
				var rockets = Enumerable.Range(0, 5).Select(i => Spawn("e3", blue, range + new CVec(-4, i - 2))).ToList();
				yield return 5;
				if (spoofed == 1)
					foreach (var t in Use(red, "CyberTakeover", range + new CVec(-4, 0))) yield return t;

				foreach (var r in rockets)
					world.IssueOrder(new Order("Attack", r, Target.FromActor(victim), false));

				yield return 220;
				damage[spoofed] = health.MaxHP - health.HP;
				foreach (var r in rockets.Where(r => !r.IsDead))
					r.Dispose();

				yield return 40;
			}

			Check("spoofed rockets miss", damage[0] > 0 && damage[1] < damage[0] / 2, $"{damage[0]} -> {damage[1]}");
			victim.Dispose();
			Calm(blue);

			foreach (var t in Buy(blue, command)) yield return t;
			foreach (var t in Use(red, "CyberTakeover", area)) yield return t;
			Check("the shield stops the takeover", drone.Owner == blue && Affected(drone).SpoofTicks == 0, drone.Owner.InternalName);
			Drop(command);
			Calm(blue);

			// --- Trace meter ---
			foreach (var t in Use(red, "CyberGridAttack", dome.Location)) yield return t;
			Calm(blue);
			State(red).Trace = 90;
			State(red).Bandwidth = 200;
			var hidden = !blue.Shroud.IsVisible(cmd.Location);
			foreach (var t in Use(red, "CyberRansomware", weap.Location, false)) yield return t;
			Check("full trace reveals the cyber centre", hidden && blue.Shroud.IsVisible(cmd.Location) && State(red).Trace == 0);
			Check("full trace locks attacks", State(red).LockoutTicks > 1400 && !Power(red, "CyberTakeover").Ready, State(red).LockoutTicks);
			yield return 800;
			Check("the reveal ends", !blue.Shroud.IsVisible(cmd.Location));
			Calm(blue);

			// --- The shield's decoy ---
			foreach (var t in Buy(blue, command)) yield return t;
			foreach (var t in Use(red, "CyberGridAttack", command.Location)) yield return t;
			Check("a shielded cyber centre traces the first attack on it", State(red).LockoutTicks > 0 && State(blue).DdosTicks == 0 &&
				blue.Shroud.IsVisible(cmd.Location));
			foreach (var t in Use(red, "CyberGridAttack", command.Location)) yield return t;
			Check("the same centre does not fool them twice", State(red).LockoutTicks == 0 && State(blue).DdosTicks > 0);
			Calm(blue);

			// --- The shield lives in the Cyber Centre ---
			var plants = Enumerable.Range(0, 6).Select(i => i == 0 ? plant : Named($"b_powr{i}")).ToList();
			var places = plants.Select(a => a.Location).ToList();
			foreach (var a in plants)
				a.Dispose();

			yield return 30;
			Check("low power switches the shield off", !State(blue).Shielded && !Offered(blue).Contains("ezcyfw"));
			foreach (var at2 in places)
				Spawn("powr", blue, at2);

			yield return 30;
			Check("it returns with the power", State(blue).Shielded);
			commandAt = command.Location;
			command.Kill(command);
			yield return 30;
			Check("losing the cyber centre loses the shield", !State(blue).Shielded && Offered(blue).Length == 0);
			var rebuilt = Spawn("ezcycmd", blue, commandAt);
			yield return 30;
			Check("a new cyber centre must buy it again", !State(blue).Shielded && Offered(blue).Length == 1, string.Join(" ", Offered(blue)));
			foreach (var t in Buy(blue, rebuilt)) yield return t;
			rebuilt.ChangeOwner(red);
			yield return 30;
			Check("capturing the centre removes its shield for both players",
				!State(blue).Shielded && !State(red).Shielded && Offered(blue).Length == 0);
			rebuilt.ChangeOwner(blue);
			yield return 30;
			Check("recapturing it offers the shield again", Offered(blue).Length == 1);
			Calm(blue);

			// --- Sweden ---
			var gcmd = Named("g_cmd");
			foreach (var t in Use(red, "CyberGridAttack", gcmd.Location)) yield return t;
			var expected = 750 * 70 / 100;
			Check("sweden shortens attacks and traces faster", State(green).DdosTicks <= expected && State(green).DdosTicks > expected - 30 &&
				State(red).Trace is >= 60 and <= 62, $"ticks {State(green).DdosTicks} trace {State(red).Trace}");
			Calm(green);
			yield return 5;
			var swedishDrone = Spawn("ezscout", green, gcmd.Location + new CVec(0, 5));
			yield return 5;
			foreach (var t in Use(red, "CyberTakeover", swedishDrone.Location)) yield return t;
			Check("Swedish drone is taken before lockdown", swedishDrone.Owner == red);
			var gdome = Named("g_dome");
			foreach (var t in Use(red, "CyberRansomware", gdome.Location)) yield return t;
			State(green).Bandwidth = 200;
			foreach (var t in Use(green, "CyberLockdown", gcmd.Location, false)) yield return t;
			Check("lockdown clears running attacks", !Affected(gdome).Ransomed && !Affected(gcmd).Infected && State(green).LockdownTicks > 0);
			Check("lockdown returns the taken drone", swedishDrone.Owner == green && Affected(swedishDrone).HijackedFrom == null);
			foreach (var t in Use(red, "CyberGridAttack", gcmd.Location)) yield return t;
			Check("lockdown blocks new attacks", State(green).DdosTicks == 0);
			Check("only sweden has lockdown", Power(green, "CyberLockdown").Active && !Power(blue, "CyberLockdown").Active);

			// --- The sidebar, as a human player sees it ---
			var me = world.LocalPlayer;
			var at = home + new CVec(20, 12);
			me.PlayerActor.Trait<PlayerResources>().GiveCash(20000);
			Spawn("fact", me, at + new CVec(-4, 0));
			Spawn("dome", me, at + new CVec(-4, 4));
			for (var i = 0; i < 4; i++)
				Spawn("powr", me, at + new CVec(3 * i, 4));

			yield return 30;
			Check("no shield is offered without a cyber centre", Offered(me).Length == 0, string.Join(" ", Offered(me)));
			var mine = Spawn("ezcycmd", me, at);
			State(me).Bandwidth = 55;
			world.RenderPlayer = me;
			worldRenderer.Viewport.Center(world.Map.CenterOfCell(at + new CVec(0, 2)));
			yield return 100;
			Check("a player gets the cyber powers in the sidebar", Power(me, "CyberGridAttack").Active &&
				Power(me, "CyberRansomware").Active && Power(me, "CyberTakeover").Active);
			var palette = Ui.Root.GetOrNull("PRODUCTION_PALETTE") as ProductionPaletteWidget;
			Check("the sidebar palette is there", palette != null);
			if (palette != null)
				palette.CurrentQueue = DefenceQueue(me);

			yield return 25;
			Game.TakeScreenshot();
			yield return 10;
			foreach (var t in Buy(me, mine)) yield return t;
			yield return 25;
			Game.TakeScreenshot();
			yield return 10;

			// A scripted raid is interceptable, but it has no transferable flight controls.
			Calm(blue);
			var jammer = Spawn("mrj", red, home + new CVec(-3, -6));
			var raid = Spawn("ezraid", blue, home + new CVec(-1, -6));
			raid.Trait<AttackBomber>().SetTarget(world.Map.CenterOfCell(home + new CVec(10, -6)));
			yield return 3;
			Check("jammer prevents raid weapons from firing", raid.Trait<Armament>().IsTraitPaused);
			foreach (var t in Use(red, "CyberTakeover", raid.Location)) yield return t;
			Check("a raid drone cannot be taken over", raid.IsDead || raid.Owner == blue);
			jammer.Dispose();
		}
	}
}
