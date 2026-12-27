using System.Collections.Generic;
using System.Linq;
using OpenRA.Graphics;
using OpenRA.Mods.Common.Graphics;
using OpenRA.Mods.Common.Traits;
using OpenRA.Traits;

namespace OpenRA.Mods.Ezd.Cyber
{
	[Desc("A network hub: links the owner's buildings close by into the network.")]
	public class CyberNodeInfo : ConditionalTraitInfo
	{
		[Desc("Buildings this close to a working node are linked.")]
		public readonly WDist Range = WDist.FromCells(10);

		public override object Create(ActorInitializer init) { return new CyberNode(this); }
	}

	public class CyberNode : ConditionalTrait<CyberNodeInfo>, IRenderAnnotationsWhenSelected
	{
		/// <summary>Switched on and not ransomed. Maintained by CyberState.</summary>
		public bool Connected;

		public CyberNode(CyberNodeInfo info)
			: base(info) { }

		IEnumerable<IRenderable> IRenderAnnotationsWhenSelected.RenderAnnotations(Actor self, WorldRenderer wr)
		{
			if (!Connected || self.World.RenderPlayer != null && !self.Owner.IsAlliedWith(self.World.RenderPlayer))
				yield break;

			foreach (var other in self.World.ActorsWithTrait<CyberAffected>())
			{
				var a = other.Actor;
				if (a != self && a.Owner == self.Owner && a.IsInWorld && other.Trait.Linked &&
					(a.CenterPosition - self.CenterPosition).HorizontalLengthSquared <= Info.Range.LengthSquared)
					yield return new LineAnnotationRenderable(self.CenterPosition, a.CenterPosition, 1, self.Owner.Color);
			}
		}

		bool IRenderAnnotationsWhenSelected.SpatiallyPartitionable => false;
	}

	[Desc("Generates bandwidth for the owner.")]
	public class CyberBandwidthInfo : ConditionalTraitInfo
	{
		[Desc("Bandwidth per second.")]
		public readonly int Amount = 1;

		[Desc("Only generate while part of a network (the Cyber Centre).")]
		public readonly bool RequiresLink = false;

		public override object Create(ActorInitializer init) { return new CyberBandwidth(this); }
	}

	public class CyberBandwidth : ConditionalTrait<CyberBandwidthInfo>
	{
		public CyberBandwidth(CyberBandwidthInfo info)
			: base(info) { }
	}

	[Desc("The cyber shield bought from the sidebar. It installs itself into the owner's Cyber Centre and leaves the world.")]
	public class CyberUpgradeInfo : TraitInfo<CyberUpgrade> { }

	public class CyberUpgrade : INotifyCreated
	{
		void INotifyCreated.Created(Actor self)
		{
			self.World.AddFrameEndTask(w =>
			{
				var host = w.ActorsWithTrait<CyberUpgradeHost>()
					.Where(h => h.Actor.Owner == self.Owner && h.Actor.IsInWorld && !h.Actor.IsDead)
					.OrderBy(h => h.Actor.ActorID)
					.FirstOrDefault();

				host.Trait?.Install(host.Actor);
				self.Dispose();
			});
		}
	}

	[Desc("Holds the bought cyber shield. It is lost with this building and does nothing while it is disabled.",
		"Provides the prerequisite ezcyup.shield, which hides it from the sidebar.")]
	public class CyberUpgradeHostInfo : ConditionalTraitInfo, ITechTreePrerequisiteInfo
	{
		public const string Prerequisite = "ezcyup.shield";

		IEnumerable<string> ITechTreePrerequisiteInfo.Prerequisites(ActorInfo info) => new[] { Prerequisite };

		public override object Create(ActorInitializer init) { return new CyberUpgradeHost(this); }
	}

	public class CyberUpgradeHost : ConditionalTrait<CyberUpgradeHostInfo>, ITechTreePrerequisite, INotifyOwnerChanged, ISync
	{
		[Sync]
		public bool Installed { get; private set; }

		public CyberUpgradeHost(CyberUpgradeHostInfo info)
			: base(info) { }

		public IEnumerable<string> ProvidesPrerequisites =>
			Installed ? new[] { CyberUpgradeHostInfo.Prerequisite } : Enumerable.Empty<string>();

		public void Install(Actor self) { Set(self, true); }
		public void Uninstall(Actor self) { Set(self, false); }

		void Set(Actor self, bool value)
		{
			Installed = value;
			self.Owner.PlayerActor.Trait<TechTree>().ActorChanged(self);
		}

		// A captured Cyber Centre does not hand its shield to the captor.
		void INotifyOwnerChanged.OnOwnerChanged(Actor self, Player oldOwner, Player newOwner)
		{
			Installed = false;
			oldOwner.PlayerActor.Trait<TechTree>().Update();
			newOwner.PlayerActor.Trait<TechTree>().Update();
		}
	}

	[Desc("Removes ransomware from friendly buildings close by (engineers).")]
	public class CyberCleanerInfo : TraitInfo
	{
		public readonly WDist Range = new(2048);

		public override object Create(ActorInitializer init) { return new CyberCleaner(this); }
	}

	public class CyberCleaner
	{
		public readonly CyberCleanerInfo Info;

		public CyberCleaner(CyberCleanerInfo info) { Info = info; }
	}

	[Desc("Marks a building that hosts the owner's cyber attacks. It is what a full trace meter reveals.")]
	public class CyberCommandInfo : TraitInfo<CyberCommand> { }
	public class CyberCommand { }

	[Desc("With the cyber shield, the first attack each enemy aims at this building hits a decoy and traces them.",
		"An enemy that has scouted it first is not fooled.")]
	public class CyberDecoyInfo : TraitInfo
	{
		[Desc("An enemy unit this close learns where the real servers are.")]
		public readonly WDist ScoutRange = WDist.FromCells(4);

		public override object Create(ActorInitializer init) { return new CyberDecoy(init.Self, this); }
	}

	public class CyberDecoy : ITick, ISync
	{
		readonly CyberDecoyInfo info;
		readonly bool[] exposed;

		[Sync]
		int exposedMask;

		public CyberDecoy(Actor self, CyberDecoyInfo info)
		{
			this.info = info;
			exposed = new bool[self.World.Players.Length];
		}

		public bool ExposedTo(Player p) { return exposed[System.Array.IndexOf(p.World.Players, p)]; }

		public void Expose(Player p)
		{
			var i = System.Array.IndexOf(p.World.Players, p);
			exposed[i] = true;
			exposedMask |= 1 << i;
		}

		void ITick.Tick(Actor self)
		{
			if ((self.World.WorldTick + self.ActorID) % 10 != 0)
				return;

			// Without the shield there is no decoy to see through.
			if (self.Owner.PlayerActor.TraitOrDefault<CyberState>()?.Shielded != true)
				return;

			var scouts = self.World.FindActorsInCircle(self.CenterPosition, info.ScoutRange)
				.Where(a => a.Info.HasTraitInfo<IMoveInfo>() && !a.Owner.NonCombatant && !a.Owner.IsAlliedWith(self.Owner));

			foreach (var a in scouts)
				Expose(a.Owner);
		}
	}
}
