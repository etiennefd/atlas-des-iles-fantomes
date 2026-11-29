#!/usr/bin/env python3
"""
Trace an island's outline from the historical chart that defines it.

The shape of a phantom island is a content decision: it is one cartographer's
claim, not a fact, so the chart is recorded alongside the geometry. Where no
specific depiction exists, leave the island as a blob — a place nobody agreed
on the shape of should look vague.

Everything is derived by georeferencing the chart, not by guessing. Portolans
carry real coastlines as well as invented islands, so a handful of identifiable
landmarks fit a similarity transform (scale + rotation + offset) from pixels to
lon/lat. That single transform then gives the island's position, its size, and
the chart's own rotation at once — an island placed by the same yardstick its
cartographer used.

    python3 scripts/trace_outline.py antillia --chart pizzigano \
        --image ~/scratch/charts/pizzigano.jpg \
        --mode red --bbox 1050,1450,1400,1950

Landmarks live in scripts/charts/<chart>.json. The chart rasters themselves are
deliberately NOT committed: they are megabytes of tracing input, and the
provenance URL is enough to reproduce the work.

Writes src/data/outlines/{id}.geojson; build_geojson.py prefers it over a blob,
so tracing one island is a complete unit of work.
"""
import argparse, json, math, os

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import (binary_closing, binary_dilation, binary_erosion, binary_fill_holes,
                           binary_propagation, find_objects, gaussian_filter,
                           label as ndlabel, uniform_filter)
from skimage.measure import approximate_polygon, find_contours, label, regionprops
from skimage.morphology import binary_closing as binary_closing_sk
from skimage.morphology import binary_opening, disk, square

Image.MAX_IMAGE_PIXELS = None
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
OUTDIR = os.path.join(ROOT, "src", "data", "outlines")
CHARTS = os.path.join(HERE, "charts")


# --- georeference ---------------------------------------------------------
def component_rings(mask, tolerance):
    """One outer ring per connected piece of the mask, biggest first.

    A chart that draws an island usually draws its satellites too, in the same
    wash — Vinckeboons gives California a scatter of them down the Santa
    Barbara Channel and in the Gulf. Taking only the largest contour throws
    them away, and a phantom archipelago is more interesting than a phantom
    blob. (Frisland already comes in 23 parts, from the plate path.)
    """
    lab = label(mask)
    out = []
    for r in sorted(regionprops(lab), key=lambda q: -q.area):
        piece = binary_fill_holes(lab == r.label)
        cs = find_contours(piece.astype(float), 0.5)
        if not cs:
            continue
        ring = approximate_polygon(max(cs, key=len), tolerance)
        if len(ring) > 3 and (ring[0] == ring[-1]).all():
            ring = ring[:-1]
        if len(ring) >= 4:
            out.append(ring)
    return out


def fit_transform(landmarks, lat0):
    """Least-squares similarity from chart pixels to a local lon*cos(lat0)/lat
    plane. Image y grows downward and latitude grows upward, so y is flipped
    first — a similarity cannot express a reflection, and without the flip the
    fit absorbs it as a ~100 degree rotation and everything is nonsense."""
    K = math.cos(math.radians(lat0))
    A, b = [], []
    for m in landmarks:
        x, y = m["x"], -m["y"]
        A += [[x, -y, 1, 0], [y, x, 0, 1]]
        b += [m["lon"] * K, m["lat"]]
    p = np.linalg.lstsq(np.array(A, float), np.array(b, float), rcond=None)[0]
    return p, K


def to_lonlat(p, K, x, y):
    a, bb, tx, ty = p
    y = -y
    return ((a * x - bb * y + tx) / K, bb * x + a * y + ty)


def residuals(p, K, landmarks):
    out = []
    for m in landmarks:
        lon, lat = to_lonlat(p, K, m["x"], m["y"])
        out.append((m["name"], math.hypot((lon - m["lon"]) * 111 * K,
                                          (lat - m["lat"]) * 111)))
    return out


# --- the island ------------------------------------------------------------
def island_mask(img, mode, thr, bbox, close, se="disk", open_r=0,
                upsample=1, smooth=0.0, bright=False, blank=None, despeckle=0,
                seed=None, satellites=None, window=41, relief=None, seal=None, grow=0,
                islets=None, islet_thr=110, dots=None, strip=0, channel=None, cut=None,
                join=0):
    """Isolate the island. On these charts land is a flat colour wash that
    nothing else nearby shares. Settlement cartouches are written *on* the
    island, so holes are filled: they are labels, not lakes."""
    if blank:
        # A neatline running close to the coast is a hole-closing bridge
        # waiting to happen: close the two together and the fill floods the
        # water between them. Paint the rule out first, in source pixels.
        # Lettering that crosses the coast walls part of the island off from
        # an ink flood: "Punta dos ladronas" on Corea's tail breaks it into
        # dozens of pockets between the strokes. A box does the same job there.
        img = img.convert("RGB")
        for bx0, by0, bx1, by1 in blank:
            img.paste((255, 255, 255), (bx0, by0, bx1 or img.width, by1))
    x0, y0 = (bbox[0], bbox[1]) if bbox else (0, 0)
    if bbox:
        img = img.crop(tuple(bbox))
    if upsample > 1:
        img = img.resize((img.width * upsample, img.height * upsample), Image.LANCZOS)
    a = np.asarray(img.convert("RGB")).astype(int)
    if mode == "ink":
        m = ink_mask(a, thr, close, seed, (x0, y0))
        if islets:
            m |= ring_cores(a, islets, (x0, y0), upsample, "--islet", islet_thr)
        return m, (x0, y0)
    if mode == "density":
        return density_mask(a, thr, open_r, close, window, relief, (x0, y0),
                            satellites), (x0, y0)
    if mode == "band":
        m = band_mask(a, thr, window, close, seed, seal, grow, (x0, y0))
        if islets:
            m |= ring_cores(a, islets, (x0, y0), upsample, "--islet", islet_thr)
        return m, (x0, y0)
    if mode == "ring":
        if not seed:
            raise SystemExit("--mode ring needs --seed: a point on each islet's pale core")
        return ring_cores(a, seed, (x0, y0), upsample), (x0, y0)
    R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    score = {"red":   R - (G + B) / 2,
             "blue":  B - (R + G) / 2,
             "green": G - (R + B) / 2,
             # A violet wash on parchment is neither dark enough nor red enough
             # to threshold: the Catalan Atlas draws its sea in blue hatching,
             # which is exactly as dark as the wash, and its rhumb lines in red
             # ink, which scores higher on "red" than the island does. Violet
             # is the one hue that pushes R and B up while pulling G down, so
             # it separates from both at once. (Brasil: 7 sigma, against 1 for
             # "dark".)
             "magenta": (R + B) / 2 - G,
             "dark":  255 - (R + G + B) / 3}[mode]
    if smooth:
        score = gaussian_filter(score.astype(float), smooth)
    m = (score < thr) if bright else (score > thr)
    if strip:
        # An island drawn as an engraved outline with no wash, crossed by
        # rhumb lines as thin as its own coast (Seale's Donna Maria Lazara,
        # Anson 1748). Opening first would erase the coast along with the
        # lines, and an ink flood from inside loses every part of the
        # interior the engraver hatched. So fill first — the island becomes
        # solid, the lines stay lines — and only then open them away.
        m = binary_opening(binary_fill_holes(m), disk(strip))
    if open_r:
        # Squared bays need a square element: a disk cannot hold a right angle,
        # and rounds every notch into a wave. (Canepa's north-west bay.)
        el = square(open_r) if se == "square" else disk(open_r)
        m = binary_opening(m, el)
    if join:
        # A hand sketch is not one line: Norris draws Thompson's Island in
        # four separate strokes with gaps of up to 25 px between them, so the
        # largest piece below is a quarter of the coast. Close the strokes
        # into one ring before choosing.
        m = binary_closing_sk(m, disk(join))
    if not m.any():
        raise SystemExit("nothing selected — adjust --threshold/--mode/--bbox")
    lab = label(m)
    keep = None
    if satellites:
        lo, hi = satellites
        keep = np.zeros_like(m)
        H, W = m.shape
        for r in regionprops(lab):
            if not (lo <= r.area <= hi):
                continue
            ry0, rx0, ry1, rx1 = r.bbox
            # a piece touching the crop edge is a clipped mainland fragment,
            # not an island the chart drew. (Named ry0/rx0, not y0/x0 — those
            # are the crop origin the seed lookup needs.)
            if ry0 == 0 or rx0 == 0 or ry1 >= H or rx1 >= W:
                continue
            keep |= lab == r.label
    if seed is None:
        m = lab == max(regionprops(lab), key=lambda q: q.area).label
    else:
        # Two landmasses can share one wash. Vinckeboons paints the phantom
        # island and the American mainland the same green, and the mainland is
        # the bigger of the two, so "largest component" quietly traces the
        # wrong continent. --seed names a pixel inside the one you want.
        sx, sy = seed[0]
        k = lab[sy - y0, sx - x0]
        if not k:
            raise SystemExit(f"--seed {sx},{sy} is not on the mask — "
                             "check it lies inside the island, in source pixels")
        m = lab == k
    if keep is not None:
        m = m | keep
    # disk(close), not a close x close box: the box is far weaker, and a gap
    # left in the coast band means fill_holes cannot close the interior at all
    # — the island comes out as a ring rather than a shape.
    m = binary_fill_holes(binary_closing_sk(m, disk(close)))
    m = binary_fill_holes(m)
    if despeckle:
        # Survey stations drawn *on* the coastline — a circle, a triangle —
        # get absorbed by the fill and come out as warts. They are symbols,
        # not headlands. Take only the residue an opening strips, and only the
        # small pieces of it, so the rest of the coast is left untouched.
        res = m & ~binary_opening(m, disk(6))
        lab2 = label(res)
        for q in regionprops(lab2):
            if q.area < despeckle:
                m[lab2 == q.label] = False
    if dots:
        m |= portolan_dots(a, m, dots)
    if islets:
        # An islet the wash never reached: Ortelius leaves the speck off
        # S. Matheo's north end uncoloured, a pale core inside an ink ring
        # that is open at the top. The plate path's sealing does it — close
        # the ring until it encloses something, take the core — on the
        # crop's ink, around each seed. The part is then a satellite like any
        # other, written into the same MultiPolygon. Radii 4-6 only: seal_core
        # keeps the LARGEST core it finds, and at 8-10 the closing fuses the
        # sea hatching above S. Matheo's islet into a ring of its own, so the
        # "core" became 1272 px of paper between strokes. 4-6 is a plateau,
        # 212-222 px, which is the islet.
        m |= ring_cores(a, islets, (x0, y0), upsample, "--islet", islet_thr)
    if channel or cut:
        m = cut_channel(m, a, channel, cut, (x0, y0), upsample)
    return m, (x0, y0)


