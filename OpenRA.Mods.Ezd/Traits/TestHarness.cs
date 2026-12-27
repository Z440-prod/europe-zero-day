using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using OpenRA.Graphics;
using OpenRA.Mods.Common.Traits;
using OpenRA.Traits;

namespace OpenRA.Mods.Ezd.Traits
{
	[Desc("Records resolved player attack orders on the manual drone test map.")]
	public class DroneOrderProbeInfo : TraitInfo<DroneOrderProbe> { }

	public class DroneOrderProbe : IResolveOrder, INotifyAttack
	{
		void IResolveOrder.ResolveOrder(Actor self, Order order)
		{
			if (order.OrderString != "Attack" && order.OrderString != "ForceAttack")
				return;

			var targetActor = order.Target.Actor ?? order.Target.FrozenActor?.Actor;
			var target = targetActor == null ? order.Target.Type.ToString() : MapName(targetActor);
			Console.WriteLine($"HARNESS click {MapName(self)} {order.OrderString} {target}");
		}

		static string MapName(Actor actor)
		{
			return actor.World.WorldActor.Trait<SpawnMapActors>().Actors.FirstOrDefault(pair => pair.Value == actor).Key;
		}

		void INotifyAttack.PreparingAttack(Actor self, in Target target, Armament armament, Barrel barrel) { }

		void INotifyAttack.Attacking(Actor self, in Target target, Armament armament, Barrel barrel)
		{
			Console.WriteLine($"HARNESS fired {MapName(self)}");
		}
	}

	[TraitLocation(SystemActors.World)]
	[Desc("Unattended smoke testing. Only for test maps: never add it to a released map.")]
	public class TestHarnessInfo : TraitInfo
	{
		[Desc("World ticks at which to save a screenshot of the game window.")]
		public readonly int[] ScreenshotTicks = Array.Empty<int>();

		[Desc("Cells the camera jumps to, one per screenshot.")]
		public readonly CPos[] CameraCells = Array.Empty<CPos>();

		[Desc("Show the whole map, as an observer would.")]
		public readonly bool RevealAll = false;

		[Desc("Deploy the local player's construction vehicle at this tick. 0 disables.")]
		public readonly int DeployTick = 0;

		[Desc("Attack a named target with attacker>target or force fire with attacker>x|y at tick 5.")]
		public readonly string[] Attacks = Array.Empty<string>();

		[Desc("Click a named target with a+b>target or force fire with a+b>x|y using the player's order generator.")]
		public readonly string[] MouseAttacks = Array.Empty<string>();

		[Desc("\"actor>x|y\" pairs: map actor names given an attack-move order to a cell at tick 5.")]
		public readonly string[] AttackMoves = Array.Empty<string>();

		[Desc("Map actor names whose health is printed at ResultTick.")]
		public readonly string[] Watch = Array.Empty<string>();

		public readonly int ResultTick = 0;

		[Desc("World tick at which to quit the game. 0 disables.")]
		public readonly int ExitTick = 0;

		[Desc("Ticks between performance reports.")]
		public readonly int ReportInterval = 250;

		public override object Create(ActorInitializer init) { return new TestHarness(this); }
	}

	public class TestHarness : IWorldLoaded, ITick, ITickRender
	{
		readonly TestHarnessInfo info;
		readonly Stopwatch watch = new();
		readonly SortedSet<string> botUnits = new(StringComparer.Ordinal);
		WorldRenderer worldRenderer;
		int ticks;
		int frames;

		public TestHarness(TestHarnessInfo info)
		{
			this.info = info;
		}

		void IWorldLoaded.WorldLoaded(World w, WorldRenderer wr)
		{
			worldRenderer = wr;
			w.ActorAdded += a =>
			{
				if (a.Owner?.IsBot == true && a.OccupiesSpace != null &&
					a.Info.HasTraitInfo<BuildableInfo>() && !a.Info.HasTraitInfo<BuildingInfo>())
					botUnits.Add(a.Info.Name);
			};
			watch.Start();
		}

		void ITickRender.TickRender(WorldRenderer wr, Actor self)
		{
			frames++;

			// A key typed into the test window opens the menu, which would stall an unattended run.
			if (self.World.Paused)
				self.World.SetPauseState(false);
		}

