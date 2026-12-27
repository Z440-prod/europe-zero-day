using System.Collections.Generic;
using System.Linq;
using OpenRA.Mods.Common.Traits;
using OpenRA.Mods.Common.Widgets.Logic;
using OpenRA.Network;
using OpenRA.Support;
using OpenRA.Traits;

namespace OpenRA.Mods.Ezd.Traits
{
	[TraitLocation(SystemActors.World)]
	[Desc("Spawn points that put each country in its homeland. Replaces MapStartingLocations.")]
	public class HomelandStartingLocationsInfo : MapStartingLocationsInfo, ILobbyOptions, IAssignSpawnPointsInfo
	{
		[Desc("Faction owning each spawn point, in the order of the map's mpspawn actors. Empty on maps without homelands.")]
		public readonly string[] Homelands = System.Array.Empty<string>();

		[FluentReference]
		public readonly string HomelandCheckboxLabel = "checkbox-homeland-label";

		[FluentReference]
		public readonly string HomelandCheckboxDescription = "checkbox-homeland-description";

		public readonly bool HomelandCheckboxEnabled = true;

		public override object Create(ActorInitializer init) { return new HomelandStartingLocations(this); }

		IEnumerable<LobbyOption> ILobbyOptions.LobbyOptions(MapPreview map)
		{
			yield return new LobbyBooleanOption(map, "separateteamspawns",
				SeparateTeamSpawnsCheckboxLabel, SeparateTeamSpawnsCheckboxDescription, SeparateTeamSpawnsCheckboxVisible,
				SeparateTeamSpawnsCheckboxDisplayOrder, SeparateTeamSpawnsCheckboxEnabled, SeparateTeamSpawnsCheckboxLocked);

			yield return new LobbyBooleanOption(map, "homeland",
				HomelandCheckboxLabel, HomelandCheckboxDescription, Homelands.Length > 0,
				SeparateTeamSpawnsCheckboxDisplayOrder, HomelandCheckboxEnabled, false);
		}

		public SpawnAllocator CreateAllocator(CPos[] spawns, Session lobbyInfo)
		{
			var separate = lobbyInfo.GlobalSettings.OptionOrDefault("separateteamspawns", SeparateTeamSpawnsCheckboxEnabled);
			var homeland = lobbyInfo.GlobalSettings.OptionOrDefault("homeland", HomelandCheckboxEnabled);
			return new SpawnAllocator(spawns, lobbyInfo, separate, homeland ? Homelands : System.Array.Empty<string>());
		}

		object IAssignSpawnPointsInfo.InitializeState(MapPreview map, Session lobbyInfo)
		{
			return CreateAllocator(map.SpawnPoints, lobbyInfo);
		}

		int IAssignSpawnPointsInfo.AssignSpawnPoint(object state, Session lobbyInfo, Session.Client client, MersenneTwister playerRandom)
		{
			return ((SpawnAllocator)state).Assign(client, playerRandom);
		}
	}

	/// <summary>
	/// Hands out spawn points. Runs identically on the server and on every client, so it may only depend on
	/// the lobby state and the shared random stream. Spawn points are numbered from 1.
	/// </summary>
	public class SpawnAllocator
	{
		readonly CPos[] spawns;
		readonly bool separateTeams;
		readonly List<int> available;
		readonly List<int> occupied = new();
		readonly Dictionary<int, int> homes = new();

		public SpawnAllocator(CPos[] spawns, Session lobbyInfo, bool separateTeams, string[] homelands)
		{
			this.spawns = spawns;
			this.separateTeams = separateTeams;
			available = LobbyUtils.AvailableSpawnPoints(spawns.Length, lobbyInfo);

			var clients = lobbyInfo.Slots.Keys.Select(lobbyInfo.ClientInSlot).Where(c => c != null).ToList();
			foreach (var c in clients.Where(c => c.SpawnPoint > 0))
				Take(c.SpawnPoint);

			// Claim homelands before anyone else is placed, so a random player cannot take one.
			// Whole countries first, then second players of a country, who get the nearest free spawn.
			var seated = clients
				.Where(c => c.SpawnPoint == 0)
				.Select(c => (c.Index, Home: System.Array.IndexOf(homelands, c.Faction) + 1))
				.Where(c => c.Home > 0 && c.Home <= spawns.Length)
				.ToList();

			foreach (var (index, home) in seated)
				if (available.Contains(home))
				{
					homes[index] = home;
					Take(home);
				}

			foreach (var (index, home) in seated)
				if (!homes.ContainsKey(index) && available.Count > 0)
				{
					var nearest = available.OrderBy(s => (spawns[s - 1] - spawns[home - 1]).LengthSquared).ThenBy(s => s).First();
					homes[index] = nearest;
					Take(nearest);
				}
		}

		void Take(int spawn)
		{
			available.Remove(spawn);
			occupied.Add(spawn);
		}

		public int Assign(Session.Client client, MersenneTwister playerRandom)
		{
			if (client.SpawnPoint > 0 && client.SpawnPoint <= spawns.Length)
				return client.SpawnPoint;

			if (homes.TryGetValue(client.Index, out var home))
				return home;

			var spawn = occupied.Count == 0 || !separateTeams
				? available.Random(playerRandom)
				: available.MaxBy(s => occupied.Sum(o => (long)(spawns[o - 1] - spawns[s - 1]).LengthSquared));

			Take(spawn);
			homes[client.Index] = spawn;
			return spawn;
		}

		public int SpawnOf(int clientIndex)
		{
			return homes.TryGetValue(clientIndex, out var spawn) ? spawn : 0;
		}
	}

	public class HomelandStartingLocations : MapStartingLocations, INotifyCreated, IAssignSpawnPoints
	{
		readonly HomelandStartingLocationsInfo info;
		SpawnAllocator allocator;
		CPos[] spawnLocations;
		readonly Dictionary<int, int> assigned = new();

		public HomelandStartingLocations(HomelandStartingLocationsInfo info)
			: base(info)
		{
			this.info = info;
		}

		void INotifyCreated.Created(Actor self)
		{
			spawnLocations = self.World.Map.ActorDefinitions
				.Where(n => n.Value.Value == "mpspawn")
				.Select(n => new ActorReference(n.Key, n.Value.ToDictionary()).GetValue<LocationInit, CPos>())
				.ToArray();

			allocator = info.CreateAllocator(spawnLocations, self.World.LobbyInfo);
		}

		CPos IAssignSpawnPoints.AssignHomeLocation(World world, Session.Client client, MersenneTwister playerRandom)
		{
			var spawn = allocator.Assign(client, playerRandom);
			assigned[client.Index] = spawn;
			return spawnLocations[spawn - 1];
		}

		int IAssignSpawnPoints.SpawnPointForPlayer(Player player)
		{
			return assigned.TryGetValue(player.ClientIndex, out var spawn) ? spawn : 0;
		}
	}
}
