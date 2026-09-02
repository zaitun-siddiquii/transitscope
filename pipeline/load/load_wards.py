from pathlib import Path
import os

import geopandas as gpd
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

SOURCE = Path("data/raw/wards/pune_pmc_wards_2026-05-26.geojson")


def main():
    if not SOURCE.exists():
        raise FileNotFoundError(SOURCE)

    gdf = gpd.read_file(SOURCE)

    if len(gdf) != 58:
        raise ValueError(f"Expected 58 wards, found {len(gdf)}")

    if gdf.crs is None:
        raise ValueError("Ward layer has no CRS")

    gdf = gdf.to_crs("EPSG:4326")

    if (~gdf.geometry.is_valid).any():
        raise ValueError("Ward layer contains invalid geometries")

    if gdf["wardnum"].isna().any():
        raise ValueError("Missing ward numbers")

    gdf["ward_id"] = gdf["wardnum"].astype(str)
    gdf["ward_name"] = (
        gdf["Name1"].fillna("").astype(str).str.strip()
        + " - "
        + gdf["Name2"].fillna("").astype(str).str.strip()
    ).str.strip(" -")

    engine = create_engine(os.environ["DATABASE_URL"])

    with engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE ward_boundaries CASCADE"))

        for _, row in gdf.iterrows():
            conn.execute(
                text("""
                    INSERT INTO ward_boundaries
                        (ward_id, ward_name, source, vintage_year, geom)
                    VALUES
                        (:ward_id, :ward_name, :source, :vintage_year,
                         ST_Multi(ST_SetSRID(ST_GeomFromText(:wkt), 4326)))
                """),
                {
                    "ward_id": row["ward_id"],
                    "ward_name": row["ward_name"],
                    "source": "BharAtlas/OpenCity",
                    "vintage_year": 2026,
                    "wkt": row.geometry.wkt,
                },
            )

    print(f"Loaded {len(gdf)} Pune PMC wards into PostGIS.")


if __name__ == "__main__":
    main()
