# Coordinates — provenance

Every island's position, where it came from, and how much to trust it.
Machine-readable equivalents live in `coords_confidence` and `coords_note`
in each `src/content/islands/*.yaml`.

**attested** — a specific published position exists
**approximate** — a described region, no fixed coordinate; I picked a plausible point
**conjectural** — my inference from context; check before relying on it
**unknown** — no position found

Positions are `[lon, lat]`, matching GeoJSON order.

---

## Attested (12)

| id | position | source |
|---|---|---|
| `jacquet` | −39.5, 46.917 | Purdy's *Memoir* (1840): 46°55′N 39°30′W, restored to the charts after a sighting reported in 1789; seen by the brig *Seaflower* of Jersey, 25 April 1836, its mate Thomas Le Gros sketching it (*Nautical Magazine* 1838, p. 366). **Moved Nov 2026** from −43.0, 47.0, which traces to the *New York Times* of 1904 and Wikipedia, ~265 km west of every primary source. |
| `petermann-et-roi-oscar` | 56.59, 82.624 | The middle of the two shores Payer saw from Cape Fligely in April 1874, read off the one-degree graticule of his own map (1876): Petermann Land 57.4–60.8°E, 82.67–83.15°N; King Oscar Land 51.1–53.4°E, 82.0–82.43°N. The sheet puts Cape Fligely about a quarter of a degree too far north; not corrected. |
| `podesta` | −89.133, −32.233 | 32°14′S 89°08′W, reported in 1879 by the captain of the Italian ship *Barone Podestà* (Stommel, *Lost Islands*, and US pilot books, via Wikipedia; original report not seen). |
| `victoria` | −160.7, −6.75 | 6°45′S 160°42′W, "placed on the charts" there, existence "very doubtful", no record of its discovery (US *Pacific Islands Pilot* II, 1916, p. 435). The 1932 Meyers map agrees to ~0.1°; other maps scatter it from 3.5° to 8°S and 160° to 168.5°W. |
| `sarah-ann` | −154.367, 4.0 | 4°00′N 154°22′W, William Taylor's guano claim of 1859; first on Norie's chart of 1836 (via mapmyths.com). Probably Malden Island, at 4°**S**. |
| `schjetman` | −178.967, 16.133 | 16°08′N 178°58′W, Ole Andreas Schjetnan's report of 1868 (via Wikipedia; original not seen). The 1932 Meyers map has it at 16.1°N 179.1°W. |
| `crocker-land` | −102.84, 82.81 | Peary, *Nearest the Pole*: sighted from the summit of Cape Colgate, c. 130 miles NW. **Placed Oct 2026** where the map in that book draws it, read off its polar graticule: the shore runs 101.3 W 83.2 N to 105.8 W 82.5 N. Was −100.0, 83.0. |
| `bradley-land` | −103.94, 84.82 | Cook: extended 84°20′N to 85°11′N at about 102°W. **Placed Oct 2026** where Balch's 1912 chart draws it: 84.35 to 85.21 N, matching his written latitudes, but at 102.9 to 104.8 W, a degree or two west of Cook's 102. Was −102.0, 84.75, the midpoint. **Sources differ** — some give the southern limit as 83°20′N. |
| `maria-de-lajara` | −140.0, 27.0 | Pacific charts registered it around 27°N, 140°W from the late 17th to early 19th century. |
| `ernest-legouve` | −150.667, −35.2 | International Hydrographic Bureau, 9 Feb 1957: 35°12′S 150°40′W. Searched 1982–83, not found. |
| `maria-theresa` | −136.65, −36.833 | Reported 16 Nov 1843 by Capt. Asaph P. Taber of the *Maria-Theresa*. Note: Verne gives 37°11′S 153°00′W on the Paris meridian. |
| `aurora` | −47.865, −52.975 | The Spanish *San Miguel* fixed them at 52°37′S, 47°49′W; surveyed by the *Atrevida*, **21–27 January** 1794 (not 20 Feb). **Now three positions, Oct 2026**, from Espinosa y Tello's *Memorias* (1809, p. 31), W of Cádiz + 6°17′15″: 53°15′22″S 47°57′15″W; 53°02′40″S 47°55′15″W (la Rasa); 52°37′24″S 47°43′15″W (Isla Nueva). `coords` is the group's centre. |
| `dougherty` | −120.333, −59.333 | Capt. Daniel Dougherty of the *James Stewart*, 29 May 1841 (*Nautical Magazine* 1841, p. 783). Keates (September 1859, not 1860) and Stannard 1886 gave slightly different fixes. |
| `saxemberg` | −19.667, −30.75 | Lindeman, 1670: 30°45′S 19°40′W, the position "in the common tables and charts" (Flinders), searched by Flinders in 1801. **Not** Capt. Long's 30°18′S 28°20′W (1809), ~830 km west, though the shape comes from Long's description. Nov 2026. |
| `rupes-nigra` | 0, 90 | The North Pole: "right under the Pole there lies a bare Rock" (Mercator to Dee, 1577, copying Cnoyen); drawn at 90 on Mercator's maps of 1569 and 1595. Nov 2026. |
| `ile-de-sable` | 159.935, −19.227 | The World Vector Shoreline's polygon as GSHHS 2.2.0 (2011) distributes it, centre of its extent; the same place as the 1908 Admiralty chart that first drew it ("Velocity 1876"). Open sea 1,488–2,353 m deep. Nov 2026. |
| `emerald` | 163.0, −57.25 | Capt. C. J. Nockells of the *Emerald*, 13 December 1821, in his own letter quoted by Findlay (1851, p. 678); not "Elliot". The island at 57°15′S 163°E, seen E by N 25 miles from the ship at 57°30′S 162°12′E. **Moved Nov 2026** from the ship's position, ~55 km. |

