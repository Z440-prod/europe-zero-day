"""Famous places, composed from RA civilian art. Each becomes a map-local actor type with its own name.

"at" is (lon, lat), or a start country, where the landmark stands beside that country's starting position.
Parts are (actor, dx, dy) from the top left; the first one carries the name. Walls leave wide gates.
"""


def ring(w, h, gate=2, kind="brik"):
    """Curtain walls with one gate in the south face."""
    cells = [(x, y) for x in range(w) for y in range(h) if x in (0, w - 1) or y in (0, h - 1)]
    mx = (w - gate) // 2
    return [(kind, x, y) for x, y in cells if not (y == h - 1 and mx <= x < mx + gate)]


def row(kind, n, step=2, y=0, x=0):
    return [(kind, x + i * step, y) for i in range(n)]


def fill(kind, x, y, w, h):
    return [(kind, x + i, y + j) for i in range(w) for j in range(h)]


LANDMARKS = {
    # Start capitals. The first part names the place; "oilb", "miss" and "bio" are used for their looks only.
    "bigben": ("Big Ben", "uk", [("v01", 2, 0), ("v10", 0, 1), ("v10", 5, 1)]),
    "eiffel": ("Eiffel Tower", "france", [("oilb", 2, 2), *fill("v18", 0, 0, 1, 6), *fill("v18", 5, 0, 1, 6)]),
    "brandenburg": ("Brandenburg Gate", "germany", [("v10", 0, 1), *row("brik", 3, 2, 0, 2), *row("brik", 3, 2, 1, 2),
                                                    ("v10", 8, 1)]),
    "colosseum": ("Colosseum", "italy", [("v15", 2, 2), *ring(5, 5, 1)]),
    "royalpalace": ("Royal Palace", "spain", [("miss", 2, 0), ("v10", 0, 1), ("v10", 6, 1),
                                              *fill("v18", 0, 4, 2, 1), *fill("v18", 5, 4, 2, 1)]),
    "culturepalace": ("Palace of Culture", "poland", [("bio", 2, 1), ("v10", 0, 1), ("v10", 0, 3), ("v10", 5, 1),
                                                      ("v10", 5, 3)]),
    "lavra": ("Kyiv Pechersk Lavra", "ukraine", [("v01", 2, 2), ("v01", 5, 2), *ring(9, 6)]),
    "stbasil": ("Saint Basil's Cathedral", "russia", [("miss", 2, 1), ("v01", 0, 1), ("v01", 5, 1),
                                                      *row("brik", 4, 2, 0, 0)]),
    "anitkabir": ("Anitkabir", "turkey", [("miss", 1, 0), *row("brik", 6, 1, 4, 0), *row("brik", 2, 5, 5, 0)]),
    "cityhall": ("Stockholm City Hall", "sweden", [("v01", 0, 0), ("v10", 3, 1), ("v10", 4, 1)]),
    # Elsewhere.
    "acropolis": ("Acropolis", (23.72, 37.98), [("v01", 2, 2), *ring(6, 6, 2)]),
    "hagia": ("Hagia Sophia", (28.98, 41.01), [("miss", 1, 0), ("v10", 0, 0), ("v10", 4, 0)]),
    "pisa": ("Leaning Tower of Pisa", (10.4, 43.72), [("v10", 0, 0), ("v01", 2, 0)]),
    "atomium": ("Atomium", (4.34, 50.9), [("bio", 1, 1), *fill("v15", 0, 0, 4, 1), *fill("v15", 0, 3, 4, 1)]),
    "kinderdijk": ("Kinderdijk Windmills", (5.2, 52.0), [("windmill", 0, 0), *row("windmill", 3, 3, 0, 3)]),
    "schonbrunn": ("Schonbrunn Palace", (16.31, 48.18), [("miss", 2, 0), ("v10", 0, 1), ("v10", 6, 1),
                                                         *fill("v18", 2, 4, 3, 2)]),
    "praguecastle": ("Prague Castle", (14.40, 50.09), [("v01", 2, 2), *ring(6, 6, 2)]),
    "neuschwanstein": ("Neuschwanstein Castle", (10.75, 47.56), [("v01", 2, 2), *ring(6, 6, 2)]),
    "stonehenge": ("Stonehenge", (-1.83, 51.18), ring(5, 5, 1)),
    "edinburgh": ("Edinburgh Castle", (-3.2, 55.95), [("v01", 2, 2), *ring(6, 6, 2)]),
}
