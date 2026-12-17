# Coles or Woolies: which is closer?

A one-dot-per-person map of Australia. Every dot is one estimated resident, coloured by whether the nearest supermarket (in a straight line) is a Coles or a Woolworths. Zoom in anywhere to find the border between the two.

About 6 in 10 Australians live closer to a Woolworths than a Coles:

| | Coles | Woolworths |
|---|---|---|
| People closer | 11.3M (41%) | 16.3M (59%) |
| Median distance to nearest store | 1.9 km | 1.6 km |
| Mean distance to nearest store | 8.5 km | 6.1 km |

The means are pulled up by people in remote areas.

The style follows the old one-dot-per-person maps by Brandon Martin-Anderson (Census Dotmap), Eric Fischer and Bill Rankin.

## How it was made

- **People.** ABS 2021 Census mesh block counts, scaled area by area to the ABS June 2025 estimated resident population for each SA2 (Regional population, 2024–25): 27.6 million people on the mainland and Tasmania. Each mesh block's people are shared out across the building footprints inside it (Overture Maps), favouring homes and apartments over sheds, shops and factories, then summed into squares about 90 m across.
- **Stores.** Coles and Woolworths supermarkets from Overture Maps places, with Coles Express, petrol, liquor (Liquorland, BWS, Dan Murphy's), offices, distribution centres and duplicates removed: 895 Coles and 1,232 Woolworths.
- **Distances.** Straight-line (great-circle) distance from each square to the nearest store of each chain, worked out in the browser.
- **Roads and street names.** Overture Maps transportation segments, motorways down to residential streets. Dots that would land on a road are moved elsewhere in their square.
- **Drawing.** WebGL. Dots get brighter where they overlap, as in the original Census Dotmap, and are thinned out at low zoom.

## Files

| Path | Contents |
|---|---|
| `index.html` | The whole app: page, map renderer and a Web Worker |
| `pop.txt` | Population squares (gzip, base64) |
| `stores.json` | Store list |
| `places.json`, `land.json` | Place-name labels, coastline and state borders (Natural Earth) |
| `roads_major.txt`, `roads/` | Road geometry, overview and per-region tiles |
| `names/` | Street-name tiles; rural tiles are packed several to a file |
| `pipeline/` | The Python scripts used to build the data files, kept as they were run (paths and inputs are specific to the build machine) |

It is a static site with no build step. To run it locally:

```sh
python3 -m http.server
```

then open http://localhost:8000.

## Data sources and licences

- Australian Bureau of Statistics: *Census of Population and Housing: Mesh Block Counts, 2021*, *ASGS Edition 3 Mesh Blocks*, and *Regional population, 2024–25*. © Commonwealth of Australia, licensed under CC BY 4.0.
- Overture Maps Foundation, release 2026-11-18.0: places (CDLA-Permissive-2.0), buildings and transportation (ODbL, including data © OpenStreetMap contributors). The derived road, street-name and population files in this repository contain data from these sources and are available under the ODbL.
- Natural Earth (public domain).

Store locations come from open map data and may be incomplete or out of date. Colours are approximations of the two brands' colours; neither company is affiliated with this map.
