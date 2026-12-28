"""What each generated map covers: framing, geography and the places on it.

Coordinates are (lon, lat). `python3 geo.py NAME` and `python3 build.py NAME` pick an entry of REGIONS.
"""
import math
import os

from landmarks import LANDMARKS, WORLD_LANDMARKS

# Points the map must contain, as (lon, lat). They set the framing.
FRAME = [(-10.0, 38.3), (-10.2, 54.0), (41.0, 55.5), (37.6, 57.4), (14.0, 36.2), (22.0, 69.8), (33.5, 38.3), (-7.0, 58.3)]

RIVERS = {"Rhein", "Rhine", "Seine", "Oder", "Ebro", "Elbe", "Vistula", "Daugava", "Tejo", "Dniester",
          "Rhône", "Danube", "Donau", "Don", "Oka", "Neman", "Volga", "Loire", "Po", "Dnepr"}

MOUNTAINS = {"ALPS", "PYRENEES", "CARPATHIAN MOUNTAINS", "Transylvanian Alps", "CAUCASUS MTS.",
             "Dinaric Alps", "KJØLEN MOUNTAINS", "APPENNINI", "Pindus Mts.", "Balkan Mts.", "S. Nevada"}

# Corridors through the ranges. No cliffs are placed near them.
PASSES = {
    "Mont Cenis": [(5.6, 45.3), (8.2, 45.0)],
    "Gotthard": [(8.5, 47.6), (8.9, 45.6)],
    "Brenner": [(11.4, 48.0), (11.2, 45.5)],
    "Tauern": [(13.0, 48.1), (13.6, 45.9)],
    "Semmering": [(16.4, 48.2), (15.4, 46.2)],
    "West Pyrenees": [(-1.6, 43.6), (-1.7, 42.3)],
    "Central Pyrenees": [(0.7, 43.5), (0.7, 41.9)],
    "East Pyrenees": [(2.9, 43.0), (2.9, 41.9)],
    "Dukla": [(21.7, 50.2), (21.6, 48.4)],
    "Uzhok": [(24.0, 49.6), (22.2, 48.2)],
    "Predeal": [(25.6, 46.3), (25.6, 44.6)],
    "Iron Gate": [(23.6, 46.2), (21.4, 44.6)],
    "Dinaric north": [(14.0, 45.6), (16.6, 45.2)],
    "Dinaric south": [(17.2, 42.8), (18.8, 44.6)],
    "Apennine north": [(9.0, 44.3), (9.4, 45.2)],
    "Apennine central": [(11.2, 43.0), (13.6, 43.2)],
    "Apennine south": [(14.0, 40.8), (16.0, 41.4)],
    "Pindus": [(20.4, 39.6), (22.6, 39.6)],
    "Balkan": [(25.4, 43.4), (25.4, 42.2)],
    "Trondheim pass": [(10.5, 63.4), (16.0, 63.1)],
    "Narvik pass": [(16.5, 68.5), (20.5, 67.8)],
    "Filefjell": [(6.5, 61.0), (12.5, 61.3)],
    "Saltfjell": [(13.0, 66.4), (18.5, 66.0)],
    "Darial": [(44.6, 43.4), (44.6, 41.8)],
}

# Land strips across straits, so armies can march. Width in cells.
CROSSINGS = {
    "Channel Tunnel": ([(1.0, 51.15), (2.1, 50.85)], 6),
    "Oresund": ([(12.2, 55.65), (13.3, 55.62)], 5),
    "Bosphorus": ([(28.4, 41.15), (29.7, 41.0)], 5),
    "Messina": ([(15.1, 38.2), (16.0, 38.2)], 5),
    # Without these, Sweden's nearest enemy is 260 cells away around the Gulf of Bothnia. They close off the
    # gulfs of Bothnia, Finland and Riga; the Baltic itself stays open to the ocean through the Great Belt.
    "Baltic causeway": ([(18.0, 59.1), (22.3, 58.4), (22.5, 57.4)], 6),
    "Saaremaa": ([(21.9, 58.45), (22.8, 58.4)], 10),
    "Muhu": ([(22.8, 58.45), (23.9, 58.65)], 5),
    # A second way into Anatolia besides Istanbul.
    "Canakkale": ([(26.77, 40.94), (27.43, 39.8)], 5),
    # Both shores of central Italy a few cells out, for a base at Rome as roomy as the others.
    "Tyrrhenian shore": ([(11.0, 42.75), (12.0, 41.95), (13.2, 41.3)], 9),
    "Adriatic shore": ([(13.45, 43.6), (14.1, 42.6)], 7),
}

# Water forced open, so fleets can move between the seas.
STRAITS = {
    "Great Belt": [(10.6, 58.2), (11.0, 56.6), (11.0, 55.3), (11.6, 54.4)],
    "Gibraltar": [(-7.5, 35.9), (-5.5, 35.95), (-3.5, 36.0)],
    "Dardanelles": [(25.6, 40.0), (26.7, 40.4), (28.2, 40.7), (29.0, 41.4), (29.4, 41.9)],
}

# Where each country starts: near the capital, moved where that evens out the distances. London and Paris, and
# Berlin and Warsaw, stand further apart than in life, and Kyiv and Ankara closer to each other.
STARTS = {
    "uk": ("London", -1.6, 52.7),
    "france": ("Paris", 2.6, 48.05),
    "germany": ("Berlin", 12.2, 52.35),
    "italy": ("Rome", 11.96, 42.97),
    "spain": ("Madrid", -3.7, 40.4),
    "poland": ("Warsaw", 21.7, 51.95),
    "ukraine": ("Kyiv", 30.45, 48.8),
    "russia": ("Moscow", 37.4, 55.7),
    "turkey": ("Ankara", 29.95, 39.85),
    "sweden": ("Stockholm", 16.1, 59.4),
}


