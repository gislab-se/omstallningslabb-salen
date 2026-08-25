# Sälen 3D – terrängutbredning

`salen_3d_terrain_coverage.gpkg` är ett klippunderlag i **EPSG:3006 (SWEREF 99 TM)** för den publicerade 3D-modellen.

Använd lagret **`valid_terrain_coverage`** för att klippa nya vägar, vatten och markanvändning. Det visar de celler där den publicerade höjdmodellen har giltig data. `terrain_model_extent` är den fulla rektangeln som modellen laddar, inklusive eventuella NoData-luckor. `source_tiles` visar de 23 Lantmäteriet-rutor (10 × 10 km) som höjdmodellen byggts från.

Nuvarande webbundlag:

- 50 m grid, utbredning 375000–412500 E och 6762500–6802500 N.
- 92,15 % av gridets celler har giltig höjddata. Resterande celler ska vara luckor i 3D-vyn och bör normalt inte användas som klippyta.
- Höjdmodellen kommer från Lantmäteriets Markhöjdmodell (`dtm-cog`), planläge SWEREF 99 TM och höjd RH 2000.

Prestanda för nya lager i webbläsaren: klipp först i QGIS, behåll bara relevanta objekt och förenkla geometrier. För vägar är ungefär 10–20 m förenkling en lämplig startpunkt; exportera till GeoJSON i WGS 84 (EPSG:4326). Undvik mycket stora polygonlager eller tusentals detaljerade objekt samtidigt, eftersom de ritas i webbläsaren.

Detta är ett visualiserings- och utforskningsunderlag, inte ett projekterings- eller beslutsunderlag.