def cut_channel(m, a, seeds, cut, origin, upsample=1):
    """Water the colourist washed over, taken back out of the island.

    Moll's inset of Pepys Island (1711) draws two islands with a channel
    between them, and the hand colouring runs the coastal yellow straight
    across it, so the wash mode fills the channel as land. What is still
    there is the engraving: the channel is bare of the hachures that cover
    both islands. From each `seeds` point it floods through unhatched pixels
    (ink, grey < 125, covering at most 10% of a 7 px window) inside the
    island, and cuts that out. Paint out lettering written across the
    channel first, or it bridges the two shores.

    `cut` is a polyline of water drawn by hand, 7 px wide, for where the
    engraving crowds the channel shut: the end of a coast line and a tree
    symbol close Pepys' north-east outlet to 25 px. It is a liberty, like
    `--seal`: record it."""
    x0, y0 = origin
    if seeds:
        wall = uniform_filter((a.mean(axis=2) < 125).astype(np.float32), 7) > 0.10
        start = np.zeros_like(m)
        for sx, sy in seeds:
            ly, lx = (sy - y0) * upsample, (sx - x0) * upsample
            if wall[ly, lx] or not m[ly, lx]:
                raise SystemExit(f"--channel {sx},{sy} is on hachures or off the island")
            start[ly, lx] = True
        m = m & ~binary_propagation(start, mask=~wall & m)
    if cut:
        line = Image.new("1", (m.shape[1], m.shape[0]), 0)
        ImageDraw.Draw(line).line([((x - x0) * upsample, (y - y0) * upsample) for x, y in cut],
                                  fill=1, width=7 * upsample)
        m = m & ~np.asarray(line, bool)
    # what lettering leaves in the channel after the cut — a serif, the tail
    # of a "y" — would otherwise be written as islets of its own
    lab = label(m)
    for r in regionprops(lab):
        if r.area < 200 * upsample ** 2:
            m[lab == r.label] = False
    return m


def portolan_dots(a, island, reach):
    """The ring of dots a portolan draws round an island, for rocks and shoals,
    kept as satellites. Piri Reis rings the Isle of Cows with about a dozen,
    some darker than the wash, so the island's own red threshold either loses
    them or, set lower, fuses them onto the coast and lifts rhumb lines as
    islets. Here a dot is found on its own terms: dark (grey < 155), compact
    (solidity >= 0.8), red (R-(G+B)/2 > 45 on average), 12-150 px, and
    within `reach` px of the coast — farther out it is a ship or a boat.
    Dots touching each other are split at their distance-transform peaks, and
    each is shrunk 1 px so neighbours stay separate parts. Lettering near the
    coast can pass every test; paint it out with --blank-box."""
    from scipy.ndimage import distance_transform_edt
    from skimage.feature import peak_local_max
    from skimage.segmentation import watershed
    R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    red = R - (G + B) / 2
    dark = 255 - (R + G + B) / 3
    m = (gaussian_filter(dark.astype(float), 1.0) > 100) & ~binary_dilation(island, disk(3))
    m = binary_opening(m, disk(2))
    dist = distance_transform_edt(m)
    markers = np.zeros(m.shape, int)
    for i, (y, x) in enumerate(peak_local_max(dist, min_distance=5, threshold_abs=2.5,
                                              labels=label(m)), 1):
        markers[y, x] = i
    ws = watershed(-dist, markers, mask=m)
    to_coast = distance_transform_edt(~island)
    out = np.zeros(m.shape, bool)
    for r in regionprops(ws):
        piece = ws == r.label
        if (12 <= r.area <= 150 and r.solidity >= 0.8 and red[piece].mean() > 45
                and to_coast[piece].min() <= reach):
            out |= binary_erosion(piece)
    return out


