using System.Collections.Generic;
using System.Linq;
using OpenRA.Mods.Common.Traits;
using OpenRA.Traits;

namespace OpenRA.Mods.Ezd.Cyber
{
	[TraitLocation(SystemActors.Player)]
	[Desc("Each player's side of cyber warfare: network, bandwidth, trace and the attacks running against them.")]
	public class CyberStateInfo : TraitInfo, Requires<TechTreeInfo>, Requires<PlayerResourcesInfo>
	{
		public readonly int MaxBandwidth = 200;

		public readonly int MaxTrace = 100;

		[Desc("Ticks for one point of trace to fade.")]
		public readonly int TraceDecayInterval = 25;

		[Desc("How long a Cyber Command stays revealed after a full trace.")]
		public readonly int RevealTicks = 750;

		[Desc("How long attacks are locked after a full trace.")]
		public readonly int LockoutTicks = 1500;

		[Desc("A linked factory gains one extra build step every this many ticks.")]
		public readonly int ProductionBonusInterval = 5;

		public readonly int WormDuration = 1500;

		[Desc("Prerequisite of players with stronger cyber defence.")]
		public readonly string DefenceBonus = "bonus.sweden";

		[Desc("Percentage of the normal duration that attacks last against them.")]
		public readonly int DefenceDuration = 70;

		[Desc("Percentage of the normal trace their attackers gain.")]
		public readonly int DefenceTrace = 150;

		[Desc("Prerequisite of players with better intelligence.")]
		public readonly string IntelligenceBonus = "bonus.england";

		[Desc("Percentage of the normal trace they gain when attacking.")]
		public readonly int IntelligenceTrace = 75;

		[FluentReference]
		public readonly string TracedNotification = "notification-cyber-traced";

		[FluentReference]
		public readonly string AttackerFoundNotification = "notification-cyber-attacker-found";

		public override object Create(ActorInitializer init) { return new CyberState(init.Self, this); }
	}

	public class CyberState : ITick, ISync
	{
		public readonly CyberStateInfo Info;
		readonly Actor self;
		readonly Player player;
		TechTree techTree;
		PlayerResources resources;

		[Sync]
		public int Bandwidth;

		[Sync]
		public int Trace;

		[Sync]
		public int LockoutTicks;

		[Sync]
		public int DdosTicks;

		[Sync]
		public int BlackoutTicks;

		[Sync]
		public int LockdownTicks;

		// Traces that reveal this player's enemies.
		readonly List<(object Key, int Expires)> reveals = new();

		public CyberState(Actor self, CyberStateInfo info)
		{
			Info = info;
			this.self = self;
			player = self.Owner;
		}

		TechTree TechTree => techTree ??= self.Trait<TechTree>();

		public bool HasDefenceBonus => TechTree.HasPrerequisites(new[] { Info.DefenceBonus });
		public bool HasIntelligenceBonus => TechTree.HasPrerequisites(new[] { Info.IntelligenceBonus });

		public bool Shielded => self.World.ActorsWithTrait<CyberUpgradeHost>().Any(h =>
			h.Actor.Owner == player && h.Actor.IsInWorld && !h.Actor.IsDead && !h.Trait.IsTraitDisabled && h.Trait.Installed);

		/// <summary>How long an attack against this player lasts.</summary>
		public int Defended(int ticks) { return HasDefenceBonus ? ticks * Info.DefenceDuration / 100 : ticks; }

		/// <summary>Removes every running attack against this player.</summary>
		public void Purge()
		{
			DdosTicks = BlackoutTicks = 0;
			foreach (var a in self.World.ActorsWithTrait<CyberAffected>())
			{
				if (a.Trait.HijackedFrom == player && !a.Actor.IsDead)
				{
					// Clear the temporary owner's timer too, so it cannot later revoke a new order.
					a.Actor.CancelActivity();
					a.Actor.Trait<TemporaryOwnerManager>().ChangeOwner(a.Actor, player, 0);
				}

				if (a.Actor.Owner != player)
					continue;

				a.Trait.RansomTicks = 0;
				a.Trait.SpoofTicks = 0;
				a.Trait.CureWorm(0);
			}
		}

		/// <summary>Infects every building this player has on the network.</summary>
		public void SlowLinkedBuildings()
		{
			foreach (var (_, affected) in OwnBuildings())
				if (affected.Linked)
					affected.Infect(Defended(Info.WormDuration));
		}

		/// <summary>Raises this player's trace meter after attacking <paramref name="victim"/>.</summary>
		public void AddTrace(Player victim, int amount)
		{
			var victimState = victim.PlayerActor.Trait<CyberState>();
			if (victimState.HasDefenceBonus)
				amount = amount * Info.DefenceTrace / 100;

			if (HasIntelligenceBonus)
				amount = amount * Info.IntelligenceTrace / 100;

			Trace += amount;
			if (Trace >= Info.MaxTrace)
				TracedBy(victim);
		}

