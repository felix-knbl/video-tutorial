# Overture vs. OSM: does Graz have the same supermarkets in both?

A 3–5 minute GIS tutorial (dataset exploration) as a [marimo](https://marimo.io) notebook.

## What the tutorial shows

I query **Overture Maps places** for Graz with **DuckDB**, find the supermarkets, and compare them with
**OpenStreetMap** `shop=supermarket`. You will learn:

- what's inside Overture places (columns, the most common categories in Graz)
- how to find the right category by looking at the data. In Overture, supermarkets are
  `grocery_store`, not `supermarket`. Filtering on a guessed value returns 0 results
- how to match two datasets (an Overture point within 50 m of an OSM store) and sort them into
  **in both / only Overture / only OSM**
- what to watch out for: category names, places without a category, duplicates,
  release versions and licences


## Results (Overture release 2026-11-18.0)

| | Overture (`grocery_store`) | OSM (`shop=supermarket`) |
|---|---|---|
| Features in Graz | 223 | 170 (89 points, 81 buildings) |
| in both (50 m) | 154 points | 137 stores |
| only in one source | 69 | 33 |

154 Overture points match only 137 OSM stores, so some stores appear more than once in Overture
(duplicates). Overture's `grocery_store` is broader than OSM's `shop=supermarket`: it also includes
small grocery shops. 463 Overture places in Graz have no category at all.

## Data

| | Overture Maps places | OpenStreetMap |
|---|---|---|
| Source | `s3://overturemaps-us-west-2/release/2026-11-18.0/theme=places/type=place/` | Overpass API via OSMnx, `shop=supermarket` |
| Version | release `2026-11-18.0` (schema v2.0.0) | downloaded December 2026 |
| Category | `taxonomy.primary = 'grocery_store'` | `shop=supermarket` (points and building polygons) |
| Area | bounding box of the Graz boundary, clipped to the boundary | Graz municipal boundary (from OSM) |
| Licence | CDLA-Permissive-2.0, Apache-2.0 or CC0-1.0, depending on the source provider. Places contain **no** OSM data | ODbL 1.0, © OpenStreetMap contributors |
| Local file | `data/overture_places_graz_2026-11-18.0.parquet` | `data/osm_supermarkets_graz.gpkg`, `data/graz_boundary.geojson` |

**Basemap:** Esri World Gray Canvas via contextily (loaded online when the map cell runs).

The files in `data/` are a snapshot, so you don't have to wait for the downloads. Delete them to
download fresh data. If you change `RELEASE`, check the
[release calendar](https://docs.overturemaps.org/release-calendar/) first: Overture changes its schema
between releases (`categories` was removed in v2.0.0).

**Licence note:** the comparison combines ODbL data with Overture data. That can count as a
derivative database of OSM, so treat the results as ODbL.

## How to run

You need [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/felix-knbl/video-tutorial.git
cd video-tutorial
uv sync
uv run marimo edit notebook.py
```

The notebook opens in your browser. With the files in `data/` everything runs offline, except the
basemap in the map cell.

**Notes**
- **VS Code:** trust the folder (click "Restricted Mode" in the status bar), otherwise the marimo
  extension is disabled. Select the `.venv` as interpreter.
- **No data files:** the first run needs internet. DuckDB downloads its `spatial` and `httpfs`
  extensions, the Overture query can take a few minutes, and the OSM download uses the Overpass API
  (some networks block it).
