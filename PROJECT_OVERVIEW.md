## Syfte och geografisk omfattning

Projektverkstad Sälenfjällen samlar geografiska underlag, samband, projektidéer och
bebyggelsealternativ för arbetet inom Omställningslabb Sälenfjällen. Frågan är hur
markanvändning, bostäder, arbete, service, mobilitet och landskap kan bidra till ett
fungerande vardagsliv för fastboende, säsongsanställda och besökare.

Labbets geografi omfattar Sälens by och fjällanläggningarna från Kläppen till Stöten.
Appens platskatalog innehåller även angränsande orter och förbindelser. Kartorna
utgår från en vald plats och ett arbetsområde med 1–100 km radie. Scenarioverkstadens
första fall är Västra Trollbäcken/Hundfjället, med en preliminär startpolygon som kan
ersättas genom att rita en ny.

Detta dokument är gemensamt underlag för användare och för den som vidareutvecklar
projektet. Det visas på sidan Lägesbild och finns som `PROJECT_OVERVIEW.md` i repot.
Senast uppdaterat: 10 november 2026.

## Frågor som vägleder arbetet

- Hur hänger människors vardagsbehov ihop med bostäder, arbetsplatser, service och resor?
- Hur skiljer sig förutsättningarna mellan platser, målgrupper och delar av året?
- Vilka rumsliga alternativ är möjliga och vilka avvägningar behöver diskuteras?
- Vilka aktörer har ansvar, rådighet och förmåga att bidra till en förändring?

## Appens sidor och flikar

| Sida | Innehåll och användning |
|---|---|
| **Lägesbild** | Projektöversikt, funktioner, källor, status och principer för fortsatt arbete. Labbets bakgrund finns som fördjupning. |
| **Platser och samband** | Karta med platsval, arbetsområde och lager för bebyggelse, befolkning, kollektivtrafik, service, natur, kultur och landskap. Platsval och relevanta lager delas med övriga geografiska sidor. |
| **Sambandskarta** | Relationsgraf över platser, aktörer, målgrupper och systemfrågor, kompletterad med sammanställningar från aktiva GIS-lager och egna kartobjekt. |
| **Projektspår** | Beskrivningar av finansierade projekt, paketservice och möjliga egna frågeställningar. Spåren är diskussionsunderlag. |
| **Projektverkstad → Projektarbete** | Rita och beskriv punkter, linjer och ytor. Formulera problem, målgrupp, behovsägare och test. Exportera geografier som GeoJSON och projektkort som Markdown. |
| **Projektverkstad → Scenarioverkstad** | Avgränsa planområde, placera och redigera byggnader, analysera och jämföra upp till tre sparade alternativ. Regelbaserade startförslag, explicita mål, GeoJSON-export och testprotokoll ingår. |
| **Konsortiet** | Kompetenser, möjliga bidrag och frågor att förankra inför samverkan. Rollbeskrivningarna används även i nya projektkort. |

Scenarioverkstaden delar plats, radie, bakgrund och GIS-lager med Projektarbete.
Dess planpolygon och byggnader är egna scenarioobjekt: ett nytt platsval flyttar inte
ett påbörjat bebyggelseförslag. Scenarier, analyser och testrespons sparas i den
aktuella sessionen; exportera det arbete som ska bevaras efter att sessionen stängts.

**Sälenfjällen i 3D** är fortsatt en fristående terrängapp i `salen_3d/`. Den visar
höjdmodell, vägar, platser och höjdkurvor. Den kan komplettera diskussionen om
landskapet; den är ännu inte kopplad till scenarioverkstadens byggnader.

## Datakällor som används

