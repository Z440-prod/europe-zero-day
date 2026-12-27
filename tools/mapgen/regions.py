"""What each generated map covers: framing, geography and the places on it.

Coordinates are (lon, lat). `python3 geo.py NAME` and `python3 build.py NAME` pick an entry of REGIONS.
"""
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
}

# Water forced open, so fleets can move between the seas.
STRAITS = {
    "Great Belt": [(10.6, 58.2), (11.0, 56.6), (11.0, 55.3), (11.6, 54.4)],
    "Gibraltar": [(-7.5, 35.9), (-5.5, 35.95), (-3.5, 36.0)],
    "Dardanelles": [(25.6, 40.0), (26.7, 40.4), (28.2, 40.7), (29.0, 41.4), (29.4, 41.9)],
}

# Where each country starts.
STARTS = {
    "uk": ("London", -1.2, 52.0),
    "france": ("Paris", 2.35, 48.85),
    "germany": ("Berlin", 13.0, 52.4),
    "italy": ("Rome", 12.6, 42.1),
    "spain": ("Madrid", -3.7, 40.4),
    "poland": ("Warsaw", 21.0, 52.2),
    "ukraine": ("Kyiv", 30.5, 50.4),
    "russia": ("Moscow", 37.4, 55.7),
    "turkey": ("Ankara", 32.6, 39.8),
    "sweden": ("Stockholm", 17.6, 59.5),
}


CAPITALS = {
    "Dublin": (-6.3, 53.35), "Lisbon": (-9.0, 38.8), "Brussels": (4.35, 50.85), "Amsterdam": (5.0, 52.3),
    "Copenhagen": (12.4, 55.65), "Oslo": (10.75, 59.95), "Helsinki": (24.9, 60.3), "Riga": (24.1, 56.95),
    "Vilnius": (25.3, 54.7), "Minsk": (27.55, 53.9), "Prague": (14.4, 50.05), "Vienna": (16.3, 48.2),
    "Budapest": (19.1, 47.5), "Bern": (7.5, 46.95), "Belgrade": (20.45, 44.75), "Bucharest": (26.1, 44.45),
    "Sofia": (23.3, 42.7), "Athens": (23.6, 38.1), "Istanbul": (28.7, 41.15), "Algiers": (3.0, 36.6),
}
EXCHANGES = {"Frankfurt": (8.7, 50.1), "Marseille": (5.4, 43.45), "Milan": (9.2, 45.5),
             "St-Petersburg": (30.3, 59.8), "Manchester": (-2.2, 53.5)}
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



EUROPE = dict(
	out="", map="europe", title="Europe: Zero Day", size=(384, 336), margin=12,
	frame=FRAME, rivers=RIVERS, river_width=4, ford_start=12, ford_spacing=26, lake_rank=4, min_land=70, min_water=50,
	mountains=MOUNTAINS, passes=PASSES, pass_width=9, crossings=CROSSINGS, straits=STRAITS,
	starts=STARTS, start_land=8, start_clear=18, start_open=13, high_cut=0.45,
	capitals=CAPITALS, exchanges=EXCHANGES, airports=AIRPORTS, oil=OIL, power=POWER,
	banks={"Luxembourg": (6.1, 49.6), "Zurich": (8.5, 47.4), "Edinburgh": (-3.2, 56.0),
		   "Hamburg": (10.0, 53.55), "Turin": (7.7, 45.1), "Krakow": (20.0, 50.1),
		   "Valencia": (-0.4, 39.5), "Bursa": (29.1, 40.2), "Kharkiv": (36.2, 50.0),
		   "Tallinn": (24.7, 59.4), "Tula": (37.6, 54.2), "Malmo": (13.0, 55.6)},
	ports={"Rotterdam": (4.4, 51.9), "Le Havre": (0.1, 49.5), "Genoa": (8.9, 44.4), "Gdansk": (18.6, 54.35),
		   "Odesa": (30.7, 46.5), "Piraeus": (23.6, 37.9), "Bilbao": (-3.0, 43.3), "Liverpool": (-3.0, 53.4),
		   "Bergen": (5.3, 60.4), "Varna": (27.9, 43.2), "Klaipeda": (21.1, 55.7), "Antalya": (30.7, 36.9)},
	waypoints={"Sundsvall": (17.3, 62.4), "Umea": (20.3, 63.8), "Lulea": (22.2, 65.6),
			   "Oulu": (25.5, 65.0), "Tampere": (23.8, 61.5)},
	routes=("Manchester London Paris Brussels Amsterdam Hamburg", "Copenhagen Stockholm Oslo",
			"Stockholm Sundsvall Umea Lulea Oulu Tampere Helsinki",
			"Paris Luxembourg Frankfurt Berlin Warsaw Minsk Moscow", "Paris Bern Milan Rome",
			"Lisbon Madrid Barcelona Marseille Milan Vienna Budapest Belgrade Sofia Athens",
			"Madrid Bordeaux Paris", "Brussels Frankfurt Munich Vienna", "Hamburg Berlin Prague Vienna",
			"Berlin Krakow Lviv Kyiv Kharkiv Moscow", "Warsaw Vilnius Riga Tallinn St-Petersburg Helsinki",
			"Stockholm Gothenburg Copenhagen", "Vilnius Minsk Kyiv Odesa Bucharest Sofia Istanbul Ankara",
			"Budapest Bucharest Istanbul Izmir", "Warsaw Krakow Budapest", "Moscow St-Petersburg",
			"Prague Krakow", "Munich Milan", "Lyon Paris", "Marseille Lyon Bern", "Kyiv Budapest"),
	city_mines=list(CAPITALS)[::2] + list(AIRPORTS), extra_mines={}, urban_areas=[], villages=40, farms=36,
	forests=FORESTS, forest_scale=7, marshes=MARSHES,
)

# Central Europe, for 1v1 and 2v2: about 8.6 km a cell against Europe's 13 or so.
CENTRAL = dict(
	out="central-europe", map="central-europe", title="Central Europe: Zero Day", size=(152, 128), margin=0,
	frame=[(2.6, 44.2), (2.6, 54.1), (19.0, 44.2), (19.0, 54.1), (11.0, 44.0), (11.0, 54.3)],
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

REGIONS = {"europe": EUROPE, "central-europe": CENTRAL}
