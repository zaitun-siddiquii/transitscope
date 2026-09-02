import geopandas as gpd
from pathlib import Path

source = Path(
    "data/processed/population/pune_pmc_wards_gis_order.geojson"
)

output = Path(
    "data/processed/population/ward_origins.geojson"
)

wards = gpd.read_file(source)

if len(wards) != 58:
    raise ValueError(f"Expected 58 wards, found {len(wards)}")

wards["origin_geometry"] = wards.geometry.representative_point()

origins = wards[
    ["wardnum", "Name1", "Name2", "origin_geometry"]
].copy()

origins = gpd.GeoDataFrame(
    origins.drop(columns="origin_geometry"),
    geometry=origins["origin_geometry"],
    crs=wards.crs,
)

origins["ward_id"] = origins["wardnum"].astype(str)

origins.to_file(output, driver="GeoJSON")

print(f"Created: {output}")
print(f"Wards: {len(origins)}")
print(f"CRS: {origins.crs}")
print(f"Invalid origins: {origins.geometry.is_empty.sum()}")
print("\nFirst 5 origins:")
print(
    origins[
        ["ward_id", "Name1", "geometry"]
    ].head().to_string(index=False)
)