def ring_cores(a, seeds, origin, upsample=1, flag="--seed", ink_thr=110):
    """The pale core inside an ink ring, around each seed: the plate path's
    sealing, applied locally. For islets drawn blank inside hatching, where
    the gaps between the strokes run straight out to the open sea, so no
    threshold separates the islet from it (Ortelius' Los Iardinos leak to
    the crop edge at every smoothing). Closing the ink seals those gaps.

    The search window is 80 px; a core over a quarter of it is refused as a
    leak, so a bigger islet (Olaus Magnus' beside Tile, ~58 px) is retried in
    a 160 px window. `ink_thr` is the grey level below which a pixel is ink:
    at 110 a hair of paper between two of Olaus' hatch strokes joins that
    islet, at 130 it does not."""
    x0, y0 = origin
    ink = a.mean(axis=2) < ink_thr
    m = np.zeros(ink.shape, bool)
    for sx, sy in seeds:
        lx, ly = (sx - x0) * upsample, (sy - y0) * upsample
        for R in (40 * upsample, 80 * upsample):
            yl, xl = max(0, ly - R), max(0, lx - R)
            core = seal_core(ink[yl:ly + R, xl:lx + R], seed=(ly - yl, lx - xl),
                             radii=(4, 5, 6), pad=20, min_area=60)
            if core is not None:
                break
        if core is None:
            raise SystemExit(f"{flag} {sx},{sy}: no ring closes round it — "
                             "move the seed onto the pale core")
        m[yl:ly + R, xl:lx + R] |= core
    return m


def ink_mask(a, thr, close, seeds, origin):
    """Flood the island outward from points inside it, stopped by the inked
    coastline.

    For a hand-coloured engraving where colour cannot separate land from sea.
    Hondius washes Corea pale green and then tints every coast's sea band
    blue-green as well, so no hue mode reaches even one sigma. What does
    separate them is that the coast is one continuous engraved line, while
    the island's interior is smooth wash. Rivers, lettering and town symbols
    inside are ink too, but holes are filled afterwards, and a river that
    cuts a peninsula off needs a seed of its own (Corij, on Corea's tail).
    """
    if not seeds:
        raise SystemExit("--mode ink needs --seed: a point inside each piece")
    ox, oy = origin
    gray = a.mean(axis=2)
    ink = binary_closing_sk(gray < thr, disk(2))
    start = np.zeros_like(ink)
    for sx, sy in seeds:
        if ink[sy - oy, sx - ox]:
            raise SystemExit(f"--seed {sx},{sy} is on ink — move it into the wash")
        start[sy - oy, sx - ox] = True
    m = binary_propagation(start, mask=~ink)
    if m.mean() > 0.6:
        raise SystemExit("the flood leaked into the sea — a gap in the coast "
                         "line; raise --threshold")
    return binary_fill_holes(binary_closing_sk(m, disk(close)))


