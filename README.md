# Projektverkstad Sälenfjällen

En liten Streamlit-app som hjälper Kia, Lablab och GISlab att skapa en gemensam
lägesbild och formulera ett möjligt innovationsprojekt inom Omställningslabb
Sälenfjällen.

Version 0.1 är byggd för arbetsmötet den 10 augusti 2026. Den är ett
diskussions- och workshopunderlag, inte en färdig projektansökan eller ett
kommunalt beslutsunderlag.

## Appens sex vyer

1. **Lägesbild** – systemutmaningar, fakta, arbetshypotes och centrala begrepp.
2. **Platser och samband** – GIS-arbetsyta med lagerkontroller, konstant karta och platsinformation.
3. **Sambandskarta** – kartans valda plats som relationsgraf för aktörer, målgrupper och systemfrågor.
4. **Projektspår** – redan finansierade projekt och tre öppna konsortiespår.
5. **Projektverkstad** – formulär som kan förifyllas från kartan och skapar ett nedladdningsbart projektkort.
6. **Konsortiet** – preliminära roller, mötesmilstolpar och öppna frågor.

## Starta appen

```powershell
python -m venv .venv
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt
& ".\.venv\Scripts\python.exe" -m streamlit run streamlit_app.py
```

Appen är utvecklad och validerad mot Streamlit 1.60.0.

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
- Sidan **Platser och samband** läser publika natur-, kultur-, frilufts- och
  landskapslager från
  `C:\gislab\data\energiplanering_dalarna\data\cloud\lst_layers.gpkg` och
  klipper dem dynamiskt mot arbetsområdet. Sökvägen kan ersättas med
  miljövariabeln `SALEN_CONTEXT_GPKG`.
- Täthetsrastret för skogliga värdekärnor läses från metadatafilen
  `tathetsanalys_3000m_procent.overlay.json` och kan ersättas med
  miljövariabeln `SALEN_BOREAL_META`.
- Inga Novusrespondenter eller andra potentiellt känsliga persondata används.

## Validering

```powershell
& ".\.venv\Scripts\python.exe" scripts\validate_app.py
```
