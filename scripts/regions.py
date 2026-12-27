# /// script
# requires-python = ">=3.12"
# dependencies = ["rasterio>=1.4", "numpy>=2", "scipy>=1.14", "shapely>=2.1"]
# ///
"""Divide the water into one region per water name the map labels (decisions/027).

    uv run scripts/regions.py DEM NAMES OUTLINES DRYING LAND KNOWN OVERRIDES OUT.geojsons \\
        --gnis=GNIS_WA.txt ... --cgn=CGN_BC.csv --bbox=W,S,E,N --report=REPORT.json \\
        [--mask=water-mask.png [--mask-only]]

Reads the depth grid, the labelled names (scripts/names.py), the two gazetteers' outlines
(scripts/region_outlines.py), the ground that dries at low tide, the charts' and the
province's land (scripts/region_land.py), the gazetteers' islands and towns (to tell repeated
names apart), the names sighting reports use (regions-known.tsv) and the hand-kept corrections
(regions-overrides.json). Nothing comes from OpenStreetMap, so the regions keep the
gazetteers' and governments' terms, not the ODbL.
Writes one region per line, its `name` as a card would say it and `base` as the map labels it,
and a report of the names that are no region and the regions in pieces.

Everything is worked out on a grid of about 90 m in longitude and latitude, in steps:

1. Water: the depth grid below zero, and ground that dries, less the charts' and province's
   land, and only where it reaches the open sea: a lake cut off from it is left out.
2. Names: each labelled water name and place, less coves and bights reports don't name, a
   chart's navigation ranges and the hand-kept drops; with its outlines, if either source has
   one near the label.
3. Seeds: outlines, largest first so the smallest nested one wins; then each name with only a
   point takes the water its shore encloses, or, failing that, the water along its shore.
4. Growth: every other water cell joins the nearest seed, a ring at a time through the water.
   On the outer coast, open water far from any name's own is the coast's.
5. Skirt: each region reaches about 300 m onto the land beside it.
6. Polygons, smoothed together so neighbours still share their edges.

With --mask, the grid of step 1 is also written, before any region touches it, as a 1-bit PNG
beside a JSON file that places it (decisions/028); --mask-only stops there, so only the depth grid,
the drying outlines and the land are read; the other arguments are not used.
"""

import argparse
import collections
import json
import math
import os
import re
import struct
import zlib

import numpy as np
import rasterio
import shapely
import csv
from rasterio.enums import Resampling
from rasterio.features import rasterize, shapes
from rasterio.transform import from_bounds, rowcol
from rasterio.windows import from_bounds as window_from_bounds
from scipy import ndimage
from shapely.geometry import Point, mapping, shape
from shapely.ops import unary_union

# The grid, in degrees: about 93 m each way at 48°N.
DX, DY = 0.00125, 0.000833
CELL_KM = 0.093
# How far a name with only a point is looked for around its label, by the zoom its label
# appears from; at least about 500 m, since a label sits up to 300 m off its shore.
RADIUS_KM = {6: 6, 7: 4, 8: 3, 9: 2, 10: 1.2, 11: 0.6, 12: 0.35, 13: 0.25}
MIN_RADIUS = 5
# The widths of mouth a bay is closed across, in cells, smallest first: up to about 3 km.
MOUTHS = (3, 5, 8, 12, 16)
# A piece of a region smaller than this, cut off from the rest, rejoins its neighbours.
MIN_PIECE = 25  # cells, about 0.2 km²
# How far a region reaches onto the land beside it.
SKIRT = 3  # cells, about 300 m
# A channel's kinds of name: water between shores, rather than a bay a shore encloses.
BETWEEN_SHORES = ("channel", "passage", "pass", "reach", "narrows", "narrow")


