# Sälenfjällen i 3D

En fristående Three.js-prototyp för publicering på `gislab.se/lab/salenfjallen-3d/`.
Den utgår från samma klientarkitektur som `vattern_3d`, men bygger terrängen från
Lantmäteriets Markhöjdmodell Nedladdning.

## Lokal utveckling

```powershell
cd salen_3d
npm install
npm run dev
```

Sidan startar utan höjddata för att gränssnitt och interaktion ska kunna testas.
I det läget står det uttryckligen att terrängen är illustrativ och den får inte
användas som analysunderlag.

## Skapa publicerbar terräng

Markhöjdmodell Nedladdning är COG-filer i SWEREF 99 TM/RH 2000. Sälenpilotens
STAC-sökning träffar collection `mhm-67_3` och asseten `data`. Behörighet kan
behövas för vissa åtkomster; lägg aldrig användaruppgifter i Git.

```powershell
& "..\.venv\Scripts\python.exe" -m pip install -r requirements-data.txt
python scripts/fetch_stac.py --bbox 12.925 61.150 13.020 61.200
```

Om Lantmäteriet kräver behörighet: kopiera `.env.local.example` till
`.env.local` och fyll i användarnamn och lösenord där. Filen är ignorerad av
Git; skicka aldrig uppgifterna i chatten.

Skriptets standardvärden är rätt för Sälenpiloten. När COG-filerna finns lokalt
genereras webbfilerna:

```powershell
$tiles = @(Get-ChildItem data/raw -Filter '*.tif' | ForEach-Object FullName)
python scripts/build_terrain.py --input $tiles --bbox 387500 6780000 410000 6787500 --resolution 25
```

Kommandot ovan är den aktuella 22,5 × 7,5 km-modellen från Sälen by via
Lindvallen och Högfjället till Tandådalen, Hundfjället och Västra Trollbäcken.
Kontrollera alltid bbox och det producerade gridets utbredning i QGIS innan
publicering. Skriptet skapar
`public/data/terrain/salen-pilot.bin` och metadata i `salen-pilot.json`;
webbplatsen hittar dem automatiskt.

## Bygg och publicera

```powershell
npm run build
```

Publicera innehållet i `dist/` under webbplatsens mapp
`/lab/salenfjallen-3d/`. Vite använder den sökvägen som standard. För en annan
målmapp kan byggsteget få `VITE_BASE_PATH` som miljövariabel.

## Datakälla och attribution

När riktig terräng har byggts visar sidan: “Lantmäteriet, Markhöjdmodell
Nedladdning. Plan: SWEREF 99 TM. Höjd: RH 2000.” Komplettera före skarp
publicering med villkor och tidpunkt enligt den hämtade produktens metadata.