## Approximate (20)

| id | position | basis |
|---|---|---|
| `hy-brasil` | −15.0, 51.5 | West of Ireland. Position varied across five centuries of charts; there is no single right answer. |
| `mayda` | −20.0, 47.0 | Babcock: open Atlantic far west of lower Brittany, roughly 46–48°N. Migrated westward over time toward Newfoundland and Bermuda. |
| `frisland` | −25.0, 62.5 | Zeno map, 1558: south of Iceland. Reappeared off Labrador in 1630. |
| `buss` | −30.64, 57.98 | From Seller's Chart of the Northerne Sea, 1673: latitude ladder plus ten points on Iceland, Ireland, Scotland and the Scillies (RMS ~40 km). His 1670 draught's own ladder agrees on latitude to 4 km. Was −25.0, 57.0, a placeholder. |
| `antillia` | −45.0, 32.0 | Pizzigano chart, 1424: far west of Portugal, with Satanazes just north. |
| `bermeja` | −91.0, 22.5 | Santa Cruz, 1539; c. 55 nautical miles off the NW Yucatán coast. A seamount sits at 22°38.76′N 90°51.3′W, which is a defensible alternative. |
| `phelipeaux-et-pontchartrain` | −87.956, 47.773 | The group's centre. Bellin's *Carte des lacs du Canada* (1744), fitted to Lake Superior on nine landmarks (RMS 41 km). Pontchartrain (−86.75, 47.86) and Sainte-Anne (−86.39, 47.19) stand where the fit puts them; the fit set the other two on real ground, so **Phélipeaux** moved 24 km NW to −88.75, 47.61 (mid-channel between Isle Royale and the Keweenaw, as Bellin draws it) and **Maurepas** 62 km WSW to −87.00, 48.30 (open water in the north-east quarter). Liberties, Nov 2026. |
| `masfahan` | −15.65, 24.69 | Idrisi 1154 as Miller reconstructed it (1928): 24.69 N on his latitude margin, centre ~42 km off the coast he draws. Laid off from the real coast the island's south end fell on land (the real coast runs SW there), so it keeps Miller's ~20 km gap to the nearest shore instead. Idrisi had no latitudes. Nov 2026. |
| `willoughby-et-matsyn` | 40.214, 75.004 | The pair's centre. Willoughby's log, 14 August 1553 (Hakluyt): "from Seynam East and by North, 160 leagues, being in latitude 72 degrees", which works out at 71.6°N 41.3°E if Seynam is Senja, at the 70°N the log gives it. Shape and arrangement from Mercator 1595; longitude interpolated between the real capes on his sheet, latitude set so the southernmost shore is at 72.0°N (his own parallels say 72.8; corrected by his neighbours, 71.3). Drawn at 0.83 of his scale about the south tip, as he spaces the real capes that much too far apart. South tip 72.0°N 41.4°E. Probably Novaya Zemlya, charted a second time too far west (Asher 1860) |
| `isla-grande` | −35.72, −45.11 | La Roché (1675, via Seixas y Lovera 1690): 45°S, no longitude. **Cook's position**, read off his *Chart of the Southern Hemisphere* (1777, polar stereographic fitted on its parallels): 45.1°S 35.7°W, due north of South Georgia — where Lapérouse (1785) and Colnett (1793) searched. Delisle 1703, the shape's source, reads 45°S 33°W by its graticule (~38°W against its own coast); Dalrymple 1768/69 has 45°S 48°W. Étienne's choice, Nov 2026. |
| `middle-island` | −59.236, −62.903 | Bransfield Strait, ~70 km east of Deception Island. George Powell's chart of 1822, georeferenced on eleven real places of the South Shetlands (RMS 6 km). No written position found, nor who reported it or when it was dropped. |
| `colunas` | 151.4, 24.7 | The middle one of three. **Plancius 1594**, the first to chart them: 24.7°N, 173.9° east of his prime meridian, which eight real places on his sheet put at 21.5°W (20.0–22.8), so 152.4°E, range 151.1–153.9; placed at 151.4, inside it. **Moved Dec 2026** from 155.17, 29.2, the galleon chart in Anson 1748 and the better supported position, because it sat 80 km from Nakanotorishima; now ~650 km. Étienne's choice. |
| `terre-de-sannikov` | 139.293, 77.833 | Toll, 13 August 1886, from the Mogur mouth on Kotelny (Anjou: 76°02′ N, 138°53′ E Greenwich): about 200 km off, "due north of the northern extremity of Kotelnyi" by his own compass correction; Toll put it "under about the 78th degree". The shore's centre, 9.5 km east of the mountains. **Not** Stanford 1922's ~77.5° N 138° E. Nov 2026. |
| `thompson` | 3.847, −54.108 | Norris's own chart (1825): 18.5′ N and 28.9′ E of his Liverpool Island (Bouvet), laid off from the real Bouvet, ~46 km NE. **Not** the charted 53°56′S 5°30′E, which is the same chart read raw: it sits ~1.6° east, so that puts Thompson 150 km from Bouvet. Nov 2026. |
| `pepys` | −61.07, −47.47 | Moll's South Sea Company map, 1711: latitude off its Mercator graticule (47.47 S, agreeing with Cowley's 47°40′), longitude by its offset from the coast Moll draws (4.7° east of his Cabo Blanco), since his longitudes there run ~5° west. Nov 2026. |
| `satanazes` | −34.43, 42.94 | Pizzigano 1424, by its offset from Antillia on that chart's landmark fit (826 km N, 66 km E), laid off from Antillia's chosen position. The fit read raw gives −22.13, 45.58, an extrapolation past the surveyed coasts. Nov 2026. |
| `royllo` | −37.604, 35.26 | Canepa 1489 ("Roillo"), by its offset from Antillia on that sheet at Antillia's inherited scale (218 km W, 27 km S). Provisional with Antillia's own scale on Canepa. Nov 2026. |
| `iles-de-la-compagnie-royale` | 142.911, −49.561 | Arrowsmith's Chart of the Pacific Ocean, 1814 edition, read off its Mercator graticule (fits Mercator to 0.4%). Agrees with Espinosa y Tello 1812 (49°30′S 143°E), Bellingshausen's 1820 search (49°39′S 142°47′E) and Norie 1835 (49°40′S 142°10′E). The later charts' positions south of 50°S are not used. Nov 2026. |
| `californie` | −116.65, 32.8 | Derived, not chosen: the island is real land, so its own headlands have modern positions and Vinckeboons names them. Eight landmarks fit to RMS 127 km. Traced from Vinckeboons c. 1650, 16 parts. Was −114.0, 28.0, a point for a placeholder blob. |
| `coree` | 127.52, 37.64 | Derived, not chosen, as for Californie: six landmarks round Korea (Tsushima, Hirado, Gotō, Kagoshima Bay, Cape Sata, the Ningbo coast) fit Hondius' copy of Teixeira 1595 to RMS 35 km. The island lands at 33.1–42.4 N, about a degree south of the real peninsula. 4 parts. Was 127.5, 37.0, a point for a placeholder blob. |
| `tuanaki` | −160.417, −26.5 | The charted position: Hamond, *Nautical Magazine* 1847, still in Richards 1920. Also printed: 25°15′S 160°35′W and ~25°50′S 160°55′W. The accounts put it nearer, "not more than 200 miles" from Rarotonga (Gill 1856). **Moved Nov 2026** from −158.0, −23.5, a point picked from the accounts, ~400 km NE. |
| `kianida` | 29.62, 42.13 | Georeferenced from the Ulm 1482 sheet, not estimated: eleven coastal city dots from Histria round to Perinthus fit a similarity transform to RMS 35 km, and the island lies inside the ring they enclose. About 130 km off the Bulgarian coast, east of Burgas. Was 33.0, 43.5 — a guess, some 300 km ENE of where the map draws it. |
| `groclant` | −67.75, 73.95 | Ortelius 1570, fitted on twelve landmarks to RMS 208 km, puts it at −58.6, 77.5 — on northern Greenland and Ellesmere. **Moved into Baffin Bay by hand**, turned −32.5° and reduced to 91%, because nothing at the chart's bearing fits above 75% and nothing at full size fits between −60° and +45°. Anticlockwise is the cheap direction. Was −45.0, 72.0, a guess entirely inside the ice sheet. |
| `elizabeth` | −70.0, −57.0 | Drake, October 1578, at latitude 57°S (Hakluyt: "57 and a terce"). **Longitude is unrecorded** — I used the Pactolus Bank area west of Cape Horn. |

