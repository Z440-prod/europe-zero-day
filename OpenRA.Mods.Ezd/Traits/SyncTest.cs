using System;
using System.Linq;
using OpenRA.Mods.Common.LoadScreens;
using OpenRA.Mods.Common.Traits;
using OpenRA.Mods.Ezd.Cyber;
using OpenRA.Network;
using OpenRA.Traits;

namespace OpenRA.Mods.Ezd.Traits
{
	// Only tools/sync-test.py's temporary manifest selects this load screen.
	// Use OpenRA's normal handshake and lobby orders with no main menu or mouse input.
	public class SyncTestLoadScreen : BlankLoadScreen
	{
		internal static OrderManager Client { get; private set; }

		public override void StartGame(Arguments args)
		{
			var map = Environment.GetEnvironmentVariable("EZD_SYNC_MAP");
			var password = Environment.GetEnvironmentVariable("EZD_SYNC_PASSWORD");
			var endpoint = new LaunchArguments(args).GetConnectEndPoint();
			if (endpoint == null || string.IsNullOrEmpty(map) || string.IsNullOrEmpty(password))
				throw new InvalidOperationException("Run the sync probe through tools/sync-test.py.");

			void Ready()
			{
				var lobby = Client.LobbyInfo;
				if (Client.LocalClient == null || lobby.NonBotPlayers.Count() != 2)
					return;

				if (lobby.GlobalSettings.Map != map || Client.LocalClient.IsObserver)
					throw new InvalidOperationException("Wrong sync test lobby or player slot.");

				Game.LobbyInfoChanged -= Ready;
				Client.IssueOrder(Order.Command("state Ready"));
			}

			Client = Game.JoinServer(endpoint, password, false);
			Game.LobbyInfoChanged += Ready;
		}
	}

	[TraitLocation(SystemActors.World)]
	[Desc("Verifies two local clients in the temporary scenario made by tools/sync-test.py.")]
	public class SyncTestInfo : TraitInfo<SyncTest> { }

	public class SyncTest : ITick
	{
		bool sawCruise;

		void ITick.Tick(Actor self)
		{
			var world = self.World;
			var client = SyncTestLoadScreen.Client;
			if (client == null || client.World != world)
				return;

			if (client.IsOutOfSync)
			{
				Console.WriteLine("SYNC FAIL out of sync");
				Game.Exit();
				return;
			}

			var actors = self.Trait<SpawnMapActors>().Actors;
			var local = world.LocalPlayer;
			var slot = local.InternalName;
			var tick = world.WorldTick;
			if (tick == 30)
			{
				Console.WriteLine($"SYNC player {slot}");
				world.IssueOrder(new Order("Attack", actors[slot + "fpv"], Target.FromActor(actors[slot + "target"]), false));
			}

			if (tick == 140 && slot == "Multi1")
				world.IssueOrder(new Order("EzhvCruiseStrike", local.PlayerActor, Target.FromCell(world, new CPos(75, 64)), false));

			// Late enough for one cyber centre to have saved the bandwidth of a grid attack.
			if (tick == 750 && slot == "Multi0")
				world.IssueOrder(new Order("CyberGridAttack", local.PlayerActor, Target.FromCell(world, actors["Multi1cmd"].Location), false));

			if (tick >= 140 && !sawCruise)
				sawCruise = world.Actors.Any(a => a.Info.Name == "ezhvcruise" && a.Owner.InternalName == "Multi1");

			if (tick % 50 == 0 && tick <= 900)
				Console.WriteLine($"SYNC hash {tick} {world.SyncHash()}");

			if (tick == 900)
			{
				bool Hit(string player)
				{
					var target = actors[player + "target"];
					if (!actors[player + "fpv"].IsDead)
						return false;
					if (target.IsDead)
						return true;

					var health = target.Trait<IHealth>();
					return health.HP < health.MaxHP;
				}

				var ddos = actors["Multi1cmd"].Owner.PlayerActor.Trait<CyberState>().DdosTicks;
				var first = Hit("Multi0");
				var second = Hit("Multi1");
				var passed = first && second && sawCruise && ddos > 0;
				Console.WriteLine($"SYNC {(passed ? "PASS" : "FAIL")} drones={first},{second} cruise={sawCruise} ddos={ddos}");
			}

			// Give the server time to echo the final checked frame before disconnecting.
			if (tick == 950)
			{
				Console.WriteLine("SYNC finished");
				Game.Exit();
			}
		}
	}
}
