using System;
using System.Collections.Generic;
using System.Linq;
using OpenRA.Mods.Common;
using OpenRA.Mods.Common.Traits;
using OpenRA.Traits;

namespace OpenRA.Mods.Ezd.Traits
{
	[TraitLocation(SystemActors.Player)]
	[Desc("Gives computer players a fixed plan for the things random base building rarely reaches:",
		"technology, a working economy, aircraft and ships.")]
	public class EzdBotModuleInfo : ConditionalTraitInfo
	{
		[Desc("Buildings to construct in this order, as actor:count. An entry that cannot be built yet is skipped.",
			"The base builder module places them.")]
		public readonly string[] Buildings = Array.Empty<string>();

		[Desc("Units to keep in service, as actor:count.")]
		public readonly Dictionary<string, int> Units = new();

		public readonly HashSet<string> HarvesterTypes = new();
		public readonly HashSet<string> RefineryTypes = new();
		public readonly int HarvestersPerRefinery = 2;
		public readonly int MaximumHarvesters = 7;

		[Desc("Buildings from Buildings that need open water next to the base.")]
		public readonly HashSet<string> NavalBuildings = new();

		public readonly HashSet<string> ConstructionYardTypes = new();
		public readonly int MaxBaseRadius = 20;

		[Desc("Below this cash, random unit production waits while a planned building or harvester is paid for.")]
		public readonly int SaveBelowCash = 1500;

		[Desc("Do not save if the army is smaller than this.")]
		public readonly int MinimumArmy = 10;

		public readonly int Interval = 7;

		public override object Create(ActorInitializer init) { return new EzdBotModule(init.Self, this); }
	}

	public class EzdBotModule : ConditionalTrait<EzdBotModuleInfo>, IBotTick, IBotRequestPauseUnitProduction
	{
		// Long enough for an order to take effect before the same thing is ordered again.
		const int OrderCooldown = 50;

		// A building that was cancelled for want of room is not retried at once.
		const int BuildingRetry = 1500;

		readonly World world;
		readonly Player player;
		readonly (string Name, int Count)[] buildings;
		readonly Dictionary<string, int> retryAt = new();
		PlayerResources resources;
		PowerManager power;
		int ticks;
		bool saving;

		bool IBotRequestPauseUnitProduction.PauseUnitProduction => !IsTraitDisabled && saving;

		public EzdBotModule(Actor self, EzdBotModuleInfo info)
			: base(info)
		{
			world = self.World;
			player = self.Owner;
			buildings = info.Buildings.Select(b => b.Split(':')).Select(b => (b[0], int.Parse(b[1]))).ToArray();
		}

		protected override void Created(Actor self)
		{
			resources = self.Trait<PlayerResources>();
			power = self.TraitOrDefault<PowerManager>();
		}

		void IBotTick.BotTick(IBot bot)
		{
			if (++ticks % Info.Interval != 0)
				return;

			var owned = world.Actors
				.Where(a => a.Owner == player && !a.IsDead && a.Info.HasTraitInfo<BuildableInfo>())
				.ToList();
			var queues = player.PlayerActor.TraitsImplementing<ProductionQueue>()
				.Concat(owned.SelectMany(a => a.TraitsImplementing<ProductionQueue>()))
				.Where(q => q.Enabled)
				.ToList();
			var counts = owned.Select(a => a.Info.Name)
				.Concat(queues.SelectMany(q => q.AllQueued()).Select(i => i.Item))
				.GroupBy(n => n)
				.ToDictionary(g => g.Key, g => g.Count());

			int Count(string name) => counts.GetValueOrDefault(name);

			var army = owned.Count(a => a.Info.HasTraitInfo<AttackBaseInfo>() && !a.Info.HasTraitInfo<BuildingInfo>());

			// No construction yard, no plan.
			if (!owned.Any(a => Info.ConstructionYardTypes.Contains(a.Info.Name)))
			{
				saving = false;
				return;
			}

			var planned = BuildNext(bot, queues, Count);

			var refineries = Info.RefineryTypes.Sum(Count);
			var harvesters = Info.HarvesterTypes.Sum(Count);
			var shortOfHarvesters = harvesters < Math.Min(Info.MaximumHarvesters, refineries * Info.HarvestersPerRefinery);
			if (shortOfHarvesters)
				Train(bot, queues, Info.HarvesterTypes.OrderBy(Count));

			saving = army >= Info.MinimumArmy && resources.GetCashAndResources() < Info.SaveBelowCash &&
				(planned || shortOfHarvesters);

			// One order per unit type and pass, so several queues fill up over successive passes.
			foreach (var unit in Info.Units)
				if (Count(unit.Key) < unit.Value && HasRoom(unit.Key, Count))
					Train(bot, queues, new[] { unit.Key });
		}

		// Aircraft that rearm need somewhere to do it.
		bool HasRoom(string name, Func<string, int> count)
		{
			var actor = world.Map.Rules.Actors[name];
			var rearm = actor.TraitInfoOrDefault<RearmableInfo>();
			return !actor.HasTraitInfo<AircraftInfo>() || rearm == null || count(name) < rearm.RearmActors.Sum(count);
		}

		void Train(IBot bot, List<ProductionQueue> queues, IEnumerable<string> names)
		{
			foreach (var name in names)
			{
				if (retryAt.GetValueOrDefault(name) > world.WorldTick)
					continue;

				var queue = queues.FirstOrDefault(q => !q.AllQueued().Any() && q.BuildableItems().Any(a => a.Name == name));
				if (queue == null)
					continue;

				retryAt[name] = world.WorldTick + OrderCooldown;
				bot.QueueOrder(Order.StartProduction(queue.Actor, name, 1));
				return;
			}
		}

		/// <summary>Returns true while a planned building is being paid for or is about to be.</summary>
		bool BuildNext(IBot bot, List<ProductionQueue> queues, Func<string, int> count)
		{
			foreach (var queue in queues.Where(q => q.Info.Type == "Building"))
			{
				var current = queue.AllQueued().FirstOrDefault();
				if (current != null)
					return buildings.Any(b => b.Name == current.Item);

				// The base builder deals with a power shortage first.
				if (power != null && power.ExcessPower < 0)
					return false;

				var buildable = queue.BuildableItems().Select(a => a.Name).ToHashSet();
				foreach (var (name, wanted) in buildings)
				{
					if (count(name) >= wanted || !buildable.Contains(name) || retryAt.GetValueOrDefault(name) > world.WorldTick)
						continue;

					if (Info.NavalBuildings.Contains(name) && !CanPlace(name))
					{
						retryAt[name] = world.WorldTick + BuildingRetry;
						continue;
					}

					// If it comes back unbuilt there was no room for it.
					retryAt[name] = world.WorldTick + BuildingRetry;
					bot.QueueOrder(Order.StartProduction(queue.Actor, name, 1));
					return true;
				}
			}

			return false;
		}

		bool CanPlace(string name)
		{
			var actor = world.Map.Rules.Actors[name];
			var building = actor.TraitInfo<BuildingInfo>();
			return world.Actors
				.Where(a => a.Owner == player && !a.IsDead && Info.ConstructionYardTypes.Contains(a.Info.Name))
				.Any(yard => world.Map.FindTilesInAnnulus(yard.Location, 2, Info.MaxBaseRadius)
					.Any(c => world.CanPlaceBuilding(c, actor, building, null) && building.IsCloseEnoughToBase(world, player, actor, c)));
		}
	}
}
