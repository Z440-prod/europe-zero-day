using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using OpenRA.Graphics;
using OpenRA.Mods.Common.Graphics;
using OpenRA.Mods.Common.Traits;
using OpenRA.Traits;

namespace OpenRA.Mods.Ezd.Traits
{
	[TraitLocation(SystemActors.Player)]
	[Desc("Earn ranks and shared support credits by destroying enemy equipment. Host the earned powers on Player.")]
	public class CommanderInfo : TraitInfo, ITechTreePrerequisiteInfo, Requires<TechTreeInfo>
	{
		internal static readonly string[] Ranks = { "ez.rank1", "ez.rank2", "ez.rank3", "ez.rank4", "ez.rank5" };

		[GrantedConditionReference]
		public readonly string CreditCondition = "ez-call";

		[FluentReference]
		public readonly string CreditNotification = "notification-ez-credit";

		[FluentReference]
		public readonly string DoctrineNotification = "notification-ez-doctrine";

		IEnumerable<string> ITechTreePrerequisiteInfo.Prerequisites(ActorInfo info) => Ranks;

		public override object Create(ActorInitializer init) { return new Commander(this); }
	}

	public class Commander : ITechTreePrerequisite, INotifyKilled, INotifySupportPower, ISync
	{
		const int CreditCost = 2000;
		readonly CommanderInfo info;

		[Sync]
		int experience;

		[Sync]
		int spent;

		int creditToken = Actor.InvalidConditionToken;

		public Commander(CommanderInfo info) { this.info = info; }

		public int Rank => Math.Min(CommanderInfo.Ranks.Length, experience / CreditCost);
		public int Available => experience / CreditCost - spent;
		public int ToNextCredit => CreditCost - experience % CreditCost;
		public IEnumerable<string> ProvidesPrerequisites => CommanderInfo.Ranks.Take(Rank);

		// Health dispatches this to the victim's player actor, passing the victim as self.
		void INotifyKilled.Killed(Actor self, AttackInfo e)
		{
			var killer = e.Attacker?.Owner;
			if (killer == null || killer.NonCombatant || self.Owner.NonCombatant ||
				killer.RelationshipWith(self.Owner) != PlayerRelationship.Enemy)
				return;

			var value = self.Info.TraitInfoOrDefault<ValuedInfo>()?.Cost ?? 0;
			if (value > 0)
				killer.PlayerActor.TraitOrDefault<Commander>()?.Reward(killer.PlayerActor, value);
		}

		internal bool Earn(int value)
		{
			var previous = Available;
			experience += value;
			return Available > previous;
		}

		void Reward(Actor player, int value)
		{
			var rank = Rank;
			if (!Earn(value))
				return;

			if (creditToken == Actor.InvalidConditionToken)
				creditToken = player.GrantCondition(info.CreditCondition);

			if (rank != Rank)
				RankUp(player);

			TextNotificationsManager.AddTransientLine(player.Owner,
				rank < 2 && Rank >= 2 ? info.DoctrineNotification : info.CreditNotification);
		}

		// The commander strikes share one slot: each rank replaces the one before it.
		static readonly string[] Strikes = { "EzPrecision", "EzGunrun", "EzElite" };
		static readonly FieldInfo Remaining =
			typeof(SupportPowerInstance).GetField("remainingSubTicks", BindingFlags.Instance | BindingFlags.NonPublic);

		static SupportPowerInstance Strike(Actor player)
		{
			var powers = player.Trait<SupportPowerManager>().Powers;
			return Strikes.Where(powers.ContainsKey).Select(k => powers[k]).FirstOrDefault(p => !p.Disabled);
		}

		// The new strike keeps the charge the old one had earned, so a promotion never costs time.
		static void RankUp(Actor player)
		{
			var before = Strike(player);
			var left = before == null ? 0 : (int)Remaining.GetValue(before);
			player.Trait<TechTree>().Update();

			var after = Strike(player);
			if (before != null && after != null && before != after)
				Remaining.SetValue(after, (int)((long)left * after.TotalTicks / before.TotalTicks));
		}

		void INotifySupportPower.Charged(Actor self) { }

		internal bool Spend()
		{
			if (Available == 0)
				return false;

			spent++;
			return true;
		}

		void INotifySupportPower.Activated(Actor self)
		{
			// Pause every other power immediately, including orders arriving in this same tick.
			if (Spend() && Available == 0)
				creditToken = self.RevokeCondition(creditToken);
		}
	}

	[Desc("Display the owner's commander rank and shared support credits above selected radar stations.")]
	public class CommanderStatusInfo : TraitInfo
	{
		[FluentReference("rank", "credits", "xp")]
		public readonly string StatusLabel = "label-ez-commander";

		public override object Create(ActorInitializer init) { return new CommanderStatus(this); }
	}

	public class CommanderStatus : IRenderAnnotationsWhenSelected
	{
		readonly CommanderStatusInfo info;

		public CommanderStatus(CommanderStatusInfo info) { this.info = info; }

		IEnumerable<IRenderable> IRenderAnnotationsWhenSelected.RenderAnnotations(Actor self, WorldRenderer wr)
		{
			if (self.Owner != self.World.RenderPlayer)
				yield break;

			var commander = self.Owner.PlayerActor.TraitOrDefault<Commander>();
			if (commander == null)
				yield break;

			var text = FluentProvider.GetMessage(info.StatusLabel,
				"rank", commander.Rank, "credits", commander.Available, "xp", commander.ToNextCredit);
			yield return new TextAnnotationRenderable(Game.Renderer.Fonts["TinyBold"],
				self.CenterPosition + new WVec(0, -1450, 0), 0, Primitives.Color.White, text);
		}

		bool IRenderAnnotationsWhenSelected.SpatiallyPartitionable => false;
	}

	sealed class TestCommanderCommand : IUtilityCommand
	{
		string IUtilityCommand.Name => "--test-commander";
		bool IUtilityCommand.ValidateArguments(string[] args) => args.Length == 1;

		[Desc("Check the commander rank thresholds, unlocks and support credit pool.")]
		void IUtilityCommand.Run(Utility utility, string[] args)
		{
			var commander = new Commander(new CommanderInfo());
			if (commander.Spend() || commander.Earn(1999) || commander.ToNextCredit != 1)
				throw new InvalidOperationException("Granted an early credit.");

			if (!commander.Earn(1) || !commander.Spend() || commander.Spend() || commander.Rank != 1)
				throw new InvalidOperationException("Spending changed rank or overspent the credit pool.");

			if (!commander.Earn(4200) || commander.Available != 2 || commander.ToNextCredit != 1800 ||
				!commander.ProvidesPrerequisites.SequenceEqual(new[] { "ez.rank1", "ez.rank2", "ez.rank3" }))
				throw new InvalidOperationException("Multi-rank unlocks or rollover failed.");

			if (!commander.Earn(5800) || commander.Rank != 5 || commander.Available != 5)
				throw new InvalidOperationException("Credits must continue past the final rank.");

			Console.WriteLine("Commander rank and support credit checks passed.");
		}
	}
}