def png_1bit(bits):
    """A 1-bit greyscale PNG of a 2-D boolean array: True is white (1), False black (0), rows
    from the top. The pixels of a row are packed eight to a byte, the first at the high bit."""
    rows, cols = bits.shape
    packed = np.packbits(bits, axis=1)  # pads each row with zeros to a whole byte
    raw = np.concatenate([np.zeros((rows, 1), np.uint8), packed], axis=1)  # filter type 0 first
    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", cols, rows, 1, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw.tobytes(), 9)) + chunk(b"IEND", b""))


# The mask's licence, as places-regions.json says it (scripts/regions_list.ts): nothing here is
# from OpenStreetMap.
MASK_ABOUT = ("The sea as a grid of about 90 m: a cell is water where the depth grid is below zero, or the ground dries at "
              "low tide, less the land NOAA's charts and British Columbia draw, and only where it reaches the open sea "
              "without passing a lock. Row 0 of the picture is the northern edge and column 0 the western; a cell is "
              "cell[0] degrees of longitude wide and cell[1] degrees of latitude high. A channel narrower than a cell is land to it.")


def write_mask(path, water, bbox):
    """The water grid as a PNG at `path` and, beside it, a JSON file that says where the grid lies."""
    W, S, E, N = bbox
    rows, cols = water.shape
    for p, data in ((path, png_1bit(water)),
                    (os.path.splitext(path)[0] + ".json", json.dumps({
                        "about": MASK_ABOUT,
                        "bbox": [W, S, E, N],
                        "width": cols, "height": rows,
                        "cell": [DX, DY],
                        "water": 1,
                        "sources": "NOAA's Coastal Relief Model, Natural Resources Canada's West Coast DEM and GEBCO for the depths "
                                   "(decisions 001, 009); the ground that dries at low tide and the land of NOAA's charts, from "
                                   "NOAA; British Columbia's terrestrial boundary, from the province (decision 027)",
                        "licence": "Public domain in the US; Canadian data under the Open Government Licence – Canada; "
                                   "British Columbia's land under the Open Government Licence – British Columbia",
                        "attribution": "Contains information licensed under the Open Government Licence – Canada and the "
                                       "Open Government Licence – British Columbia",
                    }, indent=1, ensure_ascii=False).encode() + b"\n")):
        with open(p + ".new", "wb") as f:
            f.write(data)
        os.replace(p + ".new", p)


def norm(name):
    n = name.lower().replace("harbour", "harbor").replace("strait of juan de fuca", "juan de fuca strait")
    return re.sub(r"\s+", " ", n).strip()


def generic(name):
    words = name.lower().split()
    return words[-1] if words else ""


def km(a, b):
    x = math.radians(b[0] - a[0]) * math.cos(math.radians((a[1] + b[1]) / 2))
    return 6371 * math.hypot(x, math.radians(b[1] - a[1]))


def disc(r):
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return (x * x + y * y) <= r * r


def enclosed_by(land, r):
    """Land and the water it encloses once its gaps up to 2r wide are closed: grow the land to
    close the mouths, fill what is then cut off from the edge, and shrink the land back."""
    grown = ndimage.binary_dilation(land, structure=disc(r), border_value=0)
    filled = ndimage.binary_fill_holes(grown)
    return ndimage.binary_erosion(filled, structure=disc(r), border_value=1) | land


# A part of a land polygon narrower than this, in cells, can fall between the cells' centres.
THIN = 1.5
# How much finer than a cell the land is drawn to decide a cell beside a thin part: about 18 m.
FINE = 5
EIGHT = np.ones((3, 3), bool)
SIDES = ndimage.generate_binary_structure(2, 1)


def joined_across(fine, cells, groups, structure):
    """Whether water runs across the middle one of 3 by 3 cells, from one of the groups its
    neighbours fall into to another. `fine` is the water drawn FINE times finer, `cells` the cells
    whose water counts, and `structure` how that water joins: at corners too, or only side to side."""
    pieces, _ = ndimage.label(fine & np.kron(cells, np.ones((FINE, FINE), bool)), structure=structure)
    across = np.unique(pieces[FINE:2 * FINE, FINE:2 * FINE])
    groups = np.kron(groups, np.ones((FINE, FINE), int))
    return any(len(np.unique(groups[(pieces == k) & (groups > 0)])) > 1 for k in across if k)


