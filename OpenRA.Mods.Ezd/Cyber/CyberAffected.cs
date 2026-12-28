using System.Collections.Generic;
using System.Linq;
using OpenRA.Graphics;
using OpenRA.Mods.Common.Graphics;
using OpenRA.Mods.Common.Traits;
using OpenRA.Traits;

namespace OpenRA.Mods.Ezd.Cyber
{
	[Desc("Lets cyber attacks affect this actor. Only the conditions that are set are granted.")]
	public class CyberAffectedInfo : TraitInfo
	{
		[GrantedConditionReference]
		[Desc("Granted while linked to a working network and not infected.")]
		public readonly string LinkedCondition = null;

		[GrantedConditionReference]
		public readonly string RansomCondition = null;

		[GrantedConditionReference]
		public readonly string WormCondition = null;

		[GrantedConditionReference]
		[Desc("Granted during half of every WormStallInterval while infected, to halve production.")]
		public readonly string WormStallCondition = null;

		[GrantedConditionReference]
		public readonly string DdosCondition = null;

		[GrantedConditionReference]
		public readonly string BlackoutCondition = null;

		[GrantedConditionReference]
		public readonly string SpoofCondition = null;

		public readonly int WormStallInterval = 50;

		public override object Create(ActorInitializer init) { return new CyberAffected(this); }
	}

	public class CyberAffected : ITick, ISync, IRenderAnnotations, INotifyOwnerChanged
	{
		readonly CyberAffectedInfo info;
		int linkedToken = Actor.InvalidConditionToken;
		int ransomToken = Actor.InvalidConditionToken;
		int wormToken = Actor.InvalidConditionToken;
		int stallToken = Actor.InvalidConditionToken;
		int ddosToken = Actor.InvalidConditionToken;
		int blackoutToken = Actor.InvalidConditionToken;
		int spoofToken = Actor.InvalidConditionToken;

		[Sync]
		public bool Linked;

		[Sync]
		public int RansomTicks;

		[Sync]
		public int WormTicks;

		[Sync]
		public int WormImmuneTicks;

		[Sync]
		public int SpoofTicks;

		[Sync]
		public Player HijackedFrom;

		void INotifyOwnerChanged.OnOwnerChanged(Actor self, Player oldOwner, Player newOwner)
		{
			if (newOwner != HijackedFrom)
				return;

			HijackedFrom = null;

			// A drone that returns to a player who is out would go on fighting for nobody.
			if (newOwner.WinState == WinState.Lost)
				self.World.AddFrameEndTask(_ => { if (!self.IsDead) self.Kill(self); });
		}

		public CyberAffected(CyberAffectedInfo info) { this.info = info; }

		public bool Ransomed => RansomTicks > 0;
		public bool Infected => WormTicks > 0;
		public bool CanBeSpoofed => info.SpoofCondition != null;

		public void Infect(int ticks)
		{
			if (WormTicks == 0 && WormImmuneTicks == 0)
				WormTicks = ticks;
		}

		public void CureWorm(int immunity)
		{
			WormTicks = 0;
			WormImmuneTicks = immunity;
		}

		void ITick.Tick(Actor self)
		{
			if (RansomTicks > 0)
				RansomTicks--;

			// An engineer next to the building unlocks it and removes the worm.
			if ((Ransomed || Infected) && self.World.WorldTick % 5 == 0 && self.World.ActorsWithTrait<CyberCleaner>().Any(c =>
				c.Actor.IsInWorld && !c.Actor.IsDead && c.Actor.Owner.IsAlliedWith(self.Owner) &&
				NextTo(self, c.Actor, c.Trait.Info.Range)))
			{
				RansomTicks = 0;
				WormTicks = 0;
			}

			if (SpoofTicks > 0)
				SpoofTicks--;

			if (WormImmuneTicks > 0)
				WormImmuneTicks--;

			if (WormTicks > 0 && --WormTicks == 0)
				WormImmuneTicks = 750;

			var state = self.Owner.PlayerActor.TraitOrDefault<CyberState>();
			if (state == null)
				return;

			Set(self, info.LinkedCondition, ref linkedToken, Linked && !Infected);
			Set(self, info.RansomCondition, ref ransomToken, Ransomed);
			Set(self, info.WormCondition, ref wormToken, Infected);
			Set(self, info.WormStallCondition, ref stallToken,
				Infected && self.World.WorldTick % info.WormStallInterval < info.WormStallInterval / 2);
			Set(self, info.DdosCondition, ref ddosToken, state.DdosTicks > 0);
			Set(self, info.BlackoutCondition, ref blackoutToken, state.BlackoutTicks > 0);
			Set(self, info.SpoofCondition, ref spoofToken, SpoofTicks > 0);
		}

		// Measured from the nearest part of the building, so large buildings can be reached from any side.
		static bool NextTo(Actor building, Actor other, WDist range)
		{
			return building.OccupiesSpace.OccupiedCells().Any(c =>
				(building.World.Map.CenterOfCell(c.Cell) - other.CenterPosition).HorizontalLengthSquared <= range.LengthSquared);
		}

		static void Set(Actor self, string condition, ref int token, bool active)
		{
			if (string.IsNullOrEmpty(condition) || active == (token != Actor.InvalidConditionToken))
				return;

			token = active ? self.GrantCondition(condition) : self.RevokeCondition(token);
		}

		// Display only: which buildings are locked or infected.
		IEnumerable<IRenderable> IRenderAnnotations.RenderAnnotations(Actor self, WorldRenderer wr)
		{
			if (Ransomed || Infected)
				yield return new TextAnnotationRenderable(Game.Renderer.Fonts["TinyBold"], self.CenterPosition, 0, Primitives.Color.Red,
					Ransomed ? $"LOCKED {RansomTicks / 25}s" : "WORM");
		}

		bool IRenderAnnotations.SpatiallyPartitionable => true;
	}
}
