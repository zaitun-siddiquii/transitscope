import geopandas as gpd

wards = gpd.read_file(
    "data/processed/population/pune_pmc_wards_gis_order.geojson"
)

# Use UTM Zone 43N for metre-based buffering around Pune.
wards_m = wards.to_crs("EPSG:32643")

study_area = wards_m.geometry.union_all()
buffered = study_area.buffer(5000)

buffered_wgs84 = gpd.GeoSeries(
    [buffered],
    crs="EPSG:32643"
).to_crs("EPSG:4326")

minx, miny, maxx, maxy = buffered_wgs84.total_bounds

print(f"Buffered OSM bbox:")
print(f"west  = {minx}")
print(f"south = {miny}")
print(f"east  = {maxx}")
print(f"north = {maxy}")
