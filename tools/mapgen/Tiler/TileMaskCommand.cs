using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using OpenRA;
using OpenRA.Mods.Common.MapGenerator;
using OpenRA.Mods.Common.Terrain;
using OpenRA.Primitives;
using OpenRA.Support;

namespace OpenRA.Mods.Tiler
{
	// Turns a text mask into Red Alert temperate tiles.
	// Mask cells: '~' water, '.' land, 'M' mountain, 'P' mountain without a cliff edge (a pass).
	// Output: one "type index" line per cell, row by row.
	sealed class TileMaskCommand : IUtilityCommand
	{
		const ushort LandTile = 255, WaterTile = 1;
		const int MinimumThickness = 4;

		string IUtilityCommand.Name => "--tile-mask";

		bool IUtilityCommand.ValidateArguments(string[] args) => args.Length == 4;

		[Desc("MASK OUTPUT SEED", "Tile a land/water/mountain text mask.")]
		void IUtilityCommand.Run(Utility utility, string[] args)
		{
			var modData = Game.ModData = utility.ModData;
			var rows = File.ReadAllLines(args[1]);
			var size = new int2(rows[0].Length, rows.Length);

			var map = new Map(modData, modData.DefaultTerrainInfo["TEMPERAT"], new Size(size.X, size.Y));
			var random = new MersenneTwister(int.Parse(args[3]));
			var terraformer = new Terraformer(null, map, modData, [], Symmetry.Mirror.None, 1);
			foreach (var mpos in map.AllCells.MapCoords)
				map.Tiles[mpos] = terraformer.PickTile(random, LandTile);

			var land = new Matrix<bool>(size);
			var mountain = new Matrix<bool>(size);
			var edgeAllowed = new Matrix<bool>(size);
			for (var y = 0; y < size.Y; y++)
			{
				for (var x = 0; x < size.X; x++)
				{
					var i = y * size.X + x;
					land.Data[i] = rows[y][x] != '~';
					mountain.Data[i] = rows[y][x] == 'M' || rows[y][x] == 'P';
					edgeAllowed.Data[i] = rows[y][x] != 'P';
				}
			}

			var brushes = MultiBrush.LoadCollection(map, "Segmented");
			land = MatrixUtils.BooleanBlotch(land, 1, 700, 1000, MinimumThickness, false);

			// Coasts. Every loop must tile, otherwise land and water cannot be told apart.
			var tilings = new List<MultiBrush>();
			var failed = 0;
			foreach (var points in CellLayerUtils.FromMatrixPoints(MatrixUtils.BordersToPoints(land), map.Tiles))
			{
				MultiBrush tiling = null;
				foreach (var deviation in new[] { MinimumThickness - 1, MinimumThickness, MinimumThickness + 2 })
				{
					tiling = TilingPath.QuickCreate(map, brushes, points, deviation, "Beach", "Beach").ExtendEdge(4).Tile(random);
					if (tiling != null)
						break;
				}

				if (tiling == null)
				{
					failed++;
					var p = points[points.Length / 2];
					Console.WriteLine($"FAILED coast near {p.X},{p.Y} length {points.Length}");
				}
				else
					tilings.Add(tiling);
			}

			if (failed > 0)
			{
				Console.Error.WriteLine($"{failed} coastline(s) could not be tiled");
				Environment.Exit(1);
			}

			foreach (var tiling in tilings)
				terraformer.PaintTiling(random, tiling);

			var sides = terraformer.InsideOutside(tilings, land.Data[0] ? Terraformer.Side.In : Terraformer.Side.Out);
			var replace = new CellLayer<MultiBrush.Replaceability>(map);
			foreach (var mpos in map.AllCells.MapCoords)
				replace[mpos] = sides[mpos] == Terraformer.Side.Out ? MultiBrush.Replaceability.Any : MultiBrush.Replaceability.None;
			terraformer.PaintArea(random, replace, [new MultiBrush().WithTemplate(map, WaterTile, CVec.Zero)]);

			// Cliffs around mountain cores, broken at the passes. A cliff that will not tile is simply left out.
			var core = Matrix<bool>.Zip(mountain, MatrixUtils.BooleanBlotch(land, 0, 500, 1000, MinimumThickness, false), (m, l) => m && l);
			core = MatrixUtils.BooleanBlotch(core, 1, 700, 1000, MinimumThickness, false);
			var edges = MatrixUtils.MaskPathPoints(MatrixUtils.BordersToPoints(core), edgeAllowed);
			int painted = 0, skipped = 0;
			foreach (var points in CellLayerUtils.FromMatrixPoints(edges, map.Tiles).Where(p => p.Length >= 8))
			{
				// Keep cliffs off the beaches.
				if (points.Any(p => !map.Tiles.Contains(p) || map.Tiles[p].Type != LandTile))
				{
					skipped++;
					continue;
				}

				var tiling = TilingPath.QuickCreate(map, brushes, points, 2, "Cliff", "Clear").ExtendEdge(4).Tile(random);
				if (tiling == null)
					skipped++;
				else
				{
					terraformer.PaintTiling(random, tiling);
					painted++;
				}
			}

			using (var output = new StreamWriter(args[2]))
				for (var y = 0; y < size.Y; y++)
					for (var x = 0; x < size.X; x++)
					{
						var tile = map.Tiles[new MPos(x, y)];
						output.WriteLine($"{tile.Type} {tile.Index}");
					}

			Console.WriteLine($"OK coasts={tilings.Count} cliffs={painted} cliffsSkipped={skipped}");
		}
	}
}