## Conjectural (8) — check these

| id | position | reasoning |
|---|---|---|
| `saint-brendan` | −19.01, 27.91 | San Borondón, west of El Hierro: georeferenced on all seven real Canaries of a c. 1760 chart (RMS 14 km). Mercator's placement west of Ireland (≈ −28.7, 52.1) was briefly a separate entry and was dropped: one island, not two. Was −25.0, 30.0, conjectural. |
| `bacalao` | −51.3, 48.2 | Terra dos Bacalhaus, Newfoundland region. Highly variable. **Placed by Claude (Oct 2026, unreviewed):** Gastaldi 1556 draws it where Trinity and Conception Bays are, which is land, so it sits in the nearest open water to Baccalieu Island, 111 km east, 24 km off the coast. Was −52.0, 47.5, a blob. |
| `ile-des-demons` | −59.45, 50.49 | **Placed by the story, not the charts:** off Harrington Harbour on the Côte-Nord, where tradition puts Marguerite de La Rocque's marooning in 1542 (Étienne's call, October 2026). The charts put it off the northern tip of Newfoundland, near Quirpon, and Gastaldi 1556 draws it ~470 km tall. Here it is 10 km, shape from Gastaldi. Often conflated with Satanazes. Was −55.5, 51.5, a point for a placeholder blob lying on the Northern Peninsula. |
| `thule` | −11.0, 60.0 | Pytheas, c. 330 BCE. Variously Iceland, Norway, Shetland. **Moved Oct 2026** off Iceland (was −19.0, 64.0) to where Olaus Magnus' Carta Marina draws *Tile*, separate from Islandia: between a similarity reading (−10.3, 59.2) and an affine one (−12.2, 60.3) on its real neighbours. Still conjectural. |
| `terre-de-davis` | −101.8, −27.17 | Sighted 1687 sailing south from the Galápagos; later conflated with Easter Island (109°W). **Placed Oct 2026** where Vaugondy's *Amérique méridionale* (1750) draws it, read off his own graticule (Ferro taken as 17.66 W): the shore runs 102.6 W 26.2 S to 100.9 W 28.1 S. His San Félix is 0.2° of longitude out and Juan Fernández 1.6°. Wafer's "500 leagues east of Copiapó" would be about 98 W. Now approximate. Was −90.0, −27.0, conjectural. |
| `juan-de-lisboa` | 54.94, −25.96 | From Linschoten 1596, fitted on Réunion, Mauritius, Rodrigues and four points of Madagascar (RMS ~55 km). Was 55.0, −28.0, conjectural. |
| `dos-romeiros` | 68.67, −28.31 | Same chart and fit as Juan de Lisboa, extrapolated ~1500 px beyond Rodrigues. Was 57.0, −26.0, guessed; the chart puts it eleven degrees further east. |
| `los-jardines` | 145.3, 10.6 | **Sources conflict.** English Wikipedia: NE of the Marianas near Guam. German Wikipedia: east of the Marshalls. **Placed by Claude (Oct 2026, unreviewed)** at Saavedra's 1528 island, as the story has it: Ortelius 1589's graticule latitude (10.6 N, matching Saavedra), longitude relative to his Guam. Was 150.0, 21.0, the later chart position struck in 1973. |

