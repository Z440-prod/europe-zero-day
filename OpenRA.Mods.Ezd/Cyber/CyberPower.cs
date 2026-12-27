using System.Collections.Generic;
using System.Linq;
using OpenRA.Mods.Common.Traits;
using OpenRA.Traits;

namespace OpenRA.Mods.Ezd.Cyber
{
	public enum CyberAction { GridAttack, Ransomware, Takeover, Lockdown }

	[Desc("A support power that attacks or defends over the network.")]
	public class CyberPowerInfo : SupportPowerInfo
	{
		[FieldLoader.Require]
		public readonly CyberAction Action = CyberAction.GridAttack;

		[Desc("Bandwidth spent per use.")]
		public readonly int Bandwidth = 0;

		[Desc("Trace gained per use.")]
		public readonly int Trace = 0;

		[Desc("Effect length in ticks.")]
		public readonly int Duration = 0;

		[Desc("Effect length in ticks if the victim has a cyber shield (grid attack, ransomware).")]
		public readonly int DefendedDuration = 0;

		[Desc("Ticks a grid attack blacks out power plants. A cyber shield prevents it.")]
		public readonly int BlackoutDuration = 0;

		[Desc("Ticks a drone takeover spoofs the navigation of the units it cannot steal.")]
		public readonly int SpoofDuration = 0;

		[Desc("Radius of area attacks.")]
		public readonly WDist Radius = WDist.FromCells(6);

		[FluentReference]
		public readonly string NoTargetNotification = "notification-cyber-no-target";

		[FluentReference]
		public readonly string AttackedNotification = "notification-cyber-attacked";

		[FluentReference]
		public readonly string BlockedNotification = "notification-cyber-blocked";

		public override object Create(ActorInitializer init) { return new CyberPower(init.Self, this); }
	}

	public class CyberPower : SupportPower
	{
		public readonly CyberPowerInfo CyberInfo;

		public CyberPower(Actor self, CyberPowerInfo info)
			: base(self, info)
		{
			CyberInfo = info;
		}

		public override SupportPowerInstance CreateInstance(string key, SupportPowerManager manager)
		{
			return new CyberPowerInstance(key, CyberInfo, manager);
		}

		/// <summary>Finds what an order would hit. Null means the order is refused and nothing is spent.</summary>
		List<Actor> Targets(Actor self, Order order)
		{
			var info = CyberInfo;
			var attacker = self.Owner;
			var world = self.World;

			if (info.Action == CyberAction.Lockdown)
				return new List<Actor>();

			if (order.Target.Type == TargetType.Invalid)
				return null;

			var cell = world.Map.CellContaining(order.Target.CenterPosition);
			if (!world.Map.Contains(cell) || !attacker.Shroud.IsExplored(cell))
				return null;

			bool Enemy(Actor a) => a.IsInWorld && !a.IsDead && !a.Owner.NonCombatant &&
				attacker.RelationshipWith(a.Owner) == PlayerRelationship.Enemy && a.TraitOrDefault<CyberAffected>() != null;

			var centre = world.Map.CenterOfCell(cell);
			if (info.Action == CyberAction.Takeover)
			{
				var units = world.FindActorsInCircle(centre, info.Radius)
					.Where(a => Enemy(a) && (Stealable(a) || a.Trait<CyberAffected>().CanBeSpoofed))
					.OrderBy(a => a.ActorID)
					.ToList();

				return units.Count > 0 ? units : null;
			}

			var building = world.ActorMap.GetActorsAt(cell)
				.Concat(world.FindActorsInCircle(centre, WDist.FromCells(3))
					.OrderBy(a => (a.CenterPosition - centre).HorizontalLengthSquared)
					.ThenBy(a => a.ActorID))
				.FirstOrDefault(a => Enemy(a) && a.Info.HasTraitInfo<BuildingInfo>());

			return building == null ? null : new List<Actor> { building };
		}

		// A scripted flyby is a drone for air defence, but cannot take orders or change owner.
		static bool Stealable(Actor a)
		{
			return a.Info.HasTraitInfo<TemporaryOwnerManagerInfo>() &&
				a.Info.TraitInfos<TargetableInfo>().Any(t => t.TargetTypes.Contains("Drone"));
		}

		public bool CanActivate(Actor self, Order order) { return Targets(self, order) != null; }