CAPITALS = {
    "Dublin": (-6.3, 53.35), "Lisbon": (-9.0, 38.8), "Brussels": (4.35, 50.85), "Amsterdam": (5.0, 52.3),
    "Copenhagen": (12.4, 55.65), "Oslo": (10.75, 59.95), "Helsinki": (24.9, 60.3), "Riga": (24.1, 56.95),
    "Vilnius": (25.3, 54.7), "Minsk": (27.55, 53.9), "Prague": (14.4, 50.05), "Vienna": (16.3, 48.2),
    "Budapest": (19.1, 47.5), "Bern": (7.5, 46.95), "Belgrade": (20.45, 44.75), "Bucharest": (26.1, 44.45),
    "Sofia": (23.3, 42.7), "Athens": (23.6, 38.1), "Istanbul": (28.7, 41.15), "Algiers": (3.0, 36.6),
}
EXCHANGES = {"Frankfurt": (8.7, 50.1), "Marseille": (5.4, 43.45), "Milan": (9.2, 45.5),
             "St-Petersburg": (30.3, 59.8), "Manchester": (-2.6, 54.2)}
AIRPORTS = {"Munich": (11.6, 48.1), "Barcelona": (2.0, 41.55), "Krakow": (19.9, 50.1), "Lviv": (24.0, 49.8),
            "Izmir": (27.6, 38.5), "Gothenburg": (12.1, 57.7), "Kharkiv": (36.2, 50.0)}
OIL = {"Aberdeen": (-2.6, 57.1), "Stavanger": (5.9, 58.9), "Ploiesti": (26.0, 45.0), "Kazan road": (39.0, 54.5),
       "Krasnodar": (38.9, 45.0), "Hanover": (9.7, 52.3), "Gela": (14.2, 37.1), "Bordeaux": (-0.6, 44.8),
       "Drohobych": (23.5, 49.3), "Samsun": (36.3, 41.3), "Omsk road": (41.3, 56.0), "Skelleftea": (21.0, 64.7),
       "Groningen": (6.6, 53.2), "Hassi": (2.0, 35.9), "Lodz": (19.4, 51.7), "Rostov": (39.5, 47.3)}
POWER = {"Lyon": (4.8, 45.75), "Leipzig": (12.3, 51.3), "Zaporizhzhia": (35.0, 47.6), "Kuopio": (27.7, 62.9),
         "Zaragoza": (-0.9, 41.65), "Naples": (14.4, 40.9)}
# Rectangles of (lon0, lat0, lon1, lat1, share of ground covered).
FORESTS = [(-180, 59.5, 180, 90, 0.42), (21, 54, 60, 59.5, 0.34), (7, 47, 30, 55.5, 0.20),
           (14, 41, 27, 47, 0.18), (-180, 43, 180, 90, 0.09), (-180, -90, 180, 90, 0.04)]
MARSHES = [(24.0, 51.4, 31.0, 52.7), (28.4, 44.9, 29.8, 45.6), (35.0, 56.5, 38.0, 57.5)]



# Europe's size in cells, 8:7. 512 is the largest that keeps a ten-player late game smooth (9 bots, 15000 ticks:
# tick 13.6 ms mean, 29 ms p99, against 13.1 and 28 at 384). Past 512 the radar texture doubles to 2048 a side and
# at 640 the tick is already 20 ms mean, 46 ms p99. EZD_EUROPE_WIDTH builds another size to measure.
EUROPE_WIDTH = int(os.environ.get("EZD_EUROPE_WIDTH", 512))
# How many times longer than the original 384-wide map. Corridors and base room widen with its square root.
K = EUROPE_WIDTH / 384
WIDEN = math.sqrt(K)

# Road junctions with a village, between the cities.
TOWNS = {
	"Glasgow": (-4.25, 55.85), "Porto": (-8.6, 41.15), "Seville": (-5.9, 37.5), "Rennes": (-1.7, 48.1),
	"Toulouse": (1.45, 43.6), "Dijon": (5.0, 47.3), "Bologna": (11.3, 44.5), "Zagreb": (16.0, 45.8),
	"Sarajevo": (18.4, 43.85), "Nis": (21.9, 43.3), "Thessaloniki": (22.9, 40.65), "Cluj": (23.6, 46.8),
	"Chisinau": (28.85, 47.0), "Vinnytsia": (28.5, 49.2), "Wroclaw": (17.0, 51.1), "Brest": (23.7, 52.1),
	"Gomel": (31.0, 52.4), "Smolensk": (32.0, 54.8), "Voronezh": (39.2, 51.7), "Dnipro": (35.0, 48.45),
	"Novgorod": (31.3, 58.5), "Tver": (35.9, 56.85), "Luxembourg": (6.1, 49.6), "Kuressaare": (22.4, 58.4),
	"Canakkale": (27.4, 39.7), "Konya": (32.5, 37.9), "Trondheim": (10.4, 63.4),
}

# Projection centre, and the longitudes and latitudes that vertices are held to.
EUROPEAN = dict(centre=(12.0, 52.0), clamp=((-60, 90), (5, 85)))

