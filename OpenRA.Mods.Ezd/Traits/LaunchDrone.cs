using OpenRA.Mods.Common;
using OpenRA.Mods.Common.Traits;
using OpenRA.Primitives;
using OpenRA.Traits;

namespace OpenRA.Mods.Ezd.Traits
{
	[Desc("Launches an interceptable drone for each shot from the primary armament.")]
	public class LaunchDroneInfo : TraitInfo, Requires<ArmamentInfo>
	{
		[ActorReference(typeof(AttackAircraftInfo))]
		public readonly string Drone = "ezmicro";

		public override object Create(ActorInitializer init) { return new LaunchDrone(this); }
	}

	public class LaunchDrone : INotifyAttack
	{
		readonly LaunchDroneInfo info;

		public LaunchDrone(LaunchDroneInfo info) { this.info = info; }

		void INotifyAttack.PreparingAttack(Actor self, in Target target, Armament armament, Barrel barrel) { }

		void INotifyAttack.Attacking(Actor self, in Target target, Armament armament, Barrel barrel)
		{
			if (armament.Info.Name != "primary")
				return;

			var destination = target;
			var owner = self.Owner;
			var position = self.CenterPosition + new WVec(0, 0, 1024);
			self.World.AddFrameEndTask(world =>
			{
				if (destination.Type == TargetType.Invalid)
					return;

				var drone = world.CreateActor(info.Drone, new TypeDictionary
				{
					new OwnerInit(owner),
					new CenterPositionInit(position),
				});
				drone.Trait<AttackAircraft>().AttackTarget(destination, AttackSource.Default, false, true,
					destination.Type == TargetType.Terrain);
			});
		}
	}
}
