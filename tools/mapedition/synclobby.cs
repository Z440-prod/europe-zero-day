// The load screen of sync.py for a packaged engine (EZD_ENGINE): join the server and report ready.
// The same as SyncTestLoadScreen in OpenRA.Mods.Ezd, which is built against engine/.
using System;
using System.Linq;
using OpenRA.Mods.Common.LoadScreens;
using OpenRA.Network;

namespace OpenRA.Mods.EzdSync
{
	public class SyncTestLoadScreen : BlankLoadScreen
	{
		public override void StartGame(Arguments args)
		{
			var map = Environment.GetEnvironmentVariable("EZD_SYNC_MAP");
			var password = Environment.GetEnvironmentVariable("EZD_SYNC_PASSWORD");
			var endpoint = new LaunchArguments(args).GetConnectEndPoint();
			OrderManager client = null;

			void Ready()
			{
				var lobby = client.LobbyInfo;
				if (client.LocalClient == null || lobby.NonBotPlayers.Count() != 2)
					return;

				if (lobby.GlobalSettings.Map != map || client.LocalClient.IsObserver)
					throw new InvalidOperationException("Wrong sync test lobby or player slot.");

				Game.LobbyInfoChanged -= Ready;
				client.IssueOrder(Order.Command("state Ready"));
			}

			client = Game.JoinServer(endpoint, password, false);
			Game.LobbyInfoChanged += Ready;
		}
	}
}
