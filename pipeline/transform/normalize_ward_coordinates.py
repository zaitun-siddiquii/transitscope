import geopandas as gpd
from shapely.ops import transform
from pathlib import Path

source = Path("data/raw/wards/pune_pmc_wards_2026-05-26.geojson")
output = Path("data/processed/population/pune_pmc_wards_gis_order.geojson")

gdf = gpd.read_file(source)

def swap_xy(geom):
    return transform(lambda x, y, z=None: (y, x) if z is None else (y, x, z), geom)

gdf["geometry"] = gdf.geometry.apply(swap_xy)
gdf = gdf.set_crs("EPSG:4326", allow_override=True)

output.parent.mkdir(parents=True, exist_ok=True)
gdf.to_file(output, driver="GeoJSON")

print(f"Created: {output}")
print(f"Rows: {len(gdf)}")
print(f"CRS: {gdf.crs}")
print(f"Bounds: {gdf.total_bounds}")
print(f"Invalid geometries: {(~gdf.geometry.is_valid).sum()}")