		public override void Activate(Actor self, Order order, SupportPowerManager manager)
		{
			var targets = Targets(self, order);
			if (targets == null)
				return;

			base.Activate(self, order, manager);

			var info = CyberInfo;
			var player = self.Owner;
			var state = player.PlayerActor.Trait<CyberState>();
			state.Bandwidth -= info.Bandwidth;

			if (info.Action == CyberAction.Lockdown)
			{
				state.Purge();
				state.LockdownTicks = info.Duration;
				return;
			}

			var victim = targets[0].Owner;
			var victimState = victim.PlayerActor.Trait<CyberState>();

			if (targets[0].TraitOrDefault<CyberDecoy>() is { } decoy && victimState.Shielded && !decoy.ExposedTo(player))
			{
				// Fooled once: this cyber centre cannot trap the same enemy again.
				decoy.Expose(player);
				state.TracedBy(victim);
				return;
			}

			state.AddTrace(victim, info.Trace);

			if (info.Action != CyberAction.Takeover)
			{
				if (victimState.LockdownTicks > 0)
				{
					TextNotificationsManager.AddTransientLine(player, info.BlockedNotification);
					return;
				}

				TextNotificationsManager.AddTransientLine(victim, info.AttackedNotification);
			}

			var shield = victimState.Shielded;
			var duration = victimState.Defended(shield ? info.DefendedDuration : info.Duration);
			switch (info.Action)
			{
				case CyberAction.GridAttack:
					victimState.DdosTicks = duration;
					if (!shield)
						victimState.BlackoutTicks = victimState.Defended(info.BlackoutDuration);
					break;

				case CyberAction.Ransomware:
					targets[0].Trait<CyberAffected>().RansomTicks = duration;
					if (!shield)
						victimState.SlowLinkedBuildings();
					break;

				case CyberAction.Takeover:
					foreach (var owner in targets.Select(a => a.Owner).Distinct())
						TextNotificationsManager.AddTransientLine(owner, info.AttackedNotification);

					foreach (var unit in targets)
					{
						var owner = unit.Owner.PlayerActor.Trait<CyberState>();
						if (owner.LockdownTicks > 0 || owner.Shielded)
							continue;

						var affected = unit.Trait<CyberAffected>();
						if (!Stealable(unit))
						{
							affected.SpoofTicks = owner.Defended(info.SpoofDuration);
							continue;
						}

						unit.CancelActivity();
						affected.HijackedFrom ??= unit.Owner;
						unit.Trait<TemporaryOwnerManager>().ChangeOwner(unit, player, owner.Defended(info.Duration));
					}

					break;
			}
		}
	}

	public class CyberPowerInstance : SupportPowerInstance
	{
		readonly CyberPowerInfo info;

		public CyberPowerInstance(string key, CyberPowerInfo info, SupportPowerManager manager)
			: base(key, info, manager)
		{
			this.info = info;
		}

		CyberState State => Manager.Self.Trait<CyberState>();

		/// <summary>Ticks this power must still wait for bandwidth or the end of a trace lockout.</summary>
		int Hold
		{
			get
			{
				var attack = info.Trace > 0;
				if (attack && State.LockoutTicks > 0)
					return State.LockoutTicks;

				return State.Bandwidth < info.Bandwidth ? 1 : 0;
			}
		}

		public override void Tick()
		{
			base.Tick();

			if (!Active)
				return;

			var hold = Hold;
			if (hold > 0)
				remainingSubTicks = System.Math.Max(remainingSubTicks, System.Math.Min(hold, System.Math.Max(1, TotalTicks)) * 100);
		}

		public override void Activate(Order order)
		{
			if (!Ready || Hold > 0)
				return;

			var power = Instances.Where(i => !i.IsTraitPaused && !i.IsTraitDisabled)
				.Cast<CyberPower>()
				.FirstOrDefault(p => p.CanActivate(p.Self, order));

			// Refused orders cost nothing and leave the power ready.
			if (power == null)
			{
				TextNotificationsManager.AddTransientLine(Manager.Self.Owner, info.NoTargetNotification);
				return;
			}

			power.Activate(power.Self, order, Manager);
			ResetTimer();
			notifiedCharging = false;
		}

		public override string IconOverlayTextOverride()
		{
			if (!Active || Instances.Count == 0)
				return null;

			if (info.Trace > 0 && State.LockoutTicks > 0)
				return $"TRACED {State.LockoutTicks / 25}s";

			return State.Bandwidth < info.Bandwidth ? $"{State.Bandwidth}/{info.Bandwidth} BW" : null;
		}

		public override string TooltipTimeTextOverride()
		{
			// A power that costs nothing keeps the ordinary charge time.
			if (info.Bandwidth == 0 && info.Trace == 0)
				return null;

			return $"Bandwidth {State.Bandwidth}/{info.Bandwidth}  Trace {State.Trace}%";
		}
	}
}