def density_mask(a, thr, open_r, close, window, relief, origin, satellites=None,
                 solidity=0.75):
    """Land is where the engraver cut, for a plate where land and sea are the
    same bare paper.

    Seller's Draught of the Island Buss has no wash, and in the Lucas
    facsimile the paper is as dark as the island's interior (~150 both), so no
    colour mode separates them; an ink flood from inside leaks through the
    broken relief hatching. What separates them is *how much* is inked, used
    twice:

    - a coarse CORE — ink density > 0.12 over ~44 px, opened and closed, then
      eroded `close` px — that sits well inside the coast and blocks leaks;
    - the COAST BAND — ink density > `thr` over `window` px. Seller shades his
      shore as a thick hatched band; a rhumb line is one stroke and never
      reaches that density, so it does not wall anything.

    The sea is flooded in from the crop's top, bottom and right edges (not the
    left: the island runs into the neatline there), walled by band and core,
    and land is what it cannot reach. That keeps every inlet the band draws —
    a density window alone is wider than Rupert's Harbour and fills it.

    Relief drawn right up to a shore has no band, and the flood runs into the
    hills' blank sunlit faces. `relief` = (x0, y0, x1, y1, r) adds, inside that
    box only, the coarse silhouette closed with a disk of radius r. Morphology
    on that scale runs at quarter resolution; at full size it takes minutes.
    """
    ox, oy = origin
    ink = a.mean(axis=2) < 80
    q = 4
    coarse = uniform_filter(ink[::q, ::q].astype(np.float32), 11) > 0.12
    coarse = binary_opening(coarse, disk(max(open_r // q, 1)))
    coarse = binary_fill_holes(binary_closing_sk(coarse, disk(10)))
    lab = label(coarse)
    coarse = lab == max(regionprops(lab), key=lambda r: r.area).label
    up = lambda m: np.repeat(np.repeat(m, q, 0), q, 1)[:ink.shape[0], :ink.shape[1]]
    core = up(binary_erosion(coarse, disk(close // q)))
    band = uniform_filter(ink.astype(np.float32), window) > thr
    free = ~(band | core)
    start = np.zeros_like(free)
    start[0, :], start[-1, :], start[:, -1] = free[0, :], free[-1, :], free[:, -1]
    land = binary_fill_holes(~binary_propagation(start, mask=free))
    land = binary_opening(land, disk(6))
    lab = label(land)
    land = lab == max(regionprops(lab), key=lambda r: r.area).label
    # Islets the chart draws beside the island (Shepherd's and Mundon's, off
    # Buss) come out of the same flood as separate pieces. So does lettering
    # in the sea, which only compactness tells apart — the plate path's rule.
    keep = np.zeros_like(land)
    if satellites:
        lo, hi = satellites
        H, W = land.shape
        for r in regionprops(lab):
            y0, x0, y1, x1 = r.bbox
            if (lo <= r.area <= hi and r.solidity >= solidity
                    and y0 > 0 and x0 > 0 and y1 < H and x1 < W):
                keep |= lab == r.label
    if relief:
        rx0, ry0, rx1, ry1, r = relief
        p = r // q + 4
        sil = binary_fill_holes(binary_closing_sk(np.pad(coarse, p), disk(r // q)))[p:-p, p:-p]
        box = np.zeros_like(land)
        box[max(ry0 - oy, 0):ry1 - oy, max(rx0 - ox, 0):rx1 - ox] = True
        land = binary_fill_holes(land | (up(sil) & box))
    return land | keep


def band_mask(a, thr, window, close, seeds, seal, grow, origin):
    """Flood the island outward from points inside it, stopped by the shaded
    band of sea along its coast.

    For a woodcut where the interior is drawn over as busily as the sea.
    Gastaldi's Isola de Demoni carries a hut, a tree, birds, an archer and
    long ground strokes running coast to coast, so an ink flood from inside
    stops in dozens of pockets; and the open sea is wave lines with paper
    between them, so a flood from outside walks straight through the coast
    wherever its line is broken. What is continuous is the hatching cut hard
    against the shore: ink density > `thr` over `window` px picks out that
    band and almost nothing else, the interior figures being holes that are
    filled afterwards.

    `seal` draws extra band where the woodcutter left no coast at all — the
    demons on Demoni's north shore stand across it. A seal is a liberty: it
    is the outline there, so record it. `grow` moves the edge from where the
    band starts out onto the drawn coastline.
    """
    if not seeds:
        raise SystemExit("--mode band needs --seed: a point inside the island")
    ox, oy = origin
    ink = a.mean(axis=2) < 110
    band = uniform_filter(ink.astype(np.float32), window) > thr
    if close:
        band = binary_closing_sk(band, disk(close))
    if seal:
        sm = Image.new("L", (band.shape[1], band.shape[0]), 0)
        for line in seal:
            ImageDraw.Draw(sm).line([(x - ox, y - oy) for x, y in line], fill=1, width=7)
        band |= np.asarray(sm).astype(bool)
    start = np.zeros_like(band)
    for sx, sy in seeds:
        if band[sy - oy, sx - ox]:
            raise SystemExit(f"--seed {sx},{sy} is on the band — move it inland")
        start[sy - oy, sx - ox] = True
    m = binary_fill_holes(binary_propagation(start, mask=~band))
    ys, xs = np.nonzero(m)
    if xs.min() == 0 or ys.min() == 0 or xs.max() == m.shape[1] - 1 or ys.max() == m.shape[0] - 1:
        raise SystemExit("the flood reached the crop edge — the band has a gap; "
                         "lower --threshold or add a --seal")
    if grow:
        m = binary_fill_holes(binary_dilation(m, disk(grow)))
    return m


def seal_core(local, seed=None, radii=(14, 18, 22, 28, 36, 46, 58, 72), pad=100,
              min_area=350):
    """An island whose outline the engraver left open is still ringed by the
    hatching that stands for water. Close that ring until it encircles the
    island; the pale core inside it is the island."""
    p = np.pad(local, pad)
    best = None
    for r in radii:
        core = binary_fill_holes(binary_fill_holes(binary_closing_sk(p, disk(r))) & ~p)
        core = core[pad:-pad, pad:-pad]
        if seed is not None:
            lab, _ = ndlabel(core)
            k = lab[seed]
            if not k:
                continue
            core = lab == k
            # a leak through the ring swallows the sea; that is not an island
            if core.sum() < min_area or core.sum() > 0.25 * core.size:
                continue
            if best is None or core.sum() > best.sum():
                best = core
        elif core.sum() >= 500:
            best = core
    return best


def plate_mask(img, spec, reach, grow, sigma_main, sigma_islet, minpart, solidity):
    """An engraved plate, where the land is bare parchment and so is the sea.

    Nothing can be thresholded *for*, so the sea is flooded inward from the
    border instead: its hatch strokes are short and disconnected, the coastline
    is continuous, and everything the flood cannot reach is land.

    That flood stops at the OUTER edge of the hatching, which is water, not
    coast — so the hatching is then stripped back inward from the sea, through
    itself, and no further than `reach`. The same convention draws hills
    inland, so an unbounded strip eats the interior and a plain erosion eats a
    small island whole."""
    W, H = img.width, img.height
    a = np.asarray(img.convert("L")).astype(int).copy()
    for x0, y0, x1, y1 in spec.get("blank", []):
        a[y0:y1, x0:x1] = 255

    ink = binary_closing_sk(a < 150, disk(2))
    free = ~ink
    s0 = np.zeros_like(free)
    s0[0, :] = free[0, :]; s0[-1, :] = free[-1, :]
    s0[:, 0] = free[:, 0]; s0[:, -1] = free[:, -1]
    sea = binary_propagation(s0, mask=free)
    flood = binary_fill_holes(~sea)

    band = binary_closing_sk(
        uniform_filter((a < 165).astype(np.float32), 15) > 0.20, disk(3))

    water = binary_dilation(sea, disk(2)) & band & flood
    for _ in range(reach // 2):
        water = binary_dilation(water, disk(2)) & band
    land = binary_fill_holes(flood & ~water)
    land = binary_dilation(land, disk(grow)) & flood

    blab, _ = ndlabel(band)
    for i, sl in enumerate(find_objects(blab), 1):
        if sl is None:
            continue
        sub = (blab[sl] == i)
        hh, ww = sub.shape
        # islet-sized rings only: sealing the main island's coastal mesh costs
        # minutes and buys nothing
        if sub.sum() < 700 or hh > 650 or ww > 650:
            continue
        c = seal_core(sub, radii=(26, 44), pad=70)
        if c is not None:
            land[sl] |= c

    seeds = spec.get("seeds", [])
    field = spec.get("field")
    if seeds:
        edged = band.copy()
        if field:
            fx0, fy0, fx1, fy1 = field
            edged[fy0-10:fy0, :] = True; edged[fy1:fy1+10, :] = True
            edged[:, fx0-10:fx0] = True; edged[:, fx1:fx1+10] = True
        for sx, sy in seeds:
            R = 300
            yl, yh = max(0, sy - R), min(H, sy + R)
            xl, xh = max(0, sx - R), min(W, sx + R)
            c = seal_core(edged[yl:yh, xl:xh], seed=(sy - yl, sx - xl))
            if c is not None:
                land[yl:yh, xl:xh] |= c

    drop = spec.get("drop", [])
    lab, _ = ndlabel(land)
    parts, mirrored = [], 0
    for r in regionprops(lab):
        if r.area < minpart:
            continue
        # lettering in the sea fills exactly like a small island; only
        # compactness tells them apart
        if r.area < 50000 and r.solidity < solidity:
            continue
        cy, cx = r.centroid
        if any(x0 <= cx <= x1 and y0 <= cy <= y1 for x0, y0, x1, y1 in drop):
            continue
        p = binary_fill_holes(lab == r.label)
        p = gaussian_filter(p.astype(np.float32),
                            sigma_main if r.area > 200000 else sigma_islet) > 0.5
        if field:
            y0, x0, y1, x1 = r.bbox
            for axis, lim, near in ((1, field[0], x0 <= field[0] + 4),
                                    (1, field[2], x1 >= field[2] - 4),
                                    (0, field[1], y0 <= field[1] + 4),
                                    (0, field[3], y1 >= field[3] - 4)):
                if not near:
                    continue
                idx = np.nonzero(p)
                on_cut = np.abs(idx[axis] - lim) <= 6
                span = int(on_cut.sum() and (idx[1 - axis][on_cut].max()
                                             - idx[1 - axis][on_cut].min())) or 40
                ref = 2 * lim - idx[axis]
                keep = (np.abs(ref - lim) <= span) & (ref >= 0) & (ref < p.shape[axis])
                mir = np.zeros_like(p)
                if axis == 1:
                    mir[idx[0][keep], ref[keep]] = True
                else:
                    mir[ref[keep], idx[1][keep]] = True
                # A wedge reflected in its own cut comes out an arrowhead, so
                # the completion is rounded — and unioned, never substituted,
                # so what the plate actually drew survives untouched.
                whole = binary_fill_holes(p | mir)
                p = binary_fill_holes(
                    p | (gaussian_filter(whole.astype(np.float32), span * 0.18) > 0.5))
                mirrored += 1
        parts.append(p)
    return parts, mirrored


def plate(a, chart):
    """A plate that carries its own latitude scale: size and latitude come
    from the margins, and only longitude has to be supplied."""
    spec = chart["plate"]
    latspec = spec["latitude"]
    if not a.centre:
        raise SystemExit("pass --centre lon,lat: the plate gives latitude and "
                         "scale, but longitude has to come from elsewhere")
    tlon, tlat = [float(v) for v in a.centre.split(",")]
    img = Image.open(os.path.expanduser(a.image))
    parts, mirrored = plate_mask(img, spec, a.reach, a.grow, a.sigma,
                                 a.sigma_islet, a.minpart, a.solidity)
    if not parts:
        raise SystemExit("no land found")

    pxdeg = latspec["px_per_degree"]
    ref_y, ref_lat = latspec["ref_y"], latspec["ref_lat"]
    lat_of = lambda y: ref_lat + (ref_y - y) / pxdeg
    # only latitude is ticked, so the drawing is read as a plan at equal linear
    # scale both ways. Read instead as square degrees of a graticule the island
    # would be half as wide; there is no graticule drawn, so this is the
    # reading the plate supports.
    kmpx = 111.13 / pxdeg

    allmask = np.zeros((img.height, img.width), bool)
    for p in parts:
        allmask |= p
    ys, xs = np.nonzero(allmask)
    cx = (xs.min() + xs.max()) / 2
    # anchor longitude on the main island, not on the group
    main = max(parts, key=lambda p: p.sum())
    mys, mxs = np.nonzero(main)
    cx = (mxs.min() + mxs.max()) / 2
    clat = (lat_of(mys.min()) + lat_of(mys.max())) / 2

    rings = []
    for p in sorted(parts, key=lambda q: -q.sum()):
        ring = approximate_polygon(
            max(find_contours(p.astype(float), 0.5), key=len), a.tolerance)
        if len(ring) > 3 and (ring[0] == ring[-1]).all():
            ring = ring[:-1]
        if len(ring) < 4:
            continue
        pts = []
        for r, c in ring:
            lat = tlat + (lat_of(r) - clat)
            lon = tlon + (c - cx) * kmpx / (111.32 * math.cos(math.radians(lat)))
            pts.append([round(lon, 4), round(lat, 4)])
        area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] -
                   pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
        if area > 0:
            pts = pts[::-1]
        pts.append(pts[0])
        rings.append([pts])

    lons = [q[0] for ring in rings for q in ring[0]]
    lats = [q[1] for ring in rings for q in ring[0]]
    mlon = [q[0] for q in rings[0][0]]; mlat = [q[1] for q in rings[0][0]]
    km_w = (max(mlon) - min(mlon)) * 111.32 * math.cos(math.radians(tlat))
    km_h = (max(mlat) - min(mlat)) * 111.0
    print(f"{a.island}: {len(rings)} parts, {sum(len(r[0]) - 1 for r in rings)} points")
    print(f"  latitude   from the plate: {min(lats):.2f}..{max(lats):.2f} N"
          f"   ({pxdeg:.0f} px per degree)")
    print(f"  main       {km_w:.0f} x {km_h:.0f} km   centre {tlon}, {tlat}")
    print(f"  longitude  given ({mirrored} cut island(s) completed)")

    feat = {"type": "Feature",
            "properties": {"id": a.island, "traced_from": chart["name"],
                           "source_url": chart.get("source_url", ""),
                           "georeference": {"km_per_px": round(kmpx, 4),
                                            "source": "the plate's own latitude ticks",
                                            "landmark_rms_km": None,
                                            "landmarks": 0},
                           "scale_source": "the plate's latitude ticks, read as a "
                                           "plan at equal linear scale both ways",
                           "parts": len(rings),
                           "centre": [tlon, tlat]},
            "geometry": {"type": "MultiPolygon", "coordinates": rings}}
    if a.dry_run:
        print("\n(dry run — nothing written)"); return
    os.makedirs(OUTDIR, exist_ok=True)
    dest = os.path.join(OUTDIR, f"{a.island}.geojson")
    json.dump(feat, open(dest, "w", encoding="utf-8"), indent=1)
    print(f"  -> {os.path.relpath(dest, ROOT)}")


# --- placing an island somewhere other than where the chart drew it ---------
R_EARTH = 6371.0


def aeqd_fwd(lon0, lat0, lon, lat):
    """Azimuthal equidistant about (lon0, lat0), in km. Distances from the
    centre are true, so rotating and scaling in this plane is a rigid turn and
    a uniform resize *on the ground* rather than in degrees — which at 74 N
    are not the same thing at all."""
    p0, p1 = math.radians(lat0), math.radians(lat)
    dl = math.radians(lon - lon0)
    cosc = math.sin(p0) * math.sin(p1) + math.cos(p0) * math.cos(p1) * math.cos(dl)
    cosc = max(-1.0, min(1.0, cosc))
    c = math.acos(cosc)
    k = 1.0 if abs(c) < 1e-12 else c / math.sin(c)
    x = k * math.cos(p1) * math.sin(dl)
    y = k * (math.cos(p0) * math.sin(p1) - math.sin(p0) * math.cos(p1) * math.cos(dl))
    return x * R_EARTH, y * R_EARTH


def aeqd_inv(lon0, lat0, x, y):
    p0 = math.radians(lat0)
    x, y = x / R_EARTH, y / R_EARTH
    rho = math.hypot(x, y)
    if rho < 1e-12:
        return lon0, lat0
    c = rho
    lat = math.asin(math.cos(c) * math.sin(p0) + y * math.sin(c) * math.cos(p0) / rho)
    lon = math.radians(lon0) + math.atan2(
        x * math.sin(c), rho * math.cos(c) * math.cos(p0) - y * math.sin(c) * math.sin(p0))
    return math.degrees(lon), math.degrees(lat)


def reposition(pts, clon, clat, turn, scale, centre):
    """Turn and/or resize an island about its own centre, then set it down at
    `centre`. Returns (pts, new centre). All three are liberties and the
    caller is expected to record them."""
    tlon, tlat = centre if centre else (clon, clat)
    if turn == 0 and scale == 1.0 and not centre:
        return pts, (clon, clat)
    th = math.radians(turn)
    cs, sn = math.cos(th), math.sin(th)
    out = []
    for lon, lat in pts:
        x, y = aeqd_fwd(clon, clat, lon, lat)
        x, y = (x * cs - y * sn) * scale, (x * sn + y * cs) * scale
        out.append([round(v, 4) for v in aeqd_inv(tlon, tlat, x, y)])
    return out, (tlon, tlat)


def polar(a, chart):
    """A map drawn on a polar azimuthal projection, where the meridians
    converge on a pole that is usually off the sheet.

    A similarity cannot express this. At Groclandt's place on Ortelius 1570 the
    pole lies up and to the right, so geographic north points 55 degrees off
    page-up; placing the island by its centre and an isotropic scale would set
    it down rotated by that much. Every vertex is inverted through the
    projection instead, which carries the rotation and the convergence with it.

    The fitted parameters live in the chart JSON because they describe the
    plate, not the island — the same reason `plate` blocks do."""
    spec = chart["polar"]
    x0, y0 = spec["pole_px"]
    k, lon0 = spec["k"], spec["lon0"]
    stereo = spec.get("law", "stereographic").startswith("stereo")

    def inv(px, py):
        dx, dy = px - x0, py - y0
        r = math.hypot(dx, dy)
        co = 2 * math.degrees(math.atan(r / k)) if stereo else r / k
        return lon0 + math.degrees(math.atan2(dx, dy)), 90.0 - co

    def km_per_px(lat):
        if not stereo:
            return 111.13 / k
        co = 90.0 - lat
        return 111.13 / (k * math.radians(1) / 2 /
                         math.cos(math.radians(co / 2)) ** 2)

    bbox = [int(v) for v in a.bbox.split(",")] if a.bbox else None
    mask, (ox, oy) = island_mask(Image.open(os.path.expanduser(a.image)), a.mode,
                                 a.threshold, bbox, a.closing, a.se, a.open_r,
                                 a.upsample, a.smooth, a.bright, a.blank, a.despeckle,
                                 a.seed, window=a.window, relief=a.relief,
                                 strip=a.strip, channel=a.channel, cut=a.cut, join=a.join)
    ring = approximate_polygon(max(find_contours(mask.astype(float), 0.5), key=len),
                               a.tolerance)
    if len(ring) > 3 and (ring[0] == ring[-1]).all():
        ring = ring[:-1]
    pts = [[round(v, 4) for v in inv(c + ox, r + oy)] for r, c in ring]

    ys, xs = np.nonzero(mask)
    clon, clat = inv((xs.min() + xs.max()) / 2 + ox, (ys.min() + ys.max()) / 2 + oy)
    chart_said = (round(clon, 2), round(clat, 2))
    target = [float(v) for v in a.centre.split(",")] if a.centre else None
    pts, (clon, clat) = reposition(pts, clon, clat, a.turn, a.scale, target)
    moved = chart_said if (target or a.turn or a.scale != 1.0) else None
    # d3-geo reads polygons spherically: wound the wrong way, the island
    # renders as the whole planet except itself.
    area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] -
               pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    if area > 0:
        pts = pts[::-1]
    pts.append(pts[0])

    kmpx = km_per_px(clat)
    w_km = (xs.max() - xs.min() + 1) * kmpx * a.scale
    h_km = (ys.max() - ys.min() + 1) * kmpx * a.scale
    north_off = math.degrees(math.atan2(x0 - ((xs.min() + xs.max()) / 2 + ox),
                                        ((ys.min() + ys.max()) / 2 + oy) - y0))
    print(f"{a.island}: {len(pts)-1} points   ({chart['name']})")
    print(f"  projection {'stereographic' if stereo else 'equidistant'} polar, "
          f"pole at px ({x0:.0f}, {y0:.0f}), RMS {spec.get('landmark_rms_km','?')} km "
          f"on {spec.get('landmarks','?')} landmarks")
    if moved:
        print(f"  centre     {clon:.2f}, {clat:.2f}   (override; chart put it at {moved[0]}, {moved[1]})")
    else:
        print(f"  centre     {clon:.2f}, {clat:.2f}   (from the chart)")
    if a.turn or a.scale != 1.0:
        print(f"  liberties  turned {a.turn:+.0f} deg, scaled x{a.scale:.2f}")
    print(f"  extent     {w_km:.0f} x {h_km:.0f} km   at {kmpx:.4f} km/px")
    print(f"  north lies {north_off:+.1f} deg off page-up here")
    lons = [q[0] for q in pts]; lats = [q[1] for q in pts]
    print(f"  lon {min(lons):.2f}..{max(lons):.2f}   lat {min(lats):.2f}..{max(lats):.2f}")

    feat = {"type": "Feature",
            "properties": {"id": a.island, "traced_from": chart["name"],
                           "source_url": chart.get("source_url", ""),
                           "georeference": {
                               "projection": "stereographic polar" if stereo else "equidistant polar",
                               "pole_px": [x0, y0], "k": k, "lon0": lon0,
                               "km_per_px": round(kmpx, 4),
                               "north_offset_deg": round(north_off, 1),
                               "landmark_rms_km": spec.get("landmark_rms_km"),
                               "landmarks": spec.get("landmarks")},
                           "scale_source": "the chart's own graticule, fitted on coastal landmarks",
                           "centre": [round(clon, 3), round(clat, 3)],
                           "centre_from_chart": moved,
                           "turned_deg": a.turn or None,
                           "scaled_by": a.scale if a.scale != 1.0 else None,
                           # NOT "size_km". That key is a control: build_geojson
                           # rescales the island until its latitude span matches
                           # it. Here the geometry is already true, and the
                           # island is rotated against the graticule, so its
                           # pixel height is not its latitude span — feeding the
                           # measured size back in inflated Groclandt by 35%.
                           "size_km_measured": [round(w_km), round(h_km)]},
            "geometry": {"type": "Polygon", "coordinates": [pts]}}
    if a.dry_run:
        print("\n(dry run — nothing written)"); return
    os.makedirs(OUTDIR, exist_ok=True)
    dest = os.path.join(OUTDIR, f"{a.island}.geojson")
    json.dump(feat, open(dest, "w", encoding="utf-8"), indent=1)
    print(f"  -> {os.path.relpath(dest, ROOT)}")


def _km(v):
    # size_km is a control build_geojson rescales to, so rounding it to whole
    # km shrank Thompson's Island (2.28 km tall) by 12%
    return round(v) if v >= 10 else round(v, 2)


def manual(a, chart):
    """No landmarks on this chart yet, so the chart gives only the silhouette;
    size and position are set explicitly. Georeference it properly and this
    path goes away."""
    if not (a.height_km and a.centre):
        raise SystemExit("this chart has no landmarks yet: pass --height-km and --centre")
    lon, lat = [float(v) for v in a.centre.split(",")]
    bbox = [int(v) for v in a.bbox.split(",")] if a.bbox else None
    mask, _ = island_mask(Image.open(os.path.expanduser(a.image)), a.mode,
                          a.threshold, bbox, a.closing, a.se, a.open_r,
                          a.upsample, a.smooth, a.bright, a.blank, a.despeckle,
                          a.seed, a.satellites, window=a.window, relief=a.relief,
                          seal=a.seal, grow=a.grow if a.mode == "band" else 0,
                          islets=a.islet, islet_thr=a.islet_thr, dots=a.dots,
                          strip=a.strip, channel=a.channel, cut=a.cut, join=a.join)
    if a.satellites or a.islet or a.dots or a.channel or a.cut or a.mode == "ring":
        rings = component_rings(mask, a.tolerance)
    else:
        ring = approximate_polygon(max(find_contours(mask.astype(float), 0.5), key=len),
                                   a.tolerance)
        if len(ring) > 3 and (ring[0] == ring[-1]).all():
            ring = ring[:-1]
        rings = [ring]
    # Size and centre come from the MAIN island: --height-km is its height,
    # and satellites below it must not stretch the scale.
    lab = label(mask)
    main = lab == max(regionprops(lab), key=lambda q: q.area).label
    ys, xs = np.nonzero(main)
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    kmpx = a.height_km / (ys.max() - ys.min())   # already in upsampled px
    # --shear undoes a projection whose parallels are level and whose
    # meridians lean (Delisle's 1703 sheet, 21 degrees at Isla Grande): east
    # is measured from the meridian through the point, not from page-up. The
    # height is untouched, so size_km stays a latitude span; the centre is
    # moved to the middle of the sheared extent.
    sh = a.shear or 0.0
    sx_off = 0.0
    if sh:
        xs_s = (xs - cx) - sh * (ys - cy)
        sx_off = (xs_s.min() + xs_s.max()) / 2
    # --turn here is usually not a liberty but a reading: Fletcher draws
    # Elizabeth Island south-up, so it is turned 180 to stand north-up. It
    # rotates the drawing clockwise about its own centre, before placing.
    t = math.radians(a.turn or 0.0)
    ct, st = math.cos(t), math.sin(t)
    polys = []
    for ring in rings:
        pts = []
        for r, c in ring:
            x, y = c - cx - sh * (r - cy) - sx_off, -(r - cy)
            x, y = x * ct + y * st, -x * st + y * ct
            dlat = y * kmpx / 111.0
            dlon = x * kmpx / (111.32 * math.cos(math.radians(lat)))
            pts.append([round(lon + dlon, 4), round(lat + dlat, 4)])
        area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] -
                   pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
        if area > 0:
            pts = pts[::-1]
        pts.append(pts[0])
        polys.append(pts)
    pts = polys[0]
    lons = [q[0] for q in pts]; lats = [q[1] for q in pts]
    km_w = (max(lons) - min(lons)) * 111.32 * math.cos(math.radians(lat))
    print(f"{a.island}: {len(pts)-1} points   (silhouette only — {chart['name']} "
          f"has no landmarks yet)")
    print(f"  centre     {lon}, {lat}   (given)")
    print(f"  extent     {km_w:.0f} x {a.height_km:.0f} km   (height given)")
    if len(polys) > 1:
        print(f"  parts      {len(polys)} (main island plus {len(polys)-1} satellites)")
        for q in polys[1:]:
            print(f"     satellite at {sum(v[0] for v in q[:-1])/(len(q)-1):.2f}, "
                  f"{sum(v[1] for v in q[:-1])/(len(q)-1):.2f}, {len(q)-1} points")
    feat = {"type": "Feature",
            "properties": {"id": a.island, "traced_from": chart["name"],
                           "source_url": chart.get("source_url", ""),
                           "georeference": None,
                           "scale_source": "height set by hand; chart not yet georeferenced",
                           "centre": [lon, lat],
                           "turned_deg": a.turn or None,
                           "sheared_by": sh or None,
                           # size_km is a control that build_geojson rescales to by
                           # latitude span; after any turn but a half turn the drawn
                           # height is not that span (the Groclant trap), so it is
                           # written as a readout instead
                           ("size_km" if (a.turn or 0) % 180 == 0 else "size_km_measured"):
                               [_km(km_w), _km(a.height_km)]},
            "geometry": ({"type": "Polygon", "coordinates": [pts]} if len(polys) == 1
                         else {"type": "MultiPolygon",
                               "coordinates": [[q] for q in polys]})}
    if len(polys) > 1:
        feat["properties"]["parts"] = len(polys)
    if a.dry_run:
        print("\n(dry run — nothing written)"); return
    os.makedirs(OUTDIR, exist_ok=True)
    dest = os.path.join(OUTDIR, f"{a.island}.geojson")
    json.dump(feat, open(dest, "w", encoding="utf-8"), indent=1)
    print(f"  -> {os.path.relpath(dest, ROOT)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("island")
    ap.add_argument("--chart", required=True, help="scripts/charts/<name>.json")
    ap.add_argument("--image", required=True, help="local copy of the chart raster")
    ap.add_argument("--mode", default="red", choices=("red", "blue", "green", "magenta", "dark", "ink", "density", "band", "ring"),
                    help="ink: flood from --seed, stopped by the engraved coast; "
                         "--threshold is then the grey level below which a pixel is ink. "
                         "density: the fraction of inked pixels in --window, for a "
                         "plate where land and sea are the same bare paper. "
                         "band: flood from --seed, stopped by the shaded sea band "
                         "along the coast (density > --threshold over --window). "
                         "ring: islets left blank inside hatching — the ink ring round "
                         "each --seed is sealed and its pale core kept; the first seed "
                         "is the main island")
    ap.add_argument("--window", type=int, default=41,
                    help="density mode: window side in px")
    ap.add_argument("--seal", help="band mode: polylines of extra band where the chart "
                    "draws no coast, as 'x,y x,y ...' in source px, several separated "
                    "by ';'. A liberty — it IS the outline there; record it.")
    ap.add_argument("--join", type=int, default=0,
                    help="colour modes: close the mask with disk(R) BEFORE the largest "
                         "piece is chosen, for an outline sketched in separate strokes "
                         "(Norris' Thompson's Island, 1825)")
    ap.add_argument("--channel", help="colour modes: points in a channel the colourist "
                    "washed over as land, as 'x,y;x,y' in source px. Flooded through "
                    "unhatched pixels and cut out (Moll's Pepys Island, 1711)")
    ap.add_argument("--cut", help="a polyline of water drawn by hand, 7 px wide, as "
                    "'x,y x,y ...' in source px, where the engraving crowds a channel "
                    "shut. A liberty — record it.")
    ap.add_argument("--relief-box", dest="relief",
                    help="x0,y0,x1,y1,r — density mode: close the notches that relief "
                         "drawn up to the shore leaves, inside this box only")
    ap.add_argument("--threshold", type=float, default=45.0)
    ap.add_argument("--closing", type=int, default=21)
    ap.add_argument("--open", type=int, default=0, dest="open_r",
                    help="opening radius, applied before anything else")
    ap.add_argument("--strip", type=int, default=0,
                    help="colour modes: fill holes, THEN open with this radius — "
                         "for an engraved outline crossed by rhumb lines as thin "
                         "as its coast, which --open would erase too")
    ap.add_argument("--upsample", type=int, default=1,
                    help="resample the crop before thresholding. A mark only "
                         "20 px across quantises into axis-aligned steps; "
                         "resampling lets the boundary follow the underlying "
                         "grey values instead of pixel corners.")
    ap.add_argument("--smooth", type=float, default=0.0,
                    help="gaussian blur before thresholding, in upsampled px")
    ap.add_argument("--bright", action="store_true",
                    help="the island is the *pale* shape — engravers often "
                         "leave a small island blank and hachure the shoal "
                         "around it")
    ap.add_argument("--se", default="disk", choices=("disk", "square"),
                    help="structuring element; square preserves right angles")
    ap.add_argument("--height-km", type=float,
                    help="north-south extent in km. Use when the chart has no "
                         "landmarks yet, so scale is set by hand rather than "
                         "georeferenced.")
    ap.add_argument("--blank-rows", dest="blank",
                    help="y0,y1 band of the source to paint out before "
                         "thresholding — use for a neatline the coast runs "
                         "close enough to that closing would bridge them")
    ap.add_argument("--blank-box", dest="blank_box",
                    help="x0,y0,x1,y1 box(es) of the source to paint out, "
                         "separated by ';' — for lettering written across a "
                         "coast. Keep the box off the coastline itself.")
    ap.add_argument("--despeckle", type=int, default=0,
                    help="drop opening-residue blobs under N px: survey "
                         "stations drawn on the coast, not headlands")
    ap.add_argument("--tolerance", type=float, default=2.0, help="simplify, px")
    ap.add_argument("--bbox", help="x0,y0,x1,y1 to restrict the search")
    ap.add_argument("--centre", help="lon,lat override. The chart still gives "
                    "shape, size and orientation; use this where its own "
                    "georeference is not trustworthy — typically the imagined "
                    "ocean west of everything it actually surveyed.")
    ap.add_argument("--reach", type=int, default=46,
                    help="plate mode: how far the water hatching is stripped "
                         "inward from the sea, in px")
    ap.add_argument("--grow", type=int, default=4,
                    help="plate and band modes: px back out, to land on the drawn shore")
    ap.add_argument("--sigma", type=float, default=8.0,
                    help="plate mode: smoothing for the main island. The hatch "
                         "strokes leave the raw edge furry")
    ap.add_argument("--sigma-islet", type=float, default=3.0, dest="sigma_islet",
                    help="plate mode: smoothing for small parts, which sigma "
                         "for the main island would eat")
    ap.add_argument("--minpart", type=int, default=900)
    ap.add_argument("--solidity", type=float, default=0.75,
                    help="plate mode: small parts below this are lettering")
    ap.add_argument("--drop-parts", dest="drop_parts",
                    help="indices of satellites to discard, as printed by a previous "
                         "run — for pieces the georeference lands on real ground")
    ap.add_argument("--satellites", help="MIN,MAX component area in px — also keep "
                    "the chart's smaller islands, as extra parts of the same feature")
    ap.add_argument("--islet", help="x,y in source px on the pale core of an "
                    "uncoloured islet beside the island — its ink ring is sealed and "
                    "the core kept as a satellite. Several separated by ';'")
    ap.add_argument("--dots", type=int, dest="dots",
                    help="colour modes: keep the portolan ring of rock dots within N px "
                         "of the coast as satellites (Piri Reis' Isle of Cows: 30)")
    ap.add_argument("--islet-threshold", type=float, default=110, dest="islet_thr",
                    help="grey level below which a pixel is ink, for --islet's ring")
    ap.add_argument("--seed", help="x,y in source pixels inside the landmass you "
                    "want, when it is not the largest one sharing the wash. "
                    "--mode ink takes several, separated by ';'")
    ap.add_argument("--turn", type=float, default=0.0,
                    help="degrees to rotate the island about its own centre, "
                         "clockwise. A liberty — record why in coords_note.")
    ap.add_argument("--scale", type=float, default=1.0,
                    help="resize the island about its own centre. Also a liberty.")
    ap.add_argument("--shear", type=float, default=0.0,
                    help="the sheet's meridian slope at the island, dx/dy in "
                         "source px (x right, y down), where its parallels are "
                         "level and its meridians lean: undone before placing, "
                         "so the drawing's north is the meridian's. A reading of "
                         "the projection, not a liberty. Hand-scaled path only.")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.blank:
        by0, by1 = (int(v) for v in a.blank.split(","))
        a.blank = [(0, by0, None, by1)]          # whole rows
    else:
        a.blank = []
    if a.blank_box:
        a.blank += [tuple(int(v) for v in b.split(",")) for b in a.blank_box.split(";")]
    a.seed = ([tuple(int(v) for v in s.split(",")) for s in a.seed.split(";")]
              if a.seed else None)
    a.satellites = tuple(int(v) for v in a.satellites.split(",")) if a.satellites else None
    a.islet = ([tuple(int(v) for v in s.split(",")) for s in a.islet.split(";")]
               if a.islet else None)
    a.relief = tuple(int(v) for v in a.relief.split(",")) if a.relief else None
    a.channel = ([tuple(int(v) for v in q.split(",")) for q in a.channel.split(";")]
                 if a.channel else None)
    a.cut = [tuple(int(v) for v in q.split(",")) for q in a.cut.split()] if a.cut else None
    a.seal = ([[tuple(int(v) for v in p.split(",")) for p in line.split()]
               for line in a.seal.split(";")] if a.seal else None)
    a.drop_parts = tuple(int(v) for v in a.drop_parts.split(",")) if a.drop_parts else None

    chart = json.load(open(os.path.join(CHARTS, a.chart + ".json"), encoding="utf-8"))
    if "plate" in chart:
        return plate(a, chart)
    if "polar" in chart:
        return polar(a, chart)
    lms = chart["landmarks"]
    if not lms:
        return manual(a, chart)
    lat0 = sum(m["lat"] for m in lms) / len(lms)
    p, K = fit_transform(lms, lat0)
    kmpx = math.hypot(p[0], p[1]) * 111.0
    rot = math.degrees(math.atan2(p[1], p[0]))

    res = residuals(p, K, lms)
    rms = math.sqrt(sum(e * e for _, e in res) / len(res))
    print(f"{chart['name']}")
    print(f"  {kmpx:.3f} km/px   chart rotation {rot:+.1f}°   RMS {rms:.0f} km")
    for name, e in res:
        print(f"     {name:14} {e:5.0f} km")

    bbox = [int(v) for v in a.bbox.split(",")] if a.bbox else None
    mask, (ox, oy) = island_mask(Image.open(os.path.expanduser(a.image)), a.mode,
                                 a.threshold, bbox, a.closing, a.se, a.open_r,
                          a.upsample, a.smooth, a.bright, a.blank, a.despeckle,
                          a.seed, a.satellites, window=a.window, relief=a.relief,
                          seal=a.seal, grow=a.grow if a.mode == "band" else 0,
                          islets=a.islet, islet_thr=a.islet_thr, dots=a.dots,
                          strip=a.strip, channel=a.channel, cut=a.cut, join=a.join)
    rings = []
    for ring in component_rings(mask, a.tolerance):
        pass
    kept = []
    for idx, ring in enumerate(component_rings(mask, a.tolerance)):
        q = [[round(v, 4) for v in to_lonlat(p, K, c + ox, r + oy)] for r, c in ring]
        # d3-geo reads polygons spherically: wound the wrong way, the island
        # renders as the whole planet except itself.
        area = sum(q[i][0] * q[(i + 1) % len(q)][1] -
                   q[(i + 1) % len(q)][0] * q[i][1] for i in range(len(q)))
        if area > 0:
            q = q[::-1]
        q.append(q[0])
        clon = sum(v[0] for v in q[:-1]) / (len(q) - 1)
        clat = sum(v[1] for v in q[:-1]) / (len(q) - 1)
        kept.append((idx, q, clon, clat))
    dropped = set(a.drop_parts or ())
    if a.satellites or a.islet or a.dots:
        print("  satellites:")
        for idx, q, clon, clat in kept[1:]:
            mark = "  DROPPED" if idx in dropped else ""
            print(f"     [{idx:2}] {clon:8.2f}, {clat:6.2f}{mark}")
    rings = [q for idx, q, _, _ in kept if idx not in dropped]
    pts = rings[0]

    # the centre is the MAIN island's, as on the hand-scaled path: satellites
    # must not move it, or adding an islet shifts the island under a fixed
    # --centre (S. Matheo's islet would have moved it ~20 km south)
    lab = label(mask)
    ys, xs = np.nonzero(lab == max(regionprops(lab), key=lambda q: q.area).label)
    clon, clat = to_lonlat(p, K, (xs.min() + xs.max()) / 2 + ox,
                           (ys.min() + ys.max()) / 2 + oy)
    moved = None
    if a.centre:
        tlon, tlat = [float(v) for v in a.centre.split(",")]
        dlon, dlat = tlon - clon, tlat - clat
        # every part moves, not just the main ring: shifting only `pts` wrote
        # a MultiPolygon from the unshifted rings, so an override was silently
        # ignored on any island with satellites
        rings = [[[round(q[0] + dlon, 4), round(q[1] + dlat, 4)] for q in r] for r in rings]
        pts = rings[0]
        moved = (round(clon, 2), round(clat, 2))
        clon, clat = tlon, tlat
    lons = [q[0] for q in pts]; lats = [q[1] for q in pts]
    km_w = (max(lons) - min(lons)) * 111.32 * math.cos(math.radians(clat))
    km_h = (max(lats) - min(lats)) * 111.0

    print(f"\n{a.island}: {len(pts)-1} points")
    if moved:
        print(f"  centre     {clon:.2f}, {clat:.2f}   (override; chart put it at {moved[0]}, {moved[1]})")
    else:
        print(f"  centre     {clon:.2f}, {clat:.2f}   (from the chart)")
    print(f"  extent     {km_w:.0f} x {km_h:.0f} km")
    print(f"  lon {min(lons):.2f}..{max(lons):.2f}   lat {min(lats):.2f}..{max(lats):.2f}")

    feat = {"type": "Feature",
            "properties": {"id": a.island,
                           "traced_from": chart["name"],
                           "source_url": chart.get("source_url", ""),
                           "georeference": {"km_per_px": round(kmpx, 3),
                                            "chart_rotation_deg": round(rot, 1),
                                            "landmark_rms_km": round(rms),
                                            "landmarks": len(lms)},
                           "centre": [round(clon, 3), round(clat, 3)],
                           "centre_from_chart": moved,
                           "turned_deg": a.turn or None,
                           "scaled_by": a.scale if a.scale != 1.0 else None,
                           "size_km": [round(km_w), round(km_h)]},
            "geometry": ({"type": "Polygon", "coordinates": [pts]} if len(rings) == 1
                         else {"type": "MultiPolygon",
                               "coordinates": [[r] for r in rings]})}
    if len(rings) > 1:
        feat["properties"]["parts"] = len(rings)
        print(f"  parts      {len(rings)} (main island plus {len(rings)-1} satellites)")
    if a.dry_run:
        print("\n(dry run — nothing written)")
        return
    os.makedirs(OUTDIR, exist_ok=True)
    dest = os.path.join(OUTDIR, f"{a.island}.geojson")
    json.dump(feat, open(dest, "w", encoding="utf-8"), indent=1)
    print(f"  -> {os.path.relpath(dest, ROOT)}")


if __name__ == "__main__":
    main()