EUROPE = dict(
	out="", map="europe", title="Europe: Zero Day", size=(EUROPE_WIDTH, EUROPE_WIDTH * 7 // 8), margin=round(12 * K),
	frame=FRAME, **EUROPEAN, rivers=RIVERS, river_width=4, ford_start=12, ford_spacing=26, lake_rank=4, min_land=70, min_water=50,
	mountains=MOUNTAINS, passes=PASSES, pass_width=round(9 * WIDEN), strait_width=round(6 * WIDEN),
	crossings={name: (line, round(width * WIDEN)) for name, (line, width) in CROSSINGS.items()}, straits=STRAITS,
	starts=STARTS, start_land=round(8 * WIDEN), start_clear=round(18 * WIDEN), start_open=13, high_cut=0.45,
	capitals=CAPITALS, exchanges=EXCHANGES, airports=AIRPORTS, oil=OIL, power=POWER,
	banks={"Zurich": (8.5, 47.4), "Edinburgh": (-3.2, 56.0),
		   "Hamburg": (10.0, 53.55), "Turin": (7.7, 45.1), "Krakow": (20.0, 50.1),
		   "Valencia": (-0.4, 39.5), "Kirikkale": (33.5, 39.85), "Kharkiv": (36.2, 50.0),
		   "Tallinn": (24.7, 59.4), "Tula": (37.6, 54.2), "Malmo": (13.0, 55.6),
		   "Foggia": (15.4, 41.6), "Debrecen": (21.6, 47.5),
		   "Skopje": (21.4, 42.0), "Bryansk": (34.4, 53.25), "Uppsala": (15.2, 60.5)},
	ports={"Rotterdam": (4.4, 51.9), "Le Havre": (0.1, 49.5), "Genoa": (8.9, 44.4), "Gdansk": (18.6, 54.35),
		   "Odesa": (30.7, 46.5), "Piraeus": (23.6, 37.9), "Bilbao": (-3.0, 43.3), "Liverpool": (-3.0, 53.4),
		   "Bergen": (5.3, 60.4), "Varna": (27.9, 43.2), "Klaipeda": (21.1, 55.7), "Antalya": (30.7, 36.9)},
	forward_bases=True,
	waypoints={**TOWNS, "Sundsvall": (17.3, 62.4), "Umea": (20.3, 63.8), "Lulea": (22.2, 65.6),
			   "Oulu": (25.5, 65.0), "Tampere": (23.8, 61.5)},
	routes=("Manchester London Paris Brussels Amsterdam Hamburg", "Copenhagen Stockholm Oslo",
			"Stockholm Sundsvall Umea Lulea Oulu Tampere Helsinki",
			"Paris Luxembourg Frankfurt Berlin Warsaw Minsk Moscow", "Paris Bern Milan Rome",
			"Lisbon Madrid Barcelona Marseille Milan Vienna Budapest Belgrade Sofia Athens",
			"Madrid Bordeaux Paris", "Brussels Frankfurt Munich Vienna", "Hamburg Berlin Prague Vienna",
			"Berlin Krakow Lviv Kyiv Kharkiv Moscow", "Warsaw Vilnius Riga Tallinn St-Petersburg Helsinki",
			"Stockholm Gothenburg Copenhagen", "Vilnius Minsk Kyiv Odesa Bucharest Sofia Istanbul Ankara",
			"Budapest Bucharest Istanbul Izmir", "Warsaw Krakow Budapest", "Moscow St-Petersburg",
			"Prague Krakow", "Munich Milan", "Lyon Paris", "Marseille Lyon Bern", "Kyiv Budapest",
			"Manchester Glasgow", "Lisbon Porto Bilbao Bordeaux", "Lisbon Seville Madrid", "Valencia Seville",
			"Paris Rennes Bordeaux", "Madrid Toulouse Lyon", "Toulouse Marseille", "Paris Dijon Bern",
			"Milan Bologna Rome", "Bologna Zagreb Belgrade", "Vienna Zagreb Sarajevo Nis Sofia",
			"Belgrade Nis Thessaloniki Athens", "Thessaloniki Istanbul", "Budapest Cluj Chisinau Odesa",
			"Lviv Vinnytsia Chisinau", "Kyiv Vinnytsia", "Berlin Wroclaw Krakow", "Warsaw Brest Minsk",
			"Kyiv Gomel Minsk", "Minsk Smolensk Moscow", "Kyiv Dnipro Zaporizhzhia Rostov", "Kharkiv Voronezh Moscow",
			"Tallinn Novgorod Tver Moscow", "St-Petersburg Novgorod Smolensk", "Ankara Konya Izmir",
			"Ankara Samsun", "Stockholm Kuressaare Klaipeda Warsaw", "Kuressaare Tallinn",
			"Thessaloniki Canakkale Ankara", "Oslo Trondheim Sundsvall"),
	city_mines=list(CAPITALS)[::2] + list(AIRPORTS), extra_mines={}, urban_areas=[], villages=30, house_share=0.6,
	floors={"ore": 165, "income": {40: 2600, 60: 5500}, "room": 1060},
	garrisons={40: 1, 60: 3},  # Garrison houses within so many steps of every start.
	farms=16, forests=FORESTS, forest_scale=round(7 * WIDEN), tree_thinning=K ** 1.5, marshes=MARSHES,
)

# Central Europe, for 1v1 and 2v2: about 8.6 km a cell against Europe's 13 or so.
CENTRAL = dict(
	out="central-europe", map="central-europe", title="Central Europe: Zero Day", size=(152, 128), margin=0,
	frame=[(2.6, 44.2), (2.6, 54.1), (19.0, 44.2), (19.0, 54.1), (11.0, 44.0), (11.0, 54.3)],
	**EUROPEAN,
	rivers={"Rhein", "Rhine", "Rhin", "Elbe", "Oder", "Danube", "Donau"},
	river_width=4, ford_start=12, ford_spacing=28, lake_rank=11, min_land=50, min_water=24,
	mountains={"ALPS", "CARPATHIAN MOUNTAINS", "APPENNINI", "Dinaric Alps"},
	passes={
		"Mont Cenis": [(5.3, 45.4), (8.0, 45.1)],
		"Gotthard": [(8.4, 47.5), (9.1, 45.4)],
		"Brenner": [(11.4, 48.0), (11.2, 45.4)],
		"Tauern": [(13.0, 48.1), (13.2, 45.7)],
		"Semmering": [(16.4, 48.1), (15.0, 45.9)],
		"Dinaric": [(14.2, 45.7), (17.0, 45.3)],
		"Apennine": [(9.0, 44.0), (9.4, 45.2)],
		"Moravian Gate": [(17.4, 49.2), (19.0, 49.9)],
	},
	pass_width=6, crossings={}, straits={},
	# In spawn order: rules.yaml lists the same countries as homelands.
	starts={
		"france": ("Reims", 4.5, 48.7),
		"germany": ("Hannover", 9.7, 52.4),
		"italy": ("Verona", 11.0, 45.3),
		"poland": ("Poznan", 17.0, 52.0),
	},
	# Tactical deployment offsets from the geographic anchors, in the same homeland order.
	offsets={"france": (2, 7), "germany": (-3, 2), "italy": (-4, -4), "poland": (7, 7)},
	start_land=9, start_clear=15, start_open=12, high_cut=0.25,
	capitals={"Berlin": (13.4, 52.5), "Prague": (14.4, 50.05), "Vienna": (16.3, 48.2), "Bern": (7.4, 46.95)},
	exchanges={"Frankfurt": (8.7, 50.1), "Zurich": (8.55, 47.4)},
	airports={"Munich": (11.6, 48.15), "Leipzig": (12.3, 51.35), "Lyon": (4.9, 45.7)},
	oil={"Emsland": (7.3, 52.9), "Schwedt": (14.2, 53.0), "Lorraine": (6.2, 49.2), "Gorlice": (18.5, 50.2),
		 "Bavaria": (11.4, 48.5), "Po Valley": (12.6, 45.0), "Bohemia": (14.5, 49.6), "Burgundy": (5.4, 47.3)},
	banks={"Cologne": (6.96, 50.94), "Dresden": (13.7, 51.05), "Milan": (9.2, 45.5), "Brno": (16.6, 49.2)},
	ports={"Hamburg": (10.0, 53.55), "Rotterdam": (4.4, 51.9), "Venice": (12.3, 45.4), "Rostock": (12.1, 54.1)},
	routes=("Reims Cologne Hannover Berlin Poznan", "Reims Frankfurt Leipzig Berlin",
			"Reims Lyon Bern Milan Verona Vienna", "Frankfurt Zurich Milan", "Hannover Frankfurt Munich Verona",
			"Frankfurt Nuremberg Prague Vienna", "Berlin Dresden Prague Brno Poznan", "Munich Vienna",
			"Munich Zurich Bern", "Leipzig Prague", "Dresden Poznan"),
	power={"Nuremberg": (11.1, 49.45), "Fessenheim": (7.55, 47.9), "Temelin": (14.4, 49.2)},
	city_mines=["Prague", "Frankfurt", "Munich", "Leipzig"], villages=12, farms=12,
	floors={"ore": 180, "income": {40: 4300, 60: 7000}, "room": 1000},
	garrisons={40: 1, 60: 3},
	extra_mines={"Vosges": (6.4, 47.9), "Bohemia": (13.1, 49.7), "Silesia": (16.2, 50.3), "Po": (12.0, 45.0)},
	# Conurbations bigger than one town: (lon0, lat0, lon1, lat1).
	urban_areas=[(6.6, 51.2, 7.8, 51.65)],  # Ruhr
	forests=[
		(7.8, 47.7, 8.8, 48.8, 0.75),    # Black Forest
		(12.4, 48.6, 14.2, 49.6, 0.70),  # Bohemian Forest
		(10.2, 50.3, 12.0, 51.0, 0.65),  # Thuringian Forest
		(10.1, 51.5, 11.2, 52.0, 0.70),  # Harz
		(4.6, 49.6, 6.6, 50.6, 0.60),    # Ardennes and Eifel
		(14.6, 50.5, 16.8, 51.0, 0.55),  # Sudetes
		(9.0, 49.3, 10.2, 50.4, 0.50),   # Spessart and Odenwald
		(14.5, 52.2, 17.5, 53.6, 0.30),  # western Poland
		(-180, -90, 180, 90, 0.11),
	],
	forest_scale=8,
	marshes=[(13.7, 51.7, 14.3, 52.1),   # Spreewald
		(14.4, 52.4, 15.6, 52.8),        # Warta mouth
		(11.7, 44.6, 12.6, 45.2),        # Po delta
		(8.0, 52.9, 9.2, 53.4)],         # Teufelsmoor
)

# Corridors through the ranges of the world map.
WORLD_PASSES = {
	"Yellowhead": [(-123, 53), (-112, 53)], "Crowsnest": [(-119, 49), (-109, 48.5)],
	"South Pass": [(-115, 42.5), (-103, 42)], "Raton": [(-111, 36), (-102, 36)],
	"Sierra Madre": [(-110, 28), (-102, 27)], "Durango": [(-107, 23.5), (-101, 23.5)],
	"Cumberland Gap": [(-85, 38), (-76, 38.5)], "Hudson valley": [(-77, 42), (-72, 43)],
	"Bogota": [(-79, 4), (-70, 4)], "Cusco": [(-81, -7), (-72, -7)], "La Paz": [(-73, -16.5), (-62, -17)],
	"Jama": [(-72, -24), (-63, -24)], "Uspallata": [(-73, -33), (-66, -33)], "Bariloche": [(-75, -42), (-68, -42)],
	"Brenner": [(11.4, 48.5), (11.2, 45.0)], "Mont Cenis": [(5.0, 45.6), (8.4, 45.0)],
	"Uzhok": [(24.5, 50), (22, 47)], "Predeal": [(25.6, 47), (25.6, 44)],
	"Trondheim": [(9, 63.3), (17, 63)], "Narvik": [(14, 67.5), (21, 67)],
	"Darial": [(44.6, 44.5), (44.6, 41)], "Yekaterinburg": [(55, 57), (65, 57)], "Ufa": [(55, 53), (63, 53)],
	"Tangier": [(-6, 35.5), (-5, 31)], "Biskra": [(1, 37), (1, 32)], "Agadir": [(-10, 30.5), (-6, 30)],
	"Addis": [(34, 9), (44, 9.5)], "Drakensberg": [(26, -29), (32, -29)],
	"Khyber": [(68, 37), (72, 33)], "Karakoram": [(74, 41), (76, 33)], "Nepal": [(83, 32), (83, 26.5)],
	"Nathu La": [(89, 32), (89, 26.5)], "Kunlun west": [(80, 39), (80, 34)], "Kunlun east": [(92, 39), (92, 34)],
	"Talas": [(72, 44), (72, 39.5)], "Dzungaria": [(82, 46), (82, 40.5)], "Turfan": [(88, 45), (88, 41)],
	"Altay": [(84, 51), (92, 46)], "Stanovoy": [(126, 59), (126, 53)], "Verkhoyansk": [(126, 66), (136, 65)],
	"Zagros": [(45, 35), (52, 34)], "Shiraz": [(50, 30), (55, 31)],
	"Townsville": [(149, -20), (143, -20)], "Brisbane": [(154, -27.5), (148, -27.5)], "Canberra": [(151, -34.5), (146, -34.5)],
}

# What stands on the world map. Every start's own surroundings are levelled by build.py; these are the prizes further
# out, thickest where nobody starts: Africa, the Middle East, South America, Australia and the islands.
WORLD_PLACES = dict(
	by_sea=True,  # Starts may be joined by water only.
	lock_countries=True,  # Every slot plays the country of its start.
	highland_all=True, high_cut=0.42, forest_scale=9, tree_thinning=1.3, urban_areas=[], river_aliases=set(),
	capitals={
		"Ottawa": (-75, 47), "Mexico-City": (-99.5, 19.6), "Havana": (-79.5, 22.3), "Bogota": (-72.5, 5), "Lima": (-75, -10),
		"Buenos-Aires": (-60, -35.5), "Paris": (1.5, 47.8), "Madrid": (-4, 40.3), "Ankara": (33, 39.5), "Kyiv": (31, 49.5),
		"Cairo": (29.5, 29), "Dublin": (-7.5, 52.5), "Algiers": (4, 34), "Abuja": (7.5, 9), "Kinshasa": (17, -5), "Nairobi": (37, -1.5),
		"Pretoria": (28, -26), "Riyadh": (46, 24), "Baghdad": (43.5, 33.5), "Tehran": (55, 35), "Astana": (70, 51),
		"Ulaanbaatar": (107, 48), "Bangkok": (101, 15.5), "Jakarta": (111, -8.8), "Manila": (121, 16), "Fukuoka": (131.3, 32.9), "Canberra": (147.5, -34),
	},
	exchanges={"Chicago": (-91, 43), "Dubai": (54, 23.5), "Singapore": (101.5, 6), "Johannesburg": (24, -29), "Sydney": (150, -31),
			   "Hong-Kong": (112, 24), "Caracas": (-66, 8.5)},
	airports={"Anchorage": (-150, 63.5), "Denver": (-103, 39.5), "Dakar": (-14, 15), "Novosibirsk": (82, 55), "Perth": (118, -31),
			  "Khartoum": (31.5, 15.5), "Manaus": (-61, -1.5), "Yakutsk": (125, 62), "Tashkent": (66, 41)},
	oil={"Hokkaido": (144, 43.5), "Prudhoe": (-150, 69), "Alberta": (-113, 56), "Texas": (-99, 31.5), "Houston": (-95, 30.5), "Permian": (-103, 32.5),
		 "Campeche": (-91, 18), "Maracaibo": (-70.5, 9.5), "Orinoco": (-63, 7.5), "Neuquen": (-68, -39), "Hassi": (6, 31),
		 "Sirte": (18, 29), "Kufra": (22, 25), "Niger-delta": (6.5, 6.5), "Angola": (15, -10), "South-Sudan": (29, 9.5),
		 "Ghawar": (49, 25), "Safaniya": (47, 27.5), "Kirkuk": (44, 35.5), "Basra": (46.5, 31), "Ahvaz": (50, 31.5),
		 "Yemen": (47, 16.5), "Oman": (56.5, 21), "Tengiz": (55, 46), "Turkmen": (59, 39), "Samotlor": (76, 61), "Urengoy": (77, 66),
		 "Vankor": (86, 67), "Sakhalin": (147, 52), "Tarim": (84, 39.5), "Daqing": (125, 46.5), "Sumatra": (101.5, 0),
		 "Brunei": (115, 3.5), "Pilbara": (118, -22), "Gippsland": (145, -37.5), "Norway": (7, 61), "Greenland": (-45, 73)},
	power={"Churchill-Falls": (-64, 54), "Itaipu": (-58, -24), "Aswan": (31, 23), "Inga": (15, -2), "Three-Gorges": (107, 31),
		   "Bratsk": (101, 56), "Hoover": (-114, 36), "Snowy": (144, -33)},
	banks={"Nagasaki": (131.9, 33.4), "Los-Angeles": (-118, 35), "Vancouver": (-121, 51), "Winnipeg": (-99, 51), "Guatemala": (-90.5, 15.5), "La-Paz": (-64, -15),
		   "Marrakesh": (-7, 29.5), "Timbuktu": (-3, 17), "Accra": (-2, 8),
		   "Addis-Ababa": (40, 7), "Lusaka": (27, -14), "Luanda": (17, -13), "Mecca": (41.5, 21), "Rome": (11.5, 43),
		   "Kabul": (65, 34), "Kashgar": (77, 38.7), "Chengdu": (102, 29), "Saigon": (106.5, 13), "Alice-Springs": (134, -24),
		   "Brisbane": (151, -26), "Darwin": (132, -15), "Irkutsk": (108, 54), "Magadan": (150, 62)},
	# Coasts and islands: what a navy fights for. Every island group pays from a port, a well and a bank.
	ports={"Aberdeen": (-2.6, 59.0), "San-Francisco": (-121, 38), "New-Orleans": (-91, 31), "Halifax": (-65, 46), "Belfast": (-8, 54.5), "Sapporo": (142, 43), "Kagoshima": (130.8, 31.6), "Santiago-de-Cuba": (-76, 20.5),
		   "Hispaniola": (-71, 19), "Valparaiso": (-71.5, -34), "Guayaquil": (-79.5, -1), "Belem": (-49, -2), "Montevideo": (-57, -33),
		   "Lisbon": (-8.5, 39.3), "Naples": (15, 40), "Alexandria": (29, 31), "Casablanca": (-8, 33), "Lagos": (3, 7),
		   "Cape-Town": (19, -33.5), "Mombasa": (39.5, -4.5), "Mogadishu": (46, 3), "Toamasina": (48.5, -17), "Jeddah": (39.5, 21.5),
		   "Muscat": (58, 22), "Karachi": (65, 26), "Colombo": (84, 5.4), "Taipei": (124, 22.8), "Vladivostok": (134, 45),
		   "Davao": (125, 7.5), "Balikpapan": (116, 0), "Makassar": (120.5, -3), "Port-Moresby": (146, -7.5), "Surabaya": (115, -9),
		   "Fremantle": (116, -33), "Melbourne": (141, -36), "Townsville": (146, -19), "Auckland": (174, -39), "Christchurch": (171, -43.5), "Hobart": (147, -45.5),
		   "Bergen": (6, 60.5), "Murmansk": (34, 68.5), "Nuuk": (-50, 65), "St-Johns": (-57, 48.5), "Petropavlovsk": (162, 55),
		   "Punta-Arenas": (-69, -51)},
	# Forward bases: a rich ore field with gems, two wells and a bank each, all far from every start.
	riches={"Sahara": (10, 24), "West Africa": (-6, 13), "Congo": (23, -3), "Rift": (34, -8), "Kalahari": (21, -22),
			"Sudan": (25, 13), "Arabia": (45, 20.5), "Persia": (59, 32), "Colombia": (-65, 6), "Amazon": (-65, -1.5),
			"Pampas": (-67, -41), "Outback": (126, -27), "Queensland": (140, -24), "Great Plains": (-104, 47), "Yukon": (-130, 63),
			"Kazakhstan": (65, 47), "Siberia": (103, 62), "Mongolia": (92, 47), "Sumatra": (102, -1), "Quebec": (-72, 53),
			"Mexico": (-103, 25), "Borneo": (113.5, 0.5), "New Guinea": (141, -5), "Madagascar": (46.5, -20)},
	waypoints={"Santiago": (-68, -31), "Recife": (-39, -8), "Edinburgh": (-3.5, 56.5), "Cardiff": (-3, 51.2), "Osaka": (135, 34.7), "Sendai": (141, 39.5), "Panama": (-81, 8.5), "Monterrey": (-100, 26), "Edmonton": (-113, 53.5), "Suez": (33, 30), "Istanbul": (27, 41.7),
			   "Warsaw": (21, 52.5), "Volgograd": (44, 50), "Omsk": (73, 55.5), "Chita": (114, 52), "Khabarovsk": (133, 49.5),
			   "Cayenne": (-55, 3), "Oruro": (-66, -20), "Bamako": (-8, 12.5), "Maputo": (32, -24), "Dodoma": (34, -5), "Bangui": (19, 5),
			   "Quetta": (67, 29.5), "Dhaka": (91, 24.5), "Kunming": (102, 25.5), "Xian": (105, 35), "Lhasa": (91, 30), "Adelaide": (138, -34),
			   "Broome": (124, -18.5), "Oslo": (11, 61), "Stockholm": (16.5, 60.5), "Helsinki": (26, 62.5), "Comodoro": (-69, -45)},
	routes=("Edinburgh London Cardiff", "Sendai Tokyo Osaka Fukuoka", "Dublin Belfast", "Vancouver San-Francisco Los-Angeles Hoover Denver Chicago Washington", "Anchorage Edmonton Winnipeg Chicago",
			"Vancouver Edmonton", "Washington New-Orleans Houston Texas Monterrey Mexico-City Guatemala Panama Bogota", "Denver Texas",
			"Los-Angeles Permian Texas", "Washington Ottawa Halifax", "Ottawa Churchill-Falls",
			"Bogota Caracas Cayenne Belem Recife Rio", "Bogota Lima La-Paz Rio", "La-Paz Oruro Santiago Buenos-Aires Montevideo Rio",
			"Santiago Valparaiso", "Buenos-Aires Comodoro Punta-Arenas", "Manaus Cayenne", "Oruro Itaipu Rio",
			"Lisbon Madrid Paris Berlin Warsaw Kyiv Volgograd Moscow", "Berlin Rome Naples", "Berlin Istanbul Ankara Baghdad Tehran Kabul",
			"Warsaw Moscow", "Kyiv Istanbul", "Moscow Helsinki Stockholm Oslo Bergen", "Helsinki Murmansk",
			"Moscow Omsk Novosibirsk Bratsk Irkutsk Chita Khabarovsk Vladivostok", "Omsk Astana Tashkent Kabul Quetta Mumbai",
			"Volgograd Astana", "Tashkent Tehran", "Irkutsk Ulaanbaatar Beijing", "Chita Yakutsk Magadan", "Novosibirsk Samotlor",
			"Khabarovsk Daqing Beijing", "Beijing Xian Kashgar Tashkent", "Xian Chengdu Kunming Bangkok Singapore", "Beijing Hong-Kong Kunming",
			"Bangkok Saigon", "Mumbai Dhaka Kunming", "Dhaka Lhasa Chengdu", "Mumbai Karachi Quetta", "Baghdad Riyadh Mecca Jeddah",
			"Riyadh Dubai Muscat", "Ankara Suez Cairo", "Baghdad Suez",
			"Cairo Alexandria Sirte Algiers Casablanca Marrakesh Dakar", "Cairo Aswan Khartoum Addis-Ababa Nairobi Dodoma Lusaka Pretoria",
			"Dakar Bamako Accra Lagos Abuja Bangui Kinshasa Luanda Johannesburg Cape-Town", "Bamako Timbuktu Hassi Algiers",
			"Khartoum Bangui", "Nairobi Mombasa", "Addis-Ababa Mogadishu", "Johannesburg Pretoria Maputo", "Lusaka Luanda", "Kinshasa Lusaka",
			"Perth Alice-Springs Brisbane", "Fremantle Perth Adelaide Melbourne Canberra Sydney Brisbane Townsville Darwin Broome Perth",
			"Alice-Springs Darwin", "Alice-Springs Adelaide Canberra"),
	city_mines=["Mexico-City", "Bogota", "Buenos-Aires", "Cairo", "Kinshasa", "Pretoria", "Riyadh", "Tehran", "Astana", "Ulaanbaatar",
				"Bangkok", "Canberra", "Denver", "Novosibirsk", "Perth", "Yakutsk", "Anchorage"],
	extra_mines={"Sulawesi": (120.5, -1), "Java": (113.5, -9), "Luzon": (121, 17), "Cuba": (-81, 22.6), "Celebes": (121, -2.5),
				 "New-Zealand": (172, -42), "Newfoundland": (-56, 49), "Greenland": (-42, 70), "Patagonia": (-70, -47), "Sakhalin": (147, 49.5),
				 "Kamchatka": (163, 58), "Labrador": (-68, 57), "Finland": (27, 64)},
	villages=26, farms=14, house_share=0.4,
	floors={"ore": 165, "income": {40: 2600, 60: 5300}, "room": 1000},
	outpost=62,
	landmarks={**{k: LANDMARKS[k] for k in ("bigben", "stbasil", "hagia")}, **WORLD_LANDMARKS},
	# Climate: (lon0, lat0, lon1, lat1, share of ground wooded), the first match counts. Deserts are open ground.
	forests=[
		(-17, 17, 36, 31.5, 0.0), (34, 12, 62, 33, 0.0), (50, 25, 72, 45, 0.02), (75, 36, 112, 45, 0.02),  # Sahara, Arabia, Iran, Gobi
		(114, -31, 142, -18, 0.0), (13, -30, 26, -18, 0.03), (-73, -30, -67, -16, 0.0),  # Outback, Kalahari, Atacama
		(-118, 25, -100, 41, 0.04), (-75, -56, -62, -36, 0.05),  # American deserts, Patagonia
		(-79, -14, -46, 6, 0.62), (8, -8, 31, 7, 0.60), (92, -10, 130, 24, 0.42), (130, -11, 156, 0, 0.5),  # rainforests
		(-17, 4, 8, 11, 0.30), (43, -26, 51, -11, 0.35),  # Guinea, Madagascar
		(60, 54, 180, 72, 0.48), (5, 58, 60, 70, 0.36), (-165, 50, -52, 68, 0.42),  # taiga
		(-95, 30, -66, 50, 0.24), (-128, 40, -117, 50, 0.45), (-12, 41, 60, 58, 0.16),  # eastern America, Pacific northwest, Europe
		(104, 21, 146, 54, 0.20), (142, -40, 154, -10, 0.25), (70, 8, 92, 31, 0.12), (-60, -36, -36, -14, 0.15),
		(-180, 72, 180, 90, 0.0), (-180, -90, 180, 90, 0.08)],
	# Stony desert: broad bands of highland ground, passable and buildable.
	deserts=[(-17, 17, 36, 31.5), (34, 14, 62, 33), (52, 27, 68, 42), (76, 37, 112, 45), (114, -31, 141, -18), (14, -28, 25, -20),
			 (-117, 27, -103, 38)],
	marshes=[(28, 6, 32, 10), (-60, -21, -56, -16), (69, 59, 78, 63), (88, 21.5, 91, 24), (-82, 25, -80, 27)],
	# Boxes (lon0, lat0, lon1, lat1) that check.py wants landing beaches in.
	continents={"North America": (-170, 15, -52, 72), "South America": (-82, -56, -34, 12), "Europe": (-11, 36, 40, 71),
				"Africa": (-18, -35, 51, 36), "Middle East": (34, 12, 60, 37), "Asia": (60, 8, 145, 78),
				"Southeast Asia": (95, -11, 155, 20), "Australia": (112, -40, 154, -11)},
	# High ground that is white whatever the latitude.
	snow_peaks=[(68, 27.5, 102, 40), (-80, -56, -62, -14), (5, 44, 14, 48), (-125, 45, -110, 62), (80, 45, 98, 52)],
)

# The world, deliberately stretched: to scale, Europe would be 40 cells wide. Each band is (edge, cells per degree up
# to the next edge) and all are scaled together to fill the map. Oceans and the far north are narrow, countries with
# players wide. Antarctica is cut off and the side edges run through the Pacific.
WORLD = dict(
	out="world", map="world", title="World: Zero Day", size=(512, 448),
	lon_bands=[(-170, 0.55), (-128, 1.75), (-66, 1.45), (-34, 0.8), (-11, 2.5), (30, 1.6), (66, 2.0), (92, 1.3),
			   (104, 2.0), (146, 1.15), (180, None)],
	lat_bands=[(84, 1.2), (72, 2.6), (60, 4.2), (30, 3.8), (8, 2.6), (-35, 2.0), (-59, None)],
	# Outline, fixed point, enlargement and shift in cells. The shifts keep the seas around them open.
	islands={
		"British Isles": ([(-12, 48.8), (-4.5, 49.1), (0.0, 50.25), (1.45, 50.95), (2.6, 51.8), (2.6, 61.5), (-12, 61.5)],
						  (-3, 54), (1.75, 1.6), (-14, -6)),
		"Japan": ([(128.2, 29.5), (143, 29.5), (147, 42.5), (145.55, 43.6), (145.2, 44.6), (142.0, 45.75), (138.5, 45.5),
				   (131, 36), (129.6, 34.6), (128.2, 33)], (137, 37), (2.1, 1.65), (10, 3)),
	},
	rivers={"Amazonas", "Mississippi", "Missouri", "Nile", "El Bahr el Abyad", "Bahr el Jebel", "Albert Nile", "Congo", "Niger", "Chang Jiang", "Yangtze", "Huang", "Ganges",
			"Indus", "Volga", "Ob", "Lena", "Yenisey", "Danube", "Donau", "Paraná", "Mekong", "Murray", "Amur"},
	river_width=4, lake_rank=0, min_land=40, min_water=24,
	lake_names={"Lake Superior", "Lake Michigan", "Lake Huron", "Lake Erie", "Lake Ontario", "Lake Victoria",
				"Lake Baikal", "Lake Tanganyika", "Lake Winnipeg", "Great Bear Lake", "Great Slave Lake", "Aral Sea"},
	mountains={"ROCKY MOUNTAINS", "ANDES", "HIMALAYAS", "ALPS", "CAUCASUS MTS.", "URAL MOUNTAINS", "TIAN SHAN",
			   "ALTAY MOUNTAINS", "APPALACHIAN MTS.", "ATLAS MOUNTAINS", "GREAT DIVIDING RANGE", "KUNLUN MOUNTAINS",
			   "HINDU KUSH", "KARAKORAM RA.", "PAMIRS", "ZAGROS MOUNTAINS", "KJØLEN MOUNTAINS", "CARPATHIAN MOUNTAINS",
			   "SIERRA MADRE OCCIDENTAL", "ETHIOPIAN HIGHLANDS", "DRAKENSBERG", "STANOVOY RANGE", "VERKHOYANSK RANGE",
			   "ALASKA RANGE"},
	passes=WORLD_PASSES, pass_width=9, strait_width=8,
	# No bridges: these fill bays of Honshu and England, for bases as roomy as the others, and thicken necks and islands
	# that the coast tiler would drop, wide enough to build on behind the beach.
	crossings={
		"Honshu shore": ([(136.6, 35.7), (138.3, 36.3), (139.6, 37.3)], 32),
		"English shore": ([(-1.7, 52.3), (-0.6, 52.5)], 27),
		"Midlands": ([(-1.1, 53.0), (-0.7, 54.9)], 29),
		"Panama": ([(-86.5, 13.5), (-83.5, 9.8), (-80.5, 8.6), (-77, 7.2), (-74.5, 6)], 11),
		"Suez": ([(31, 30.3), (35, 30.3)], 12),
		"Cuba": ([(-83, 22.6), (-79.5, 22.0), (-75.5, 20.4)], 10),
		"Hispaniola": ([(-72.5, 18.9), (-69.5, 18.8)], 11),
		"Italy": ([(9.8, 44.3), (11.9, 42.1), (14.6, 40.3), (15.8, 38.6)], 8),
		"Malaya": ([(99.5, 14), (99.6, 9), (101.8, 5.5)], 9),
		"Java": ([(109.5, -8.6), (116.5, -9.2)], 10),
		"Sri Lanka": ([(84.0, 6.2), (84.2, 4.6)], 11),
		"Taiwan": ([(124.0, 23.6), (123.8, 21.8)], 10),
		"Luzon": ([(121.2, 18), (121, 15), (122.5, 13.5)], 10),
		"Mindanao": ([(124.5, 8.5), (125.6, 7)], 13),
		"Sakhalin": ([(146.4, 52), (146.4, 48.6)], 9),
		"Kyushu": ([(133.0, 33.8), (131.6, 32.8)], 14),
		"Shikoku": ([(135.0, 33.4), (133.2, 32.2)], 18),
		"Scotland": ([(-3.2, 56.4), (-3.4, 59)], 16),
		"Kamchatka": ([(163.5, 60.5), (162.5, 57), (161.5, 54)], 10),
		"New Guinea": ([(144, -6), (148.5, -9.3)], 10),
		"North Island": ([(175.3, -37.8), (175.8, -40)], 12),
		"South Island": ([(172.3, -42.3), (168.8, -45.3)], 11),
		"Tasmania": ([(146.6, -45.2), (147.4, -45.8)], 11),
	},
	straits={
		"Gibraltar": [(-8.0, 35.9), (-5.5, 35.95), (-3.0, 36.0)],
		"Great Belt": [(10.6, 58.2), (11.0, 56.6), (11.0, 55.3), (12.0, 54.5), (14.5, 55.0)],
		"Channel": [(-5.5, 48.9), (-1.0, 49.95), (1.0, 50.45), (2.6, 51.75), (4.0, 53.0)],
		"Bosphorus": [(25.0, 39.4), (26.7, 40.3), (28.2, 40.7), (29.1, 41.2), (30.0, 42.2)],
		"Bothnia": [(19.0, 58.8), (19.3, 60.2), (19.3, 61.5)],
		"Northwest Passage": [(-135, 72.5), (-122, 74.2), (-95, 74.2), (-80, 74.1), (-70, 73.5)],
		"Bab el Mandeb": [(41.0, 15.5), (43.0, 13.0), (45.0, 12.0), (48.0, 12.2)],
		"Hudson Strait": [(-60.0, 61.0), (-70.0, 62.0), (-77.0, 62.8), (-86.0, 60.5)],
		"Red Sea": [(34.6, 27.2), (37.0, 23.5), (39.0, 19.5), (41.0, 15.5)],
		"Hormuz": [(53.5, 26.0), (56.4, 26.4), (57.2, 25.3), (59.5, 24.3)],
	},
	starts={
		"usa": ("Washington", -82.5, 37.6),
		"china": ("Beijing", 113.0, 36.2),
		"russia": ("Moscow", 44.0, 60.5),
		"eu": ("Berlin", 14.5, 50.0),
		"uk": ("London", -1.3, 52.5),
		"india": ("Mumbai", 78.0, 21.8),
		"japan": ("Tokyo", 139.0, 36.3),
		"brazil": ("Rio", -49.5, -18.5),
	},
	# Cells from the anchors: Russia and the EU nearer to a shore, for a shipyard as close as
	# the others', and Britain and Japan where their islands are widest.
	offsets={"russia": (0, -6), "eu": (-2, -6), "uk": (1, -7), "japan": (1, -7)},
	start_land=9, start_clear=20, start_open=13, **WORLD_PLACES,
	labels={
		"Alaska": (-154, 65), "Canada": (-108, 57), "Greenland": (-42, 74), "Mexico": (-102, 23.5), "Amazon": (-60, -6),
		"Andes": (-69, -27), "Argentina": (-66, -38), "Sahara": (8, 23), "Congo": (22, -3), "South Africa": (23, -29),
		"Middle East": (46, 24), "Iran": (56, 33), "Siberia": (100, 65), "Kazakhstan": (68, 48), "Himalayas": (85, 30),
		"SE Asia": (102, 16), "Indonesia": (113, -1), "Australia": (134, -25), "New\nZealand": (171, -48.5),
		"Rocky Mts": (-111, 45), "Scandinavia": (15, 65), "Spain": (-4, 40), "Turkey": (34, 39),
		"ATLANTIC": (-40, 32), "SOUTH ATLANTIC": (-15, -28), "INDIAN OCEAN": (77, -22), "PACIFIC": (-145, 10),
		"PACIFIC ": (160, 12), "Mediterranean": (18, 34.5), "Black Sea": (34, 43.4),
	},
)

REGIONS = {"europe": EUROPE, "central-europe": CENTRAL, "world": WORLD}