| Källa och underlag | Omfattning och tid | Användning och antaganden |
|---|---|---|
| Labbeskrivningen från Formas/ShiftSweden, projektbeslut och mötesunderlag | Sälenfjällen. Befolkningsuppgifter i labbeskrivningen avser bland annat 2022; projektbeslut 28 april 2026. | Bakgrund, utmaningar och platskatalog. Dokumentens årtal är inte en gemensam aktuell mätperiod. |
| Appens platskatalog och formulerade samband | Sälenfjällen och angränsande orter. | Översiktliga koordinater och arbetshypoteser. Relationsgrafen visar även manuellt definierade samband. |
| Länsstyrelsen Dalarna och riksintresseunderlag, bland annat från Riksantikvarieämbetet | Lokalt paketerade lager i `data/map_context/lst_layers.gpkg`, klippta mot arbetsområdet. Ett gemensamt källår är inte fastställt. | Landskapstyp, landskapskaraktär, kulturmiljö, friluftsliv och skyddad natur. Källversion behöver kontrolleras per lager. |
| Täthetsraster för skogliga värdekärnor | Lokal rasterbild och metadata i `data/map_context/`; 3 000 m analys i underlagets filnamn. Källår behöver verifieras. | Geografisk kontext. Rastervärdenas betydelse ska läsas med källmetadata. |
| OpenStreetMap via Overpass | Hämtas för valt område; täckning och taggning varierar. | Möjliga mötesplatser, service och indikativa byggnadstyper. Klassning behöver lokal tolkning. |
| SCB:s statistiska fritidshusområden | Referensår 2020, hämtas via WFS för kartområdet. | Områdesstatistik om fritidshus, inte aktuell beläggning. |
| Paketleveransprojektets underlag | Kommunala paketvolymer 2024 och servicepunkter 2026 i Malung-Sälen. | Möjliga vardagsnoder. Kommunvolymer är inte uppmätta flöden per nod. |
| WorldPop Global2, R2025A/v1 | Modellerad befolkning 1 januari 2026. Paketerat utsnitt för Dalarna med omnejd, Sverige. | Personer per originalruta (3 bågsekunder; nominellt 100 m, inte 100 × 100 m här). Summan använder rutor vars mittpunkt ligger i arbetsområdet. Inte besöksbeläggning. |
| Trafiklab GTFS Regional / Dalatrafik | Hållplatslägen och linjesträckningar. Avgångsmått gäller 31 augusti–6 september 2026. | Blå hållplatser har avgångar under referensveckan, grå saknar avgångar. Linjevarianter kan sakna trafik denna vecka. Varken realtid eller all trafik i området. |
| Lantmäteriets markhöjdmodell och bearbetat NVDB-vägnät | 3D-appens lokala pilotområde. Terrängfil genererad 24 augusti 2026, 50 m grid enligt metadata. | Terräng och vägar i 3D; rutstorlek och bearbetningsdatum beskriver denna leverans, inte ursprunglig mätnoggrannhet eller mättid. |
| OpenStreetMap och Esri World Imagery | Bakgrundskartor; bilddatum varierar. | Orientering och visuell kontext. Attribution visas i kartorna. |
| Användarritade objekt och bebyggelsescenarier | Aktuell session och vald planpolygon. | Egna förslag. Bostäder/bäddar bygger på schabloner; sammanhängande obebyggd mark är ett geometriskt mått. |

