using System;
using System.Collections.Generic;
using System.Linq;
using OpenRA.Mods.Ezd.Traits;
using OpenRA.Network;
using OpenRA.Support;

namespace OpenRA.Mods.Ezd
{
	sealed class TestHomelandsCommand : IUtilityCommand
	{
		static readonly string[] Countries = { "england", "france", "germany", "italy" };

		// Four countries in a row, plus two spare spawns: one beside England, one far away.
		static readonly CPos[] Spawns =
		{
			new(10, 0), new(30, 0), new(60, 0), new(100, 0), new(13, 0), new(200, 0)
		};

		string IUtilityCommand.Name => "--test-homelands";

		bool IUtilityCommand.ValidateArguments(string[] args) => args.Length == 1;

		[Desc("Check that Homeland start places lobby players correctly.")]
		void IUtilityCommand.Run(Utility utility, string[] args)
		{
			var failed = 0;

			void Check(string name, (string Faction, int Picked)[] players, int[] expected, bool homelands = true)
			{
				var lobby = new Session();
				for (var i = 0; i < players.Length; i++)
				{
					lobby.Slots.Add($"Multi{i}", new Session.Slot { PlayerReference = $"Multi{i}" });
					lobby.Clients.Add(new Session.Client
					{
						Index = i, Slot = $"Multi{i}", Faction = players[i].Faction, SpawnPoint = players[i].Picked
					});
				}

				var allocator = new SpawnAllocator(Spawns, lobby, true, homelands ? Countries : Array.Empty<string>());
				var random = new MersenneTwister(1);
				var got = lobby.Clients.Select(c => allocator.Assign(c, random)).ToArray();
				var ok = got.Distinct().Count() == got.Length
					&& expected.Select((e, i) => e == 0 || e == got[i]).All(x => x);

				Console.WriteLine($"{(ok ? "PASS" : "FAIL")} {name}: got {string.Join(",", got)}");
				failed += ok ? 0 : 1;
			}

			Check("each country gets its homeland", new[] { ("germany", 0), ("england", 0), ("italy", 0) }, new[] { 3, 1, 4 });
			Check("second England gets the nearest free spawn", new[] { ("england", 0), ("england", 0) }, new[] { 1, 5 });
			Check("a later country keeps its home over an earlier duplicate",
				new[] { ("france", 0), ("france", 0), ("germany", 0) }, new[] { 2, 0, 3 });
			Check("random players cannot take a homeland", new[] { ("Random", 0), ("france", 0) }, new[] { 0, 2 });
			Check("an explicit spawn pick wins", new[] { ("france", 0), ("italy", 2) }, new[] { 5, 2 });
			Check("six players fill six spawns",
				Enumerable.Repeat(("italy", 0), 6).ToArray(), new[] { 4, 0, 0, 0, 0, 0 });
			Check("option off ignores countries", new[] { ("italy", 1), ("england", 0) }, new[] { 1, 6 }, false);

			if (failed > 0)
				Environment.Exit(1);
		}
	}
}