		/// <summary>Reveals this player's Cyber Command to the victim and locks further attacks.</summary>
		public void TracedBy(Player victim)
		{
			Trace = 0;
			LockoutTicks = Info.LockoutTicks;

			var victimState = victim.PlayerActor.Trait<CyberState>();
			foreach (var c in self.World.ActorsWithTrait<CyberCommand>())
			{
				if (c.Actor.Owner != player || !c.Actor.IsInWorld)
					continue;

				var key = new object();
				var cells = Shroud.ProjectedCellsInRange(self.World.Map, c.Actor.Location, WDist.FromCells(4)).ToArray();
				victim.Shroud.AddSource(key, Shroud.SourceType.Visibility, cells);
				victimState.reveals.Add((key, self.World.WorldTick + Info.RevealTicks));
			}

			TextNotificationsManager.AddTransientLine(player, Info.TracedNotification);
			TextNotificationsManager.AddTransientLine(victim, Info.AttackerFoundNotification);
		}

		void ITick.Tick(Actor self)
		{
			var tick = self.World.WorldTick;
			if (LockoutTicks > 0)
				LockoutTicks--;

			if (DdosTicks > 0)
				DdosTicks--;

			if (BlackoutTicks > 0)
				BlackoutTicks--;

			if (LockdownTicks > 0)
				LockdownTicks--;

			if (Trace > 0 && tick % Info.TraceDecayInterval == 0)
				Trace--;

			TickReveals(tick);

			if (player.NonCombatant || player.WinState == WinState.Lost)
				return;

			if (tick % 10 == 0)
				UpdateNetwork();

			if (tick % 25 == 0)
				GenerateBandwidth();

			if (tick % Info.ProductionBonusInterval == 0)
				SpeedUpProduction();
		}

		void TickReveals(int tick)
		{
			for (var i = reveals.Count - 1; i >= 0; i--)
			{
				if (reveals[i].Expires > tick)
					continue;

				player.Shroud.RemoveSource(reveals[i].Key);
				reveals.RemoveAt(i);
			}
		}

		IEnumerable<(Actor Actor, CyberAffected Trait)> OwnBuildings()
		{
			return self.World.ActorsWithTrait<CyberAffected>()
				.Where(a => a.Actor.Owner == player && a.Actor.IsInWorld && !a.Actor.IsDead && a.Actor.Info.HasTraitInfo<BuildingInfo>())
				.Select(a => (a.Actor, a.Trait));
		}

		static bool InRange(Actor node, CyberNode trait, Actor other)
		{
			return (node.CenterPosition - other.CenterPosition).HorizontalLengthSquared <= trait.Info.Range.LengthSquared;
		}

		void UpdateNetwork()
		{
			var nodes = self.World.ActorsWithTrait<CyberNode>()
				.Where(n => n.Actor.Owner == player && n.Actor.IsInWorld && !n.Actor.IsDead)
				.ToList();

			foreach (var n in nodes)
				n.Trait.Connected = Online(n.Actor, n.Trait);

			var connected = nodes.Where(n => n.Trait.Connected).ToList();
			foreach (var (actor, affected) in OwnBuildings())
				affected.Linked = connected.Any(n => InRange(n.Actor, n.Trait, actor));
		}

		static bool Online(Actor a, CyberNode node)
		{
			var affected = a.TraitOrDefault<CyberAffected>();
			return !node.IsTraitDisabled && (affected == null || !affected.Ransomed);
		}

		void GenerateBandwidth()
		{
			var amount = 0;
			foreach (var g in self.World.ActorsWithTrait<CyberBandwidth>())
			{
				if (g.Actor.Owner != player || !g.Actor.IsInWorld || g.Trait.IsTraitDisabled)
					continue;

				var affected = g.Actor.TraitOrDefault<CyberAffected>();
				if (affected != null && affected.Ransomed)
					continue;

				if (g.Trait.Info.RequiresLink && (affected == null || !affected.Linked))
					continue;

				amount += g.Trait.Info.Amount;
			}

			Bandwidth = System.Math.Min(Info.MaxBandwidth, Bandwidth + amount);
		}

		void SpeedUpProduction()
		{
			resources ??= self.Trait<PlayerResources>();
			var producers = self.World.ActorsWithTrait<Production>()
				.Where(p => p.Actor.Owner == player && p.Actor.IsInWorld && !p.Trait.IsTraitDisabled && !p.Trait.IsTraitPaused)
				.Where(p => p.Actor.TraitOrDefault<CyberAffected>() is { Linked: true, Infected: false })
				.ToList();

			if (producers.Count == 0)
				return;

			foreach (var queue in self.TraitsImplementing<ProductionQueue>())
			{
				var item = queue.Enabled ? queue.CurrentItem() : null;
				if (item != null && item.Started && !item.Done && producers.Any(p => p.Trait.Info.Produces.Contains(queue.Info.Type)))
					item.Tick(resources);
			}
		}
	}
}