def land_cells(polygons, water, out_shape, transform):
    """The cells that are land. A cell is land when its centre lies in one of the shapes, as
    before; that alone lets a spit about a cell wide, such as Ediz Hook, come out as dashes with
    water between them, and a route by sea go through a gap. So each cell that a part of a shape
    narrower than THIN cells touches is decided on its own, if it is water and would separate
    the water around it: its eight neighbours that are water fall into two or more groups that
    don't touch each other. Such a cell becomes land unless the shapes, drawn FINE times finer,
    leave water running across it from one group to another. That water may run through the
    neighbours that are water, or clip the corner of one that is land, as a narrow channel does
    on its way across; but there it must join side to side, since a spit drawn finely can be one
    pixel wide and let water past at a corner. A gap in a spit becomes land; a
    lagoon's mouth, a pass between two shapes or a channel like Malibu Rapids stays water
    wherever the drawn land leaves water through it; and an islet or the side of a spit gains
    nothing, since a cell there separates nothing. Every candidate is counted as land until it
    is decided, so a gap two cells wide is closed one cell at a time, and a channel through two
    candidates keeps whichever of them it needs."""
    land = rasterize(((s, 1) for s in polygons), out_shape=out_shape, transform=transform, dtype=np.uint8) == 1
    rows, cols = out_shape
    inv = ~transform
    def to_grid(xy):
        c, r = inv * (xy[:, 0], xy[:, 1])
        return np.column_stack([c, r])
    grid = shapely.transform(np.array(polygons, dtype=object), to_grid)  # in cells, so a buffer's distance is in cells
    tree = shapely.STRtree(grid)
    # 1. The candidates: the water cells the thin parts touch, and a window around each part.
    pending = np.zeros(out_shape, bool)
    windows = []
    for g in grid:
        thin = g.difference(g.buffer(-THIN / 2, quad_segs=2).buffer(THIN / 2, quad_segs=2))
        for part in getattr(thin, "geoms", [thin]):
            if part.is_empty or part.area < 0.25:  # a sliver at a corner the opening rounded
                continue
            # Reach half a cell into the wider land beside it, so the cells it touches meet that land.
            part = part.buffer(0.5, quad_segs=2).intersection(g)
            if part.is_empty:
                continue
            b0, a0, b1, a1 = part.bounds
            # Two cells of margin, so every touched cell's neighbours are in the window.
            c0, r0 = max(0, int(b0) - 2), max(0, int(a0) - 2)
            c1, r1 = min(cols, int(b1) + 3), min(rows, int(a1) + 3)
            if c1 <= c0 or r1 <= r0:
                continue  # outside the grid, when the land reaches beyond --bbox
            touched = rasterize([(part, 1)], out_shape=(r1 - r0, c1 - c0), transform=rasterio.Affine.translation(c0, r0),
                                dtype=np.uint8, all_touched=True) == 1
            touched &= water[r0:r1, c0:c1] & ~land[r0:r1, c0:c1]
            if touched.any():
                pending[r0:r1, c0:c1] |= touched
                windows.append((r0, c0, r1, c1, touched))
    candidates = int(pending.sum())
    # 2. Each candidate, decided on the land drawn finely in its part's window.
    added = 0
    for r0, c0, r1, c1, touched in windows:
        # The shapes in the window, clipped to it: rasterio reads every vertex in Python.
        near = [g for g in shapely.clip_by_rect(grid[tree.query(shapely.box(c0, r0, c1, r1))], c0, r0, c1, r1) if not g.is_empty]
        if not near:
            continue
        fine_land = rasterize(((g, 1) for g in near),
                              out_shape=((r1 - r0) * FINE, (c1 - c0) * FINE),
                              transform=rasterio.Affine(1 / FINE, 0, c0, 0, 1 / FINE, r0), dtype=np.uint8) == 1
        for i, j in zip(*np.nonzero(touched)):
            r, c = r0 + i, c0 + j
            if not pending[r, c]:
                continue  # decided from another part's window
            pending[r, c] = False
            if not (0 < r < rows - 1 and 0 < c < cols - 1):
                continue  # at the grid's edge: left as the centres say
            # The water around it, counting the undecided candidates as land.
            open_ = water[r - 1:r + 2, c - 1:c + 2] & ~land[r - 1:r + 2, c - 1:c + 2] & ~pending[r - 1:r + 2, c - 1:c + 2]
            ring = open_.copy()
            ring[1, 1] = False
            groups, n = ndimage.label(ring, structure=EIGHT)
            if n < 2:
                continue  # it separates nothing
            fine = ~fine_land[(i - 1) * FINE:(i + 2) * FINE, (j - 1) * FINE:(j + 2) * FINE]
            wet = water[r - 1:r + 2, c - 1:c + 2] & ~pending[r - 1:r + 2, c - 1:c + 2]
            joins = joined_across(fine, open_, groups, EIGHT) or joined_across(fine, wet, groups, SIDES)
            if not joins:
                land[r, c] = True
                added += 1
    print(f"land: {added} of {candidates} cells beside thin land made land, where the land drawn finely leaves no water across them")
    return land


