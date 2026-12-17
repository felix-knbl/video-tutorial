import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import contextily as cx
    import duckdb
    import geopandas as gpd
    import marimo as mo
    import matplotlib.pyplot as plt
    import osmnx as ox

    DATA = mo.notebook_dir() / "data"
    DATA.mkdir(exist_ok=True)
    return DATA, cx, duckdb, gpd, mo, ox, plt


@app.cell
def _(mo):
    mo.md(r"""
    # Overture vs. OpenStreetMap: supermarkets in Graz

    **Do Overture and OSM agree on Graz's supermarkets?**
    """)
    return


@app.cell
def _(duckdb):
    # 1. DuckDB: "spatial" for geometry, "httpfs" to read files from the cloud
    con = duckdb.connect()
    con.sql("INSTALL spatial; LOAD spatial;")
    con.sql("INSTALL httpfs; LOAD httpfs;")
    con.sql("SET s3_region = 'us-west-2';")
    return (con,)


@app.cell
def _(DATA, gpd, ox):
    # 2. Graz city boundary (downloaded once, then read from data/)
    boundary_file = DATA / "graz_boundary.geojson"
    if not boundary_file.exists():
        ox.geocode_to_gdf("Graz, Austria")[["geometry"]].to_file(boundary_file)

    graz = gpd.read_file(boundary_file).to_crs(4326)
    xmin, ymin, xmax, ymax = graz.total_bounds  # bounding box for the download
    return graz, xmax, xmin, ymax, ymin


@app.cell
def _(DATA, con, xmax, xmin, ymax, ymin):
    # 3. Overture places in the Graz bounding box (downloaded once, then read from data/)
    RELEASE = "2026-11-18.0"  # Overture publishes a new release every month
    overture_file = DATA / f"overture_places_graz_{RELEASE}.parquet"

    if not overture_file.exists():
        con.sql(f"""
            COPY (
                SELECT * EXCLUDE (geometry), ST_X(geometry) AS lon, ST_Y(geometry) AS lat
                FROM read_parquet('s3://overturemaps-us-west-2/release/{RELEASE}/theme=places/type=place/*')
                WHERE bbox.xmin BETWEEN {xmin} AND {xmax}
                  AND bbox.ymin BETWEEN {ymin} AND {ymax}
            ) TO '{overture_file}' (FORMAT parquet)
        """)

    con.sql(f"CREATE OR REPLACE VIEW places AS SELECT * FROM read_parquet('{overture_file}')")
    con.sql("SELECT count(*) AS places FROM places").df()
    return


@app.cell
def _(con):
    # 4a. What's inside? All columns
    con.sql("DESCRIBE places").df()[["column_name", "column_type"]]
    return


@app.cell
def _(con):
    # 4b. Most common categories in Graz
    con.sql("""
        SELECT taxonomy.primary AS category, count(*) AS n
        FROM places
        GROUP BY category
        ORDER BY n DESC
        LIMIT 15
    """).df()
    return


@app.cell
def _(con):
    # 5. Which category is a supermarket? Look at the data, don't guess.
    con.sql("""
        SELECT taxonomy.primary AS category, count(*) AS n
        FROM places
        WHERE taxonomy.primary LIKE '%supermarket%'
           OR taxonomy.primary LIKE '%grocer%'
        GROUP BY category
        ORDER BY n DESC
    """).df()
    return


@app.cell
def _(con, gpd, graz, mo):
    # 6. Overture supermarkets = category "grocery_store", inside the city boundary
    _df = con.sql("""
        SELECT id, names.primary AS name, lon, lat
        FROM places
        WHERE taxonomy.primary = 'grocery_store'
    """).df()

    overture = gpd.GeoDataFrame(_df, geometry=gpd.points_from_xy(_df.lon, _df.lat), crs=4326)
    overture = overture.clip(graz).to_crs(32633)  # UTM 33N: distances in metres
    mo.md(f"**{len(overture)}** Overture supermarkets in Graz (category: grocery_store)")
    return (overture,)


@app.cell
def _(DATA, gpd, graz, mo, ox):
    # 7. OSM supermarkets: shop=supermarket (downloaded once, then read from data/)
    osm_file = DATA / "osm_supermarkets_graz.gpkg"
    if not osm_file.exists():
        _raw = ox.features_from_polygon(graz.geometry[0], tags={"shop": "supermarket"})
        _raw.reset_index()[["id", "name", "geometry"]].rename(columns={"id": "osm_id"}).to_file(osm_file)

    osm = gpd.read_file(osm_file).to_crs(32633)
    mo.md(f"**{len(osm)}** OSM supermarkets in Graz (shop=supermarket)")
    return (osm,)


@app.cell
def _(gpd, mo, osm, overture):
    # 8. Compare: an Overture point is "in both" if an OSM store is within 50 m
    pairs = gpd.sjoin_nearest(overture, osm[["osm_id", "geometry"]], max_distance=50)

    in_osm = overture["id"].isin(pairs["id"])  # True/False per Overture point
    in_overture = osm["osm_id"].isin(pairs["osm_id"])  # True/False per OSM store

    mo.md(f"""
    - OSM supermarkets also in Overture: **{in_overture.sum()} of {len(osm)}**
    - only in OSM: **{(~in_overture).sum()}**
    - Overture places without an OSM match: **{(~in_osm).sum()} of {len(overture)}**
    - Overture points that matched: **{in_osm.sum()}** (more than the OSM stores, so some appear twice)
    """)
    return in_osm, in_overture


@app.cell
def _(cx, graz, in_osm, in_overture, osm, overture, plt):
    # 9. Map with three groups
    fig, ax = plt.subplots(figsize=(8, 8))
    graz.to_crs(3857).boundary.plot(ax=ax, color="black", linewidth=1)
    overture[in_osm].to_crs(3857).plot(ax=ax, color="green", markersize=30, label="in both")
    osm[~in_overture].representative_point().to_crs(3857).plot(ax=ax, color="orange", markersize=30, label="only OSM")
    overture[~in_osm].to_crs(3857).plot(ax=ax, color="purple", markersize=30, label="only Overture")
    cx.add_basemap(ax, source=cx.providers.Esri.WorldGrayCanvas)
    ax.legend()
    ax.set_axis_off()
    ax
    return


if __name__ == "__main__":
    app.run()
