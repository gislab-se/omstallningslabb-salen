# Projektverkstad Sälenfjällen

En Streamlit-app för gemensam lägesbild, geografiskt projektarbete och
bebyggelsescenarier inom Omställningslabb Sälenfjällen. Konsortiet förenar
geografisk analys och utveckling med fysisk planering, gestaltning och dialog.

Appen är ett diskussions- och workshopunderlag. [Projektöversikten](PROJECT_OVERVIEW.md)
beskriver syfte, datakällor, status och arbetsprinciper för användare och fortsatt
utveckling. Samma dokument visas på sidan Lägesbild.

## Appens sex vyer

1. **Lägesbild** – projektöversikt, datakällor, status och labbets bakgrund.
2. **Platser och samband** – GIS-arbetsyta med lagerkontroller, konstant karta och platsinformation.
3. **Sambandskarta** – kartans valda plats som relationsgraf för aktörer, målgrupper och systemfrågor.
4. **Projektspår** – redan finansierade projekt och tre öppna konsortiespår.
5. **Projektverkstad** – flikarna **Projektarbete** (karta och projektkort) och
   **Scenarioverkstad** (avgränsning, bebyggelseredigering, analys och jämförelse).
6. **Konsortiet** – kompetenser, möjliga bidrag och frågor att förankra inför samverkan.

## Starta appen

```powershell
python -m venv .venv
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt
& ".\.venv\Scripts\python.exe" -m streamlit run streamlit_app.py
```

Appen är utvecklad och validerad mot Streamlit 1.60.0.

## Scenarioverkstad

Scenarioverkstaden finns som flik i huvudappens **Projektverkstad**. De två
flikarna delar kartpanel och förblir monterade vid flikbyte, så att lokala
redigeringar och formulär bevaras. Scenarioobjekten ligger kvar även när kartans
plats eller radie ändras.

Gemensam rendering finns i `prototype/scenario_workshop.py`; projektarbetets
karta och formulär finns i `salen_app/project_workshop.py`. Båda använder
befintlig beräknings- och exportlogik.

Den fristående startfilen finns kvar och använder samma scenarioverkstad:

```powershell
& ".\.venv\Scripts\python.exe" -m streamlit run prototype\scenario_prototype_app.py --server.port 8510
```

Den långsiktiga planen och testcyklerna finns i `MVP_PLAN.md`. Integrationen är
teknisk; första dokumenterade användartestet och verifierad plangeometri återstår.

Prototypen innehåller även ett T3-testprotokoll. När tre scenarier har sparats
kan en anonym testrespons registreras efter jämförelsen och exporteras som JSON.
Svaren ligger endast i den aktuella webbläsarsessionen tills de exporteras.

Varje scenario kan bedömas mot uttryckliga mål för minsta bostadskapacitet och
minsta sammanhängande obebyggda andel. Målstatusen sparas med scenariot utan att
räknas om till en dold totalpoäng.

## Relationsgrafen

Kartans valda plats delas med sidan Sambandskarta och styr grafens fokus. Användaren kan välja
geografiska kopplingar, mobilitet, aktörer, målgrupper och systemutmaningar. Med `pyvis`
installerat visas en drag- och zoombar graf. Annars används en inbyggd
Mermaid-reservvisning.

Version 0.1 har avsiktligt envägsinteraktion:

```text
karta/platsval -> relationsgraf och projektverkstad
```

Tvåvägsinteraktion, verifierade hållplatser och restider är ett möjligt senare
tillägg. Det ska inte blockera mötesversionen.

## Datastatus

- Fakta och geografier kommer från labb- och platsbeskrivningen,
  minnesanteckningarna och Formas sammanställning av finansierade projekt.
- Punktkoordinater är översiktliga och markerade som sådana i appen.
- Planområden ska ersättas med kommunens verifierade geometrier.
- Sidan **Platser och samband** läser paketerade publika natur-, kultur-,
  frilufts- och landskapslager från `data/map_context/lst_layers.gpkg` och
  klipper dem dynamiskt mot arbetsområdet. En annan sökväg kan anges med
  miljövariabeln `SALEN_CONTEXT_GPKG`.
- Täthetsrastret för skogliga värdekärnor och dess metadata ligger i
  `data/map_context`. Metadatafilen kan ersättas med miljövariabeln
  `SALEN_BOREAL_META`.
- Inga Novusrespondenter eller andra potentiellt känsliga persondata används.
- **WorldPop 2026 och Dalatrafik:** aktiveras under GIS-lager i den gemensamma
  sidopanelen. Befolkning, hållplatslägen och linjesträckningar visas i kartan och
  Projektverkstadens båda flikar. Se [databeskrivningen](data/regional/README.md)
  för täckning, perioder och metod. Kollektivtrafikens avgångsmått gäller
  31 augusti–6 september 2026. Paketerade data används utan externa projekt eller
  API-nycklar vid appkörning.

Återskapa de regionala leveranserna från de lokala originalen:

```powershell
& ".\.venv\Scripts\python.exe" scripts\prepare_regional_data.py
```

## Validering

```powershell
& ".\.venv\Scripts\python.exe" scripts\validate_app.py
& ".\.venv\Scripts\python.exe" scripts\validate_scenario_mvp.py
& ".\.venv\Scripts\python.exe" scripts\validate_workshop_integration.py
& ".\.venv\Scripts\python.exe" scripts\validate_regional_layers.py
```