def sea_of(water, locks):
    """The water that reaches the open sea, at the box's western edge, without passing a lock."""
    comp, _ = ndimage.label(water & ~locks, structure=EIGHT)
    sea = np.unique(comp[:, 0][comp[:, 0] > 0])
    return np.isin(comp, sea)


def lines(path):
    """The features of a GeoJSON text sequence, with or without record separators."""
    for line in open(path):
        line = line.strip("\x1e \n")
        if line:
            yield json.loads(line)


def gazetteer_places(gnis_files, cgn_file):
    """Islands and towns from the two gazetteers, to tell repeated water names apart: GNIS's
    islands and populated places; CGNDB's islands, cities, towns, villages, district
    municipalities and communities, by their English or undetermined names only, so a rule
    never picks an Indigenous name for a card (Peter, 2026-10-28). Each is (name, lon, lat,
    kind, id), the id being the gazetteer's own: "GNIS <feature id>" or "CGNDB <key>"."""
    places = []
    for path in gnis_files:
        for r in csv.DictReader(open(path, encoding="utf-8-sig"), delimiter="|"):
            kind = {"Island": "island", "Populated Place": "town"}.get(r["feature_class"])
            if kind and "(historical)" not in r["feature_name"]:
                places.append((r["feature_name"], float(r["prim_long_dec"]), float(r["prim_lat_dec"]), kind,
                               f"GNIS {r['feature_id']}"))
    towns = {"CITY", "TOWN", "VILG", "MUN1"}
    for r in csv.DictReader(open(cgn_file, encoding="utf-8-sig")):
        if r["ISO Language Code"] not in ("eng", "und"):
            continue
        kind = "island" if r["Concise Code"] == "ISL" else "town" if r["Concise Code"] in towns or (
            r["Concise Code"] == "UNP" and r["Generic Term"] == "Community") else None
        if kind:
            places.append((r["Geographical Name"], float(r["Longitude"]), float(r["Latitude"]), kind,
                           f"CGNDB {r['CGNDB ID']}"))
    return places


