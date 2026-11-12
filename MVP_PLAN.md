# MVP-plan: scenarioverkstad för Västra Trollbäcken

## Aktuell integrationsstatus – 10 november 2026

Scenarioverkstaden har på användarens uppdrag integrerats som en flik i
Projektverkstad. Båda flikarna delar kartpanel. Redigeraren och beräkningarna
återanvänds även av den fristående startfilen. Projektöversikten i
`PROJECT_OVERVIEW.md` beskriver aktuell appstruktur och datastatus.

Den tekniska integrationen ersätter inte användartesterna nedan. Första
dokumenterade användartest, verifierad plangeometri och naturmodell återstår.
Avsnitten om separation och integrationskriterier beskriver den ursprungliga planen.

## Syfte

Projektets första MVP ska bevisa att en användare kan avgränsa ett preliminärt
planområde, skapa ett bebyggelsescenario och få omedelbar återkoppling om
kapacitet, exploatering och sammanhängande obebyggd mark.

MVP:n är ett diskussions- och testverktyg. Den är inte ett juridiskt
planunderlag, en byggrättskontroll eller en färdig ekonomisk kalkyl.

## Geografisk avgränsning

- **Systemgeografi:** Sälenstråket från Sälen by till Hundfjället.
- **Första pilot:** Västra Trollbäcken/Hundfjället.
- **MVP-geometri:** en preliminär polygon som användaren ritar eller ersätter.
- **Senare:** den preliminära polygonen ersätts med verifierad plangeometri.

## Hypotes

Interaktiv geografisk gestaltning kan göra avvägningar mellan bebyggelse,
infrastruktur och sammanhängande natur tydligare och därmed förbättra den
gemensamma diskussionen mellan markägare, arkitekter, kommun och andra berörda.

## Första leveransens omfattning

Måste fungera:

1. Öppna en separat prototyp över Västra Trollbäcken.
2. Visa och ersätta en preliminär planpolygon med ett ritverktyg.
3. Placera förenklade byggnader inom polygonen.
4. Flytta, rotera, skala, duplicera och ta bort byggnader utan en
   Streamlit-omkörning för varje rörelse.
5. Analysera scenariot på begäran.
6. Visa antal byggnader, uppskattade bostäder/bäddar, byggnadsarea,
   exploateringsgrad och sammanhängande obebyggd yta.
7. Markera byggnader som ligger helt eller delvis utanför planområdet.
8. Exportera planområde och byggnader som GeoJSON.

Ingår inte i första leveransen:

- AI-genererade alternativ
- automatisk vägdragning eller VA-dimensionering
- fullständig ekonomi
- 3D-visualisering
- juridisk kontroll mot detaljplan
- verifierad naturvärdesbedömning
- permanent datalagring eller fleranvändarredigering

## Teknisk separation

Prototypen har en egen startfil och kopplas inte in i huvudappens navigation
förrän integrationskriterierna är uppfyllda.

```text
Huvudapp:  streamlit_app.py                       port 8501
MVP:       prototype/scenario_prototype_app.py    port 8510
```

Den interaktiva scenarioredigeraren kör lokala rörelser i webbläsaren. Endast
kommandot **Analysera scenario** skickar den aktuella geometrin till Python och
orsakar en Streamlit-omkörning. Det gör utveckling och granskning snabbare och
isolerar fel från den befintliga workshopappen.

## Utvecklingssteg

1. Dokumentera hypotes, pilot, avgränsning och godkännandekriterier.
2. Skapa en separat localhost-app utan koppling till huvudnavigationen.
3. Lägg in preliminär startpolygon och möjlighet att rita en ny polygon.
4. Bygg en gemensam GIS- och scenarioredigerare för byggnadsobjekt.
5. Implementera flytt, rotation, skalning, duplicering och borttagning.
6. Validera byggnader mot planområdets gräns.
7. Beräkna och visa MVP-måtten.
8. Exportera scenario som GeoJSON.
9. Genomför minst tre användartestcykler och dokumentera återkopplingen.
10. Besluta om regelbaserade rutnät, ringar och kluster.
11. Lägg till kostnads- och infrastrukturmodeller först när antagandena har
    förankrats.
12. Integrera som **Scenarioverkstad** i huvudappen när kriterierna nedan är
    uppfyllda.

## Testcykler och MVP-mognad

| Mättillfälle | Test | Utfall som dokumenteras |
|---|---|---|
| T1 | Definition | Pilot, hypotes, funktioner, mått och användare fastställda |
| T2 | Tekniskt test | Ett scenario kan skapas, analyseras och exporteras |
| T3 | Användartest | Minst tre alternativ jämförs av relevanta användare |
| T4 | Beslutstest | Verktyget används i en faktisk workshop eller beslutssituation |

Vid varje test registreras:

- om uppgiften kunde slutföras
- användarfeedback 1–5
- vad som var svårt att förstå
- om jämförelsen förändrade eller förtydligade ett alternativ
- vilken funktion eller datakälla som saknades mest

