using System;
using System.Collections.Generic;
using System.Linq;
using OpenRA.Mods.Common;
using OpenRA.Mods.Common.Traits;
using OpenRA.Traits;

namespace OpenRA.Mods.Ezd.Traits
{
	[TraitLocation(SystemActors.Player)]
	[Desc("Prints what a computer player built and which powers it used. Only for test maps.")]
	public class BotReportInfo : TraitInfo
	{
		[Desc("Ticks between reports.")]
		public readonly int ReportInterval = 1500;

		[Desc("Also report on this tick, so that a run ending between two intervals is covered.")]
		public readonly int FinalTick = 0;

		[Desc("Milliseconds per world tick, to run test matches faster than real time. 0 keeps the game speed.")]
		public readonly int Timestep = 0;

		public override object Create(ActorInitializer init) { return new BotReport(init.Self, this); }
	}

	public class BotReport : IWorldLoaded, ITick, IResolveOrder
	{
		readonly BotReportInfo info;
		readonly Player player;
		readonly SortedDictionary<string, int> built = new(StringComparer.Ordinal);
		readonly SortedDictionary<string, int> powers = new(StringComparer.Ordinal);

		public BotReport(Actor self, BotReportInfo info)
		{
			this.info = info;
			player = self.Owner;
		}

		void IWorldLoaded.WorldLoaded(World w, Graphics.WorldRenderer wr)
		{
			if (info.Timestep > 0)
				typeof(World).GetField(nameof(World.Timestep)).SetValue(w, info.Timestep);

			if (!player.IsBot)
				return;

			w.ActorAdded += a =>
			{
				if (a.Owner == player && a.Info.HasTraitInfo<BuildableInfo>())
					built[a.Info.Name] = built.GetValueOrDefault(a.Info.Name) + 1;
			};
		}

		void IResolveOrder.ResolveOrder(Actor self, Order order)
		{
			if (!player.IsBot || !self.Trait<SupportPowerManager>().Powers.TryGetValue(order.OrderString, out var power) || power.Instances.Count == 0)
				return;

			var name = power.Info.OrderName;
			powers[name] = powers.GetValueOrDefault(name) + 1;
			Console.WriteLine($"BOT {player.InternalName} tick={self.World.WorldTick} power {name}");
		}

		void ITick.Tick(Actor self)
		{
			var tick = self.World.WorldTick;
			if (!player.IsBot || (tick % info.ReportInterval != 0 && tick != info.FinalTick))
				return;

			var resources = self.Trait<PlayerResources>();
			var power = self.Trait<PowerManager>();
			var buildings = self.World.Actors
				.Where(a => a.Owner == player && a.IsInWorld && a.Info.HasTraitInfo<BuildingInfo>())
				.ToList();

			var queues = self.TraitsImplementing<ProductionQueue>().Where(q => q.Enabled).Select(q =>
				$"{q.Info.Type}[{string.Join("+", q.AllQueued().Select(i => i.Item))}|{q.BuildableItems().Count()}]");

			var water = self.World.ActorsHavingTrait<GivesBuildableArea>().Any(a => a.Owner == player) &&
				AIUtils.IsAreaAvailable<GivesBuildableArea>(self.World, player, self.World.Map, 8, new HashSet<string> { "Water" });

			Console.WriteLine($"BOT {player.InternalName} {player.Faction.InternalName} tick={tick} state={player.WinState} " +
				$"cash={resources.GetCashAndResources()} earned={resources.Earned} power={power.ExcessPower} water={water}");
			Console.WriteLine($"BOT {player.InternalName} has {Count(buildings.Select(a => a.Info.Name))}");
			Console.WriteLine($"BOT {player.InternalName} queues {string.Join(" ", queues)}");
			Console.WriteLine($"BOT {player.InternalName} built {string.Join(",", built.Select(p => $"{p.Key}:{p.Value}"))}");
			Console.WriteLine($"BOT {player.InternalName} used {string.Join(",", powers.Select(p => $"{p.Key}:{p.Value}"))}");
			Console.WriteLine($"BOT {player.InternalName} ready " + string.Join(",", self.Trait<SupportPowerManager>().Powers.Values
				.Where(p => p.Instances.Count > 0 && !p.Disabled)
				.Select(p => $"{p.Info.OrderName}:{(p.Ready ? "ready" : "charging")}")));
		}

		static string Count(IEnumerable<string> names)
		{
			return string.Join(",", names.GroupBy(n => n).OrderBy(g => g.Key, StringComparer.Ordinal).Select(g => $"{g.Key}:{g.Count()}"));
		}
	}
}