		void ITick.Tick(Actor self)
		{
			ticks++;

			if (ticks == 1 && info.RevealAll)
				self.World.RenderPlayer = null;

			var local = self.World.LocalPlayer;
			if ((ticks == 2 || ticks == 200) && local != null)
				Console.WriteLine($"HARNESS local faction={local.Faction.InternalName} home={local.HomeLocation} spawn={local.SpawnPoint} " +
					$"camera={self.World.Map.CellContaining(worldRenderer.Viewport.CenterPosition)} " +
					$"explored={local.Shroud.IsExplored(local.HomeLocation)} " +
					$"actors={string.Join(",", self.World.Actors.Where(x => x.Owner == local && x.IsInWorld && x.OccupiesSpace != null).Select(x => x.Info.Name + x.Location))}");

			if (info.DeployTick > 0 && ticks == info.DeployTick && local != null)
			{
				var mcv = self.World.Actors.FirstOrDefault(a => a.Owner == local && a.Info.Name == "mcv");
				if (mcv != null)
					self.World.IssueOrder(new Order("DeployTransform", mcv, false));
			}

			if (ticks == 5 || ticks == info.ResultTick)
				RunScenarios(self.World);

			// Move the camera a few ticks early so the frame is drawn before it is captured.
			var next = Array.IndexOf(info.ScreenshotTicks, ticks + 10);
			if (next >= 0 && next < info.CameraCells.Length)
				worldRenderer.Viewport.Center(self.World.Map.CenterOfCell(info.CameraCells[next]));

			if (info.ScreenshotTicks.Contains(ticks))
				Game.TakeScreenshot();

			if (info.ReportInterval > 0 && ticks % info.ReportInterval == 0)
			{
				var seconds = watch.Elapsed.TotalSeconds;
				Console.WriteLine($"HARNESS tick={ticks} actors={self.World.Actors.Count()} " +
					$"tps={info.ReportInterval / seconds:F1} fps={frames / seconds:F1}");
				frames = 0;
				watch.Restart();
			}

			if (info.ExitTick > 0 && ticks >= info.ExitTick)
			{
				if (botUnits.Count > 0)
					Console.WriteLine($"HARNESS bot production {string.Join(",", botUnits)}");
				Console.WriteLine("HARNESS exit");
				Game.Exit();
			}
		}

		void RunScenarios(World world)
		{
			if (info.Watch.Length == 0)
				return;

			var actors = world.WorldActor.Trait<SpawnMapActors>().Actors;
			if (ticks == 5)
			{
				foreach (var pair in info.Attacks.Select(a => a.Split('>', '|')))
				{
					var ground = pair.Length == 3;
					var target = ground ? Target.FromCell(world, new CPos(int.Parse(pair[1]), int.Parse(pair[2]))) :
						Target.FromActor(actors[pair[1]]);
					world.IssueOrder(new Order(ground ? "ForceAttack" : "Attack", actors[pair[0]], target, false));
				}

				foreach (var click in info.MouseAttacks.Select(a => a.Split('>', '|')))
				{
					var ground = click.Length == 3;
					var position = ground
						? world.Map.CenterOfCell(new CPos(int.Parse(click[1]), int.Parse(click[2])))
						: actors[click[1]].CenterPosition;
					world.Selection.Combine(world, click[0].Split('+').Select(name => actors[name]), false, false);

					var viewport = worldRenderer.Viewport;
					viewport.Center(position);
					var screen = viewport.WorldToViewPx(worldRenderer.ScreenPxPosition(position));
					var input = new MouseInput
					{
						Event = MouseInputEvent.Up,
						Button = Game.Settings.Game.MouseButtonPreference.Action,
						Location = screen,
						Modifiers = ground ? Modifiers.Ctrl : Modifiers.None
					};

					foreach (var order in world.OrderGenerator.Order(world, viewport.ViewToWorld(screen), viewport.ViewToWorldPx(screen), input).ToArray())
						if (order != null)
							world.IssueOrder(order);
				}

				if (info.MouseAttacks.Length > 0)
					world.Selection.Clear();

				foreach (var move in info.AttackMoves.Select(a => a.Split('>', '|')))
				{
					var cell = new CPos(int.Parse(move[1]), int.Parse(move[2]));
					world.IssueOrder(new Order("AttackMove", actors[move[0]], Target.FromCell(world, cell), false));
				}

				return;
			}

			foreach (var name in info.Watch)
			{
				var a = actors[name];
				var health = a.IsDead ? 0 : 100L * a.Trait<IHealth>().HP / a.Trait<IHealth>().MaxHP;
				Console.WriteLine($"HARNESS result {name}={health}" + (a.IsDead ? "" : $" at={a.Location} z={a.CenterPosition.Z} doing={a.CurrentActivity?.GetType().Name}"));
			}
		}
	}
}