## Unknown (3) — I need your notes

| id | why |
|---|---|
| `saint-mathieu` | São Mateus, South Atlantic, but I couldn't source a position. |
| `zanara` | Nothing found under this name. |
| `ile-aux-vaches` | Nothing found under this name. |

These three have `coords` commented out and are skipped by the geojson build.

---

## Also worth flagging

**Spans are lossy by design.** Where I gave an end year for something never
formally struck, treat it as the last chart I could find it on, not a
disproof date. The real account belongs in the story's `notice`.

**`kianida` is in the Black Sea**, which broke the ocean enum — I added
`mer-noire`. Worth deciding whether the Van der Grinten framing should still
work when one island is inland from every ocean.

**Three of the placeholder blobs are misleading in shape**, not just position:
`californie` should be a long N–S sliver, `coree` a peninsula-shaped mass,
and `frisland` the distinctive Zeno lozenge. Those three would repay tracing
first, because their shapes carry the argument. All three are now traced; Corée
came out a thin island rather than a peninsula, which is the point of it.

---

## Update — the three unknowns are resolved

Pulled from the notices on the blog:

| id | position | basis |
|---|---|---|
| `zanara` | 10.99, 42.298 | **Mediterranean**, not Atlantic. Tyrrhenian Sea off Tuscany near Monte Argentario, between Giglio and Giannutri. Mercator 1589 → c. 1720. **Confirmed Oct 2026** by interpolating Mercator's own placement between his Giglio and Giannutri. |
| `saint-mathieu` | −5.08, −1.35 | **Superseded October 2026** — was −13.0, −1.2, from "1000 km north of Ascension". Now from Ortelius' *Africae Tabula Nova* (1570), the chart that gives the shape: anchored on Annobón, ~1200 km due west of it at the sheet's graticule scale. A landmark fit gives −5.47, −1.74 (RMS 201 km); Mercator 1595 agrees on the relation to Annobón. Possibly a confusion with Annobón, at the same latitude. |
| `ile-aux-vaches` | −35.0, 6.2 | Atlantic between South America and Africa, on the Piri Reis map of 1513 — apparently its only appearance. **Refitted Oct 2026** on the fragment's Cape Verde Islands, Cap-Vert and Cabo de São Roque (RMS 62 km); the story's alternative, nine days west of Cerné, would be about −25, 24. Was −30.0, −3.0. |

Zanara needed a `mediterranee` ocean value, the same situation as Kianida in
the Black Sea. Two of thirty-four islands are now in enclosed seas.

## Added

| id | position | basis |
|---|---|---|
| `nakanotorishima` | 154.0, 30.1 | North Pacific east of Japan, charted around 30°N 154°E. Approximate — worth checking against the 1941 chart. |
| `nimrod` | −158.5, −56.5 | **Attested.** Eilbeck, 1828: 56°30′S 158°30′W (Findlay 1851, after Horsburgh). Biscoe 1831 gave 56°03′S 157°50′W. **Moved Nov 2026** from a rounded −158.0, −56.0. |

Both have `draft: true` story files carrying their notice and map image, which
keeps them showing as *à venir* on the map until the prose is finished.

## Gotcha worth remembering

**d3-geo reads polygons spherically.** An exterior ring wound the wrong way
doesn't render as a small island — it renders as *the entire planet except
that island*, i.e. a burgundy disc swallowing the map. This bit me on the first
render.

`scripts/build_geojson.py` now forces clockwise winding. QGIS and geojson.io
both export RFC 7946 counterclockwise, so **anything you trace will need
flipping**. Run the winding check before committing new geometry.
