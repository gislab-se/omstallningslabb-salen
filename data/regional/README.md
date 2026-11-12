# Befolkning och kollektivtrafik

Paketerade 10 november 2026 från befintliga lokala original. Inga API-nycklar
eller hämtningar behövs i appen. Underlaget omfattar rektangeln 12–17° öst och
59,7–62,6° nord: Dalarna med omnejd, inte en administrativ länsavgränsning.

## WorldPop

`worldpop_2026.tif` är ett utsnitt av `swe_pop_2026_CN_100m_R2025A_v1.tif`
från `C:\gislab\projekt\sv_handelskammaren\data\worldpop`.
Originalets rutnät, EPSG:4326, Float32, värden och NoData=-99999 bevaras.
Upplösningen är 3 bågsekunder (nominellt 100 m; rutorna är inte 100 × 100 m i Dalarna).
Värdena är modellerade personer per originalruta för 1 januari 2026, inte gästnätter.

Originalets kvitto, källänk, licens, checksumma och bearbetningsuppgifter finns i
`worldpop_metadata.json`. Källa: [WorldPop Global2 R2025A/v1](https://doi.org/10.5258/SOTON/WP00839),
CC BY 4.0. Utsnittet innehåller svensk befolkning; inga norska värden tillförs.

Appen summerar giltiga originalvärden med rutans mittpunkt inom arbetsområdet.
Kartbilden projiceras till EPSG:3857 och begränsas till 900 pixlar på längsta sidan,
med maxvärdet från berörda originalrutor per bildpixel. Bilden är en visning;
den används aldrig för befolkningssumman. Noll och NoData är transparenta men
räknas separat. Skalan är fast: >0–<1, 1–<5, 5–<20, 20–<100, ≥100 personer/originalruta.

## Kollektivtrafik

`transit.json.gz` innehåller 8 916 hållplatslägen och 1 353 linjevarianter från
`C:\gislab\projekt\kollektivtrafik\data\processed\dalarna`.
[Trafiklab GTFS Regional / Dalatrafik](https://www.trafiklab.se/api/gtfs-datasets/gtfs-regional/)
är källa. Referensveckan för avgångsmått är **31 augusti–6 september 2026**,
enligt `transit_metadata.json`. Detta är ett sparat tidtabellsunderlag, inte realtid.

Enbart påstigningslägen (`location_type=0` eller tom) inom leveransens rektangel
ingår; överordnade stationer utesluts för att undvika dubbelräkning av lägen.
Hållplatslägen utan avgångar finns kvar och visas grått. Antal lägen är inte antal
unika hållplatsnamn. Avgångar är tidtabellshändelser, inte antal resenärer.

Linjerna kommer från `route_shapes`, förenklade med tolerans 0,00005 grader
(cirka 3–6 m här). `links` används endast för linjenamn, aldrig som linjegeometri.
En linjevariant kan finnas i GTFS utan turer under referensveckan. Appen klipper
linjer och filtrerar hållplatser mot samma arbetsområde som övriga lager.
Vissa GTFS-varianter består av endast två koordinater och är schematiska;
lagret ska inte användas som verifierad vägsträckning utan kontroll.

## Återskapa eller uppdatera

Kör från repots rot med de lokala källorna tillgängliga:

```powershell
& .\.venv\Scripts\python.exe scripts\prepare_regional_data.py
```

Alternativa indata anges med `--worldpop`, `--transit` och `--output`.
För en annan trafikvecka: uppdatera GTFS-projektets bearbetade data först,
paketera sedan om här. Sidopanel och kartunderlag läser perioden från metadata.
Uppdatera även projektöversikt och denna fil. Filerna i källprojekten ändras inte.