def main():
    ap = argparse.ArgumentParser()
    for arg in ("dem", "names", "outlines", "drying", "land", "known", "overrides", "out"):
        ap.add_argument(arg)
    ap.add_argument("--gnis", action="append", required=True)
    ap.add_argument("--cgn", required=True)
    ap.add_argument("--bbox", required=True)
    ap.add_argument("--report", required=True)
    ap.add_argument("--mask", help="also write the water grid of step 1 as this 1-bit PNG, with a JSON file beside it")
    ap.add_argument("--mask-only", action="store_true", help="stop after writing the mask")
    a = ap.parse_args()
    W, S, E, N = map(float, a.bbox.split(","))
    cols, rows = round((E - W) / DX), round((N - S) / DY)
    T = from_bounds(W, S, E, N, cols, rows)

    # 1. Water.
    with rasterio.open(a.dem) as d:
        elev = d.read(1, window=window_from_bounds(W, S, E, N, d.transform), out_shape=(rows, cols), resampling=Resampling.average)
    water = (elev < 0) & (elev > -20000)
    del elev
    water |= rasterize(((f["geometry"], 1) for f in lines(a.drying)), out_shape=(rows, cols), transform=T,
                       dtype=np.uint8, all_touched=True) == 1
    land = [f for f in lines(a.land)]
    # The land's own shapes, to tell a sizeable island from an islet when qualifying a name.
    land_shapes = [shape(f["geometry"]) for f in land if f["properties"]["source"] != "lock"]
    # Only water that reaches the open sea, at the box's western edge, without passing a lock:
    # a lake below the grid's zero, as Lake Washington is behind the Ballard Locks, or a pond
    # behind a dike, is left out. Fresh water waits (Peter, 2026-10-28).
    locks = rasterize(((f["geometry"], 1) for f in land if f["properties"]["source"] == "lock"),
                      out_shape=(rows, cols), transform=T, dtype=np.uint8, all_touched=True) == 1
    del land
    # Each polygon on its own, so that two islands of one feature are two shapes to land_cells.
    water = sea_of(water & ~land_cells([p for s in land_shapes for p in getattr(s, "geoms", [s])], water, (rows, cols), T), locks)
    print(f"grid {rows} by {cols}, {int(water.sum())} cells of water")
    if a.mask_only and not a.mask:
        ap.error("--mask-only needs --mask")
    if a.mask:
        write_mask(a.mask, water, (W, S, E, N))
    if a.mask_only:
        return

    known = {norm(r.split("\t")[0]): int(r.split("\t")[1]) for r in open(a.known).read().splitlines()[1:]}
    ov = json.load(open(a.overrides))

    # 2. Names: one region per name and place, so two Rocky Bays are two regions.
    groups = []
    for f in lines(a.names):
        p = f["properties"]
        x, y = f["geometry"]["coordinates"]
        if p["kind"] != "water" or not (W <= x <= E and S <= y <= N):
            continue
        same = next((g for g in groups if g["key"] == norm(p["name"]) and km(g["points"][0], (x, y)) < 15), None)
        if same:
            same["points"].append((x, y))
            same["minzoom"] = min(same["minzoom"], p["minzoom"])
        else:
            groups.append({"name": p["name"], "key": norm(p["name"]), "points": [(x, y)], "minzoom": p["minzoom"], "also": []})

    def near(g, entry):
        return "near" not in entry or km(g["points"][0], entry["near"]) < 5

    kept = []
    for g in groups:
        if any(e["name"] == g["name"] and near(g, e) for e in ov["drop"]):
            continue
        if generic(g["name"]) in ("cove", "bight") and known.get(g["key"], 0) < 2:
            continue
        if generic(g["name"]) == "range":
            continue
        for e in ov["rename"]:
            if e["name"] == g["name"] and near(g, e):
                g["name"] = e["to"]
        kept.append(g)
    for e in ov["merge"]:
        into = next((g for g in kept if g["name"] == e["into"]), None)
        for g in [g for g in kept if g["name"] == e["name"]]:
            if into and km(g["points"][0], into["points"][0]) < 10:
                into["points"] += g["points"]
                into["minzoom"] = min(into["minzoom"], g["minzoom"])
                into["also"].append(g["key"])
                kept.remove(g)
    print(f"{len(groups)} labelled water names, {len(kept)} kept")
    groups = kept

    outlines = collections.defaultdict(list)
    for f in lines(a.outlines):
        outlines[norm(f["properties"]["name"])].append(shape(f["geometry"]).buffer(0))
    for g in groups:
        here = [o for k in [g["key"], *g["also"]] for o in outlines.get(k, []) if o.distance(Point(g["points"][0])) < 0.05]
        g["outline"] = unary_union(here) if here else None

    # 3. Seeds: outlines, largest first, so the smallest nested one wins.
    labels = np.zeros((rows, cols), dtype=np.int32)
    for i in sorted((i for i, g in enumerate(groups) if g["outline"]), key=lambda i: -groups[i]["outline"].area):
        burn = rasterize([(mapping(groups[i]["outline"]), 1)], out_shape=(rows, cols), transform=T, dtype=np.uint8)
        labels[(burn == 1) & water] = i + 1
    # A name with only a point takes the water its shore encloses; a channel, or a bay reports
    # name or the map labels early, that encloses nothing takes the water along its shore.
    shapeless = set()
    for i, g in sorted(((i, g) for i, g in enumerate(groups) if not g["outline"]), key=lambda ig: ig[1]["minzoom"]):
        rc = max(int(RADIUS_KM.get(int(g["minzoom"]), 0.25) / CELL_KM), MIN_RADIUS)
        claimed = False
        for (x, y) in g["points"]:
            row, col = rowcol(T, x, y)
            if not (0 <= row < rows and 0 <= col < cols):
                continue
            # A label's zoom says little of a narrow bay's length, so look at least 3.7 km around it.
            pad = max(4 * rc, 40)
            r0, r1, c0, c1 = max(row - pad, 0), min(row + pad + 1, rows), max(col - pad, 0), min(col + pad + 1, cols)
            wat, sub = water[r0:r1, c0:c1], labels[r0:r1, c0:c1]
            rr, cc = row - r0, col - c0
            yy, xx = np.ogrid[0:wat.shape[0], 0:wat.shape[1]]
            dist2 = (yy - rr) ** 2 + (xx - cc) ** 2
            for mouth in sorted({*MOUTHS, max(rc // 2, 3), rc}):
                comp, n = ndimage.label(enclosed_by(~wat, mouth) & wat, structure=np.ones((3, 3)))
                if not n:
                    continue
                ys, xs = np.nonzero(comp)
                k = np.argmin((ys - rr) ** 2 + (xs - cc) ** 2)
                if (ys[k] - rr) ** 2 + (xs[k] - cc) ** 2 > (rc // 2 + 2) ** 2:
                    continue
                pick = comp == comp[ys[k], xs[k]]
                if pick.sum() > 0.4 * wat.size:
                    continue
                sub[pick] = i + 1
                claimed = True
                break
            if claimed:
                continue
            if generic(g["name"]) in BETWEEN_SHORES or known.get(g["key"], 0) >= 1 or g["minzoom"] <= 11:
                # The label's distance from the shore is the measure: the water near the label no
                # farther from land than the label, give or take a quarter.
                to_land = ndimage.distance_transform_edt(wat)
                d0 = to_land[rr, cc] if wat[rr, cc] else 1
                band = wat & (to_land <= 1.25 * d0 + 2) & (dist2 <= max(3 * rc // 2, 2 * d0) ** 2)
                comp, n = ndimage.label(band, structure=np.ones((3, 3)))
                if n:
                    ys, xs = np.nonzero(comp)
                    k = np.argmin((ys - rr) ** 2 + (xs - cc) ** 2)
                    sub[comp == comp[ys[k], xs[k]]] = i + 1
                    claimed = True
        if not claimed:
            shapeless.add(i)
    # Every label lies in its own region, where it is on water.
    for i, g in enumerate(groups):
        if i in shapeless:
            continue
        for (x, y) in g["points"]:
            row, col = rowcol(T, x, y)
            if 1 <= row < rows - 1 and 1 <= col < cols - 1:
                labels[row - 1:row + 2, col - 1:col + 2][water[row - 1:row + 2, col - 1:col + 2]] = i + 1

    # 4. Growth through the water, a ring at a time, so a cell joins the seed nearest it by water.
    def grow(within):
        steps = np.where(labels > 0, 0, -1).astype(np.int32)
        flat_l, flat_w, flat_s = labels.ravel(), within.ravel(), steps.ravel()
        frontier, step = np.flatnonzero(flat_l > 0), 0
        while frontier.size:
            step += 1
            src_all, dst_all = [], []
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
                c = frontier % cols + dc
                src = frontier[(c >= 0) & (c < cols)]
                dst = src + dr * cols + dc
                ok = (dst >= 0) & (dst < flat_l.size)
                src, dst = src[ok], dst[ok]
                ok = flat_w[dst] & (flat_l[dst] == 0)
                src_all.append(src[ok])
                dst_all.append(dst[ok])
            dst, first = np.unique(np.concatenate(dst_all), return_index=True)
            flat_l[dst] = flat_l[np.concatenate(src_all)[first]]
            flat_s[dst] = step
            frontier = dst
        return steps

    steps = grow(water)
    # A small piece cut off from its region rejoins whatever it touches; the piece holding the
    # label, or else the largest, stays.
    for v, sl in enumerate(ndimage.find_objects(labels), start=1):
        if sl is None or v > len(groups):
            continue
        comp, n = ndimage.label(labels[sl] == v, structure=np.ones((3, 3)))
        if n <= 1:
            continue
        sizes = ndimage.sum(np.ones_like(comp), comp, index=range(1, n + 1))
        keep = int(np.argmax(sizes)) + 1
        row, col = rowcol(T, *groups[v - 1]["points"][0])
        r, c = row - sl[0].start, col - sl[1].start
        if 0 <= r < comp.shape[0] and 0 <= c < comp.shape[1] and comp[r, c]:
            keep = comp[r, c]
        for k in range(1, n + 1):
            if k != keep and sizes[k - 1] < MIN_PIECE:
                labels[sl][comp == k] = 0
    steps = np.maximum(steps, grow(water))

    # On the outer coast, past the mouth of the Strait of Juan de Fuca, open water more than 1.5 km
    # from a name's own is the coast's. Sheltered water, as Grays Harbor's, is what closing the
    # land over gaps of about 5 km fills, worked out on a grid ten times coarser.
    lon = W + (np.arange(cols) + 0.5) * DX
    lat = (N - (np.arange(rows) + 0.5) * DY)[:, None]
    coarse = ndimage.zoom((~water).astype(np.uint8), 0.1, order=0).astype(bool)
    sheltered = np.kron(enclosed_by(coarse, 3) & ~coarse, np.ones((10, 10), dtype=bool))
    sheltered = np.pad(sheltered, ((0, max(rows - sheltered.shape[0], 0)), (0, max(cols - sheltered.shape[1], 0))))[:rows, :cols]
    outer = ((lon[None, :] < -124.55) | ((lat < 47.95) & (lon[None, :] < -123.8))) & ~sheltered
    far = water & (((steps * CELL_KM > 8) & (lon[None, :] < -124.4)) | ((steps * CELL_KM > 1.5) & outer))
    coasts = [("off the Central Coast", lat >= 50.9), ("off Vancouver Island", (lat >= 48.4) & (lat < 50.9)),
              ("off the Washington coast", (lat < 48.4) & (lat >= 46.25)), ("off Oregon", lat < 46.25)]
    for k, (_, where) in enumerate(coasts):
        labels[far & where] = len(groups) + 1 + k

    # 5. The skirt over the shore, grown only after the water is all taken.
    domain = water | ndimage.binary_dilation(water, structure=disc(SKIRT))
    grow(domain)

    # 6. Polygons, smoothed together.
    pieces = collections.defaultdict(list)
    for geom, v in shapes(labels, mask=(labels > 0) & domain, transform=T, connectivity=8):
        pieces[int(v)].append(shape(geom))
    order = sorted(pieces)
    regions = dict(zip(order, shapely.coverage_simplify(np.array([unary_union(pieces[v]) for v in order]), 0.0007)))

    # Repeated names, told apart as a card would say them.
    marks = gazetteer_places(a.gnis, a.cgn)
    land_tree = shapely.STRtree(land_shapes)

    def island_km2(lon, lat):
        """The area of the land an island's point is on, its pieces in the sources joined."""
        here = shapely.Point(lon, lat)
        near = land_tree.query(here.buffer(0.003))
        if not len(near):
            return 0.0
        pieces = unary_union([land_shapes[i] for i in near])
        part = min(getattr(pieces, "geoms", [pieces]), key=lambda g: g.distance(here))
        # Only land the point is on, within about 100 m: a rock with no land of its own (Orchard
        # Rocks) mustn't take the size of the shore beside it.
        if part.distance(here) > 0.001:
            return 0.0
        return part.area * 111.32 ** 2 * math.cos(math.radians(lat))
    shared = collections.Counter(groups[v - 1]["name"] for v in order if v <= len(groups))
    area = dict(zip(*np.unique(labels, return_counts=True)))
    objs = ndimage.find_objects(labels)

    def qualified(v):
        g = groups[v - 1]
        at = g["points"][0]
        hand = next((e["as"] for e in ov["qualify"] if e["name"] == g["name"] and km(at, e["near"]) < 5), None)
        if hand:
            return hand
        # The island it is beside, if a sizeable one: the largest of at least 1 km² within 2 km.
        islands = [(island_km2(m[1], m[2]), m[0]) for m in marks if m[3] == "island" and km(at, (m[1], m[2])) <= 2]
        islands = [i for i in islands if i[0] >= 1]
        if islands:
            return f"{g['name']} ({max(islands)[1]})"
        sl = tuple(slice(max(s.start - 2, 0), s.stop + 2) for s in objs[v - 1])
        sub = labels[sl]
        ring = ndimage.binary_dilation(sub == v, structure=np.ones((3, 3))) & (sub != v)
        nb = collections.Counter(sub[ring].tolist())
        bigger = [(n, u) for u, n in nb.items() if 0 < u <= len(groups) and area.get(u, 0) > area[v]]
        if bigger:
            water_name = groups[max(bigger)[1] - 1]["name"]
            if not any(w in water_name.lower() for w in ("creek", "river", "slough")):
                return f"{g['name']} ({water_name})"
        # Else a town within 5 km, else the nearest island.
        towns = [m for m in marks if m[3] == "town" and km(at, (m[1], m[2])) <= 5]
        pool = towns or [m for m in marks if m[3] == "island"]
        return f"{g['name']} ({min(pool, key=lambda m: km(at, (m[1], m[2])))[0]})"

    with open(a.out + ".new", "w") as out:
        for v in order:
            if v <= len(groups):
                g = groups[v - 1]
                name = qualified(v) if shared[g["name"]] > 1 else g["name"]
                props = {"name": name, "base": g["name"]}
            else:
                props = {"name": coasts[v - len(groups) - 1][0], "base": coasts[v - len(groups) - 1][0]}
            # A hue to draw it in, spread so that neighbours, numbered near each other, differ.
            props["hue"] = v * 137 % 360
            out.write(json.dumps({"type": "Feature", "properties": props, "geometry": mapping(regions[v])}) + "\n")
    os.replace(a.out + ".new", a.out)

    split = [groups[v - 1]["name"] for v in order if v <= len(groups)
             and sum(1 for p in getattr(regions[v], "geoms", [regions[v]]) if p.area * 111 * 111 * math.cos(math.radians(48)) >= 0.5) > 1]
    json.dump({"no_region": sorted([groups[i]["name"], *map(lambda x: round(x, 4), groups[i]["points"][0])] for i in shapeless),
               "in_pieces": sorted(split)}, open(a.report, "w"), indent=1, ensure_ascii=False)
    print(f"{len(order)} regions; {len(shapeless)} names with no region; {len(split)} regions in more than one piece")


if __name__ == "__main__":
    main()