## Integrationskriterier

Prototypen får kopplas in i huvudappen när:

1. En användare kan skapa och analysera ett scenario utan utvecklarhjälp.
2. Flytt och rotation känns stabila i normal webbläsare.
3. Geometrin överlever en avsiktlig analysomkörning.
4. Måtten har testats mot kända enkla geometrier.
5. Exporten kan öppnas som giltig GeoJSON.
6. Minst en testcykel har lett till en dokumenterad scenarioförändring.
7. Det är tydligt i gränssnittet vilka uppgifter som är preliminära.

## Fortsatt utveckling

Efter godkänd MVP prioriteras i denna ordning:

1. spara och jämföra tre namngivna scenarier
2. regelbaserade rutnät, ringar och naturanpassade kluster
3. verifierade plan-, höjd-, väg- och naturdata
4. infrastruktur- och kostnadsschabloner
5. indikatoranknytning T1–T4
6. AI-genererade alternativ inom uttryckliga och granskningsbara regler

## Produktbacklog från den ursprungliga visionen

- [x] Användardefinierade mål för kapacitet och sammanhängande obebyggd mark
- [ ] Tre synkroniserade scenariokartor sida vid sida
- [ ] Import av fastighets- eller planområdesgeometri
- [ ] Separat längd, bredd, höjd och våningsantal för byggnader
- [ ] Bebyggelse längs befintlig väg och kompakta bykärnor
- [ ] Rapportexport med karta, mål, nyckeltal, antaganden och begränsningar
- [ ] Hårdgjord yta, väg- och ledningslängd, mobilitet och kostnad
- [ ] Verifierad analys av naturvärde, fragmentering, korridorer och kantzoner
- [ ] Prioritetsstyrda alternativ för natur, kapacitet, ekonomi, klimat och balans
- [ ] Kombinera valda delar från flera scenarier

## Beslutslogg

| Datum | Beslut | Motiv |
|---|---|---|
| 2026-08-13 | Separat prototyp på port 8510 | Snabb granskning och låg risk för huvudappen |
| 2026-08-13 | Västra Trollbäcken som första pilot | Konkret exploateringsfråga och tydliga målkonflikter |
| 2026-08-13 | Användarritad preliminär planpolygon | Verifierad plangeometri saknas ännu |
| 2026-08-13 | Regelbaserad MVP före AI | Interaktion och mätmodell måste bevisas först |
| 2026-08-13 | Scenarier sparas som frysta ögonblicksbilder | Jämförelser ska vara reproducerbara även när arbetsytan ändras |
| 2026-08-13 | Befintlig GIS-panel och lagerlogik återanvänds | Scenarioverkstaden ska komplettera, inte ersätta, appens geografiska analys |
| 2026-08-13 | Snabb redigering separeras från GIS-referenskartan | Hus kan flyttas utan omkörning samtidigt som verifierbara kartlager finns kvar |
| 2026-08-13 | GIS-referensen växlar mellan pilot och hela arbetsområdet | Bebyggelse måste kunna läsas utan att den större systemgeografin försvinner |
| 2026-08-13 | Scenarioredigeraren visas före GIS-referensen i samma vy | Arbetsflödet ska börja med skapandet och därefter ge geografisk kontroll utan ett sidbyte |
| 2026-08-13 | GIS-referens och scenarioredigering slås ihop till en karta | Användaren ska utforma och kontrollera scenariot utan dubbla kartfönster; centrum och zoom bevaras vid lagerbyten |
| 2026-08-13 | Tre regelbaserade startförslag läggs till före AI | Rutnät, ringar och heuristiskt naturanpassade kluster ska kunna granskas, justeras och ångras |
| 2026-08-13 | T3-testprotokollet byggs in efter scenariojämförelsen | Återkoppling ska registreras i samma arbetsflöde och kunna exporteras utan personuppgifter |
| 2026-08-13 | Scenarier bedöms mot explicita mål utan viktad totalpoäng | Användaren ska se vilka krav som klaras utan att målkonflikter döljs i en rangordning |

## Genomförandestatus

- [x] Separat prototyp på port 8510
- [x] Preliminär planpolygon och ritverktyg
- [x] Placera, flytta, rotera, skala, duplicera och ta bort byggnader
- [x] Grundmått och kontroll mot plangräns
- [x] GeoJSON-export
- [x] Spara, återöppna och jämföra upp till tre scenarier
- [x] Gemensam vänsterpanel för plats, radie, bakgrundskarta och GIS-lager
- [x] Gemensam GIS-karta där scenariobyggnader placeras och redigeras direkt
- [x] Visuell granskning i interaktiv webbläsarsession
- [ ] Första dokumenterade användartestet
- [x] Regelbaserade rutnät, ringar och kluster
- [x] Inbyggt och exportbart T3-testprotokoll
- [x] Mål för bostadskapacitet och sammanhängande obebyggd andel
- [ ] Verifierad plangeometri och naturmodell