Källänkar: [Labbeskrivning](https://formas.se/download/18.700a16351999df7984a4ba9f/1759747948601/Beskrivning%20omst%C3%A4llningslabb%20-%20S%C3%A4lenfj%C3%A4llen.pdf),
[SCB:s fritidshusområden](https://www.scb.se/vara-tjanster/oppna-data/oppna-geodata/statistiska-fritidshusomraden/),
[OpenStreetMap](https://www.openstreetmap.org/copyright).

## Befolkning och kollektivtrafik i kartorna

Aktivera **Befolkning 2026 (WorldPop)**, **Hållplatslägen** och **Linjesträckningar**
under GIS-lager i sidopanelen. Lagren följer vald plats och radie i Platser och
samband och i Projektverkstadens båda flikar. Sambandskartan visar sammanställningar;
befolkningsnoden visas med relationen Bebyggelse och boende, hållplatsnoden med Mobilitet.

Underlagen ligger i `data/regional/` och kräver ingen hämtning vid körning.
De kommer från `C:\gislab\projekt\sv_handelskammaren\data\worldpop` respektive
`C:\gislab\projekt\kollektivtrafik\data\processed\dalarna`. Originalfilerna är bevarade.
Utsnittet 12–17° öst, 59,7–62,6° nord är en rektangulär leverans för Dalarna med
omnejd, inte länsgränsen. Delvis täckning anges när arbetsområdet går utanför utsnittet.
WorldPop-underlaget omfattar svensk befolkning; norska områden ingår inte.

WorldPops analysvärden är oförändrade. Kartbilden projiceras till Web Mercator och
begränsas till 900 bildpunkter på längsta sidan. Vid översikt visar färgen högsta
originalvärdet per bildpixel, inte summerad befolkning i den bildpixeln. Noll och
NoData visas transparent men hålls isär i beräkningen. GTFS-linjer är förenklade
ursprungliga sträckningar; raka länkar mellan hållplatser används inte som linjekarta.
Vissa linjevarianter är dock schematiska redan i GTFS-underlaget.

Källor: [WorldPop och licens CC BY 4.0](https://doi.org/10.5258/SOTON/WP00839),
[Trafiklab GTFS Regional](https://www.trafiklab.se/api/gtfs-datasets/gtfs-regional/).
Bearbetning och uppdatering beskrivs i `data/regional/README.md` och `README.md`.

## Tillgängliga underlag för senare tillägg

- **Byggnader och marktäcke:** `data/data_qgis/salen_3d_context_clipped.gpkg`
  innehåller enligt tillhörande README Lantmäteriet-lager för 3D-områdets terrängtäckning
  med 1 km buffert, i SWEREF 99 TM. Källår och täckning behöver kontrolleras per lager.
  Dessa GIS-underlag är ännu inte samma sak som byggnadslager i webbvyn.

## Status, beslut och fortsatt arbete

**Genomfört:** huvudappens sex sidor, gemensam kartpanel, geografisk projektverkstad,
scenarioverkstad som flik med återanvänd redigerare, valbara WorldPop- och
kollektivtrafiklager samt en fristående 3D-app.

**Beslutat:** behåll appens karaktär, utveckla varsamt, använd gemensamma rollbeskrivningar
och håll besöksscenariot med antagna övernattande personer i ett separat projekt.
Scenarioverkstadens fristående startfil behålls för befintliga körningar.

**Möjlig samverkan:** konsortiet kan tillsammans med Trivector utveckla och pröva
planeringsmodell och samverkansbaserat arbetssätt. Ett uppdrag och en ansvarsfördelning
är ännu inte överenskomna.

**Föreslaget:** fortsatta gemensamma fall och användartest samt uppdatering av
kollektivtrafikens referensvecka inför analys av en annan säsong. Teknisk integration
innebär inte att användartest eller
verifiering av plangeometri och naturmodell är genomförda.

## Arbetsprinciper för vidareutveckling

1. Läs projektinstruktioner, denna översikt och aktuell kod. Kontrollera användarens
   ändringar innan du arbetar vidare; tidigare planer är inte automatiskt nya uppdrag.
2. Gör små, avgränsade ändringar och återanvänd redigerare, beräkningslogik och dataläsare.
3. Bevara originaldata, dokumentera källor och skilj fakta, beräkningar och antaganden.
4. Bevara ritade objekt, formulär och scenarier vid flikbyten och ändrade kartinställningar.
5. Kontrollera berörda funktioner, särskilt analys, jämförelse och export. Redovisa vad
   som faktiskt verifierats och vad som återstår. Körkommandon finns i `README.md`.
6. Uppdatera denna översikt när funktioner eller datakällor förändras. Gemensamma
   kompetensbeskrivningar finns i `salen_app/catalog.py` och används i Konsortiet och projektkort.
