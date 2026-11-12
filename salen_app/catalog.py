from __future__ import annotations

from typing import Any


PROJECT_DESCRIPTION_URL = (
    "https://formas.se/download/18.700a16351999df7984a4ba9f/"
    "1759747948601/Beskrivning%20omst%C3%A4llningslabb%20-%20S%C3%A4lenfj%C3%A4llen.pdf"
)

FUNDED_PROJECTS_URL = (
    "https://formas.se/soka-finansiering/alla-utlysningar/utlysningar/"
    "2025-09-17-impact-innovation-geografiska-omstallningslabb---innovationsprojekt.html"
    "#finansierade-projekt"
)


PACKAGE_DELIVERY_PROFILE = {
    "total_packages": "cirka 356 000",
    "b2c_packages": "cirka 185 000",
    "service_records": "21",
    "service_clusters": "12",
    "actors": "6",
    "municipality_type": "Mycket avlägset belägen landsbygdskommun",
    "screening_rank": "10 av 15",
    "source": (
        "Paketvolymer 2024 per kommun och Servicepunkter 2026 Dalarna, "
        "paketleveransprojektets första screening."
    ),
    "limitation": (
        "Paketvolymerna finns bara på kommunnivå och servicepunktsrader är inte samma sak "
        "som unika fysiska platser. Underlaget visar därför möjliga noder, inte faktisk "
        "belastning, säsongsvariation eller en färdig riskbedömning."
    ),
}


PACKAGE_SERVICE_POINTS: list[dict[str, Any]] = [
    {"id": "package-lima-coop", "name": "Coop Lima", "locality": "Lima", "lat": 60.93600, "lon": 13.35991, "services": "DHL, PostNord och Schenker", "node_type": "Paketombud"},
    {"id": "package-lima-bring", "name": "Coop Lima, Bring", "locality": "Lima", "lat": 60.93624, "lon": 13.35985, "services": "Bring", "node_type": "Paketombud"},
    {"id": "package-salen-coop", "name": "Coop Sälen", "locality": "Sälen", "lat": 61.15578, "lon": 13.26679, "services": "DHL och Schenker", "node_type": "Paketombud"},
    {"id": "package-salen-coop-box", "name": "Paketbox vid Coop Sälen", "locality": "Sälen", "lat": 61.15622, "lon": 13.26669, "services": "Instabee", "node_type": "Paketbox/skåp"},
    {"id": "package-salen-ica", "name": "ICA Nära Sälen", "locality": "Sälen", "lat": 61.15736, "lon": 13.26568, "services": "Bring, Instabee och PostNord", "node_type": "Paketombud och paketbox"},
    {"id": "package-tandadalen", "name": "Tandådalen Hemköp", "locality": "Tandådalen", "lat": 61.17949, "lon": 12.99001, "services": "Instabee", "node_type": "Paketbox/skåp"},
    {"id": "package-rorbacksnas", "name": "ICA Nära Rörbäcksnäs", "locality": "Rörbäcksnäs", "lat": 61.13314, "lon": 12.81120, "services": "Bring", "node_type": "Paketombud"},
    {"id": "package-sorsjon", "name": "Handlar'n Sörsjön", "locality": "Sörsjön", "lat": 61.41080, "lon": 13.08400, "services": "Tillväxtverket", "node_type": "Butik med stöd"},
    {"id": "package-malungsfors", "name": "24 Food Malungsfors", "locality": "Malungsfors", "lat": 60.73460, "lon": 13.55764, "services": "Tillväxtverket", "node_type": "Butik med stöd"},
    {"id": "package-malung-okq8", "name": "OKQ8 Malung", "locality": "Malung", "lat": 60.67933, "lon": 13.73198, "services": "DHL och Schenker", "node_type": "Paketombud"},
    {"id": "package-malung-ica", "name": "ICA Supermarket Malung", "locality": "Malung", "lat": 60.68345, "lon": 13.71219, "services": "Bring, Instabee och PostNord", "node_type": "Paketombud och paketbox"},
    {"id": "package-malung-hemkop", "name": "Hemköp Malung", "locality": "Malung", "lat": 60.68492, "lon": 13.71149, "services": "Instabee", "node_type": "Paketbox/skåp"},
]


PACKAGE_DELIVERY_SYNERGIES = [
    {
        "title": "Vardagsnoder och tredje platser",
        "text": (
            "Paketombud och paketboxar ligger vid befintliga butiker i Sälen by, Tandådalen, "
            "Rörbäcksnäs och Lima. De kan analyseras som återkommande vardagsmålpunkter och "
            "möjliga noder för service, möten och delad mobilitet."
        ),
    },
    {
        "title": "Samordnade resor och flöden",
        "text": (
            "Paketresor kan jämföras med kollektivtrafik, kommunala transporter, varuleveranser "
            "och andra sista-milen-flöden. Det är en testbar hypotes, men rutt- och tidsdata saknas ännu."
        ),
    },
    {
        "title": "Säsongsvariation som gemensam analysfråga",
        "text": (
            "Sälenappens data om tillfällig befolkning kan kombineras med paketprojektets "
            "servicenoder. För att mäta effekten behövs paketvolymer per nod och period, inte bara årsvolym per kommun."
        ),
    },
]


PACKAGE_DELIVERY_TEST = {
    "hypothesis": (
        "Om paketservice samlokaliseras och tidsmässigt samordnas med vardagsservice och mobilitet "
        "kan fler ärenden klaras med färre separata bilresor."
    ),
    "scope": "Sälen by, Tandådalen och Rörbäcksnäs under fyra veckor i en hög- eller lågsäsong.",
    "measure": (
        "Dagliga paketvolymer per nod, färdsätt och kombinerade ärenden i ett frivilligt kort frågeunderlag, "
        "restid till noden samt aktörernas möjligheter att samordna leveranser."
    ),
}


SYSTEM_CHALLENGES = [
    {
        "id": "bilberoende",
        "title": "Minska bilberoendet",
        "question": (
            "Hur gör vi oss av med bilberoendet samtidigt som platsen görs "
            "inkluderande, tillgänglig och attraktiv?"
        ),
    },
    {
        "id": "aret_runt",
        "title": "Göra vardagslivet möjligt året runt",
        "question": (
            "Hur utvecklas platsen med god livskvalitet för boende och "
            "säsongsanställda i ett fossilfritt Sälenfjällen?"
        ),
    },
    {
        "id": "inkludering",
        "title": "Låta social hållbarhet styra",
        "question": (
            "Hur skapas en spelplan där social hållbarhet vägleder och "
            "medborgare aktivt bidrar i omställningen?"
        ),
    },
]


FACTS = [
    {"label": "Sammanhängande stråk", "value": "cirka 55 km", "note": "längs riksväg 66"},
    {"label": "Fast befolkning i området", "value": "2 195", "note": "uppgift för 2022"},
    {"label": "Tillfällig befolkning", "value": "50 000–100 000", "note": "under delar av året"},
    {"label": "Gästnätter", "value": "5,2 miljoner", "note": "per år"},
    {"label": "Säsongsanställda", "value": "nästan 7 000", "note": "sommar eller vinter"},
    {"label": "Vision", "value": "2050", "note": "fossilfritt och inkluderande"},
]


PLACE_CONTEXT = [
    {
        "title": "Tryck på natur och infrastruktur",
        "text": "Besökstoppar belastar vägar, samhällsservice och de naturvärden som besöksnäringen är beroende av.",
    },
    {
        "title": "Bostäder för vardagsliv och arbete",
        "text": "Fastboende och omkring 7 000 säsongsanställda konkurrerar på en bostadsmarknad som också präglas av fritidsboende.",
    },
    {
        "title": "Ojämn tillgång till service och kollektivtrafik",
        "text": "Det stora avståndet, säsongsvariationerna och skilda trafiksystem gör vardagen särskilt svår utan egen bil.",
    },
    {
        "title": "Klimat och bilberoende",
        "text": "Personbil och lastbil dominerar samtidigt som fossilfri turism är en förutsättning för destinationens långsiktiga utveckling.",
    },
    {
        "title": "Sociala och ekonomiska skillnader",
        "text": "Omställningen behöver fungera även för människor med lägre inkomster, utan bil eller körkort och med svagare tillgång till beslut.",
    },
]


CALL_FRAME = [
    {
        "title": "Aktiv aktörskonstellation",
        "text": "Minst två projektparter ska ha aktiva roller och minst en part ska vara behovsägare.",
    },
    {
        "title": "Lokal förankring och rådighet",
        "text": "Projektet ska svara mot faktiska lokala behov och engagera aktörer som kan pröva eller implementera resultatet.",
    },
    {
        "title": "Tre skiften",
        "text": "Cirkulära affärsmodeller, alternativ till enskilt bilresande och integrerad planering av byggd miljö och mobilitet.",
    },
    {
        "title": "Två projektkategorier",
        "text": "Utforskande projekt eller projekt som testar och skalar upp. Konsortiet behöver välja ambitionsnivå.",
    },
    {
        "title": "Minst två systemdimensioner",
        "text": "Projektet ska kombinera minst två av teknik och processer, affärsmodeller, infrastruktur, lagar och regler samt kultur och värderingar.",
    },
    {
        "title": "Gemensamt labbarbete",
        "text": "Finansierade projekt ska avsätta minst 150 timmar per år för gemensamt lärande och utveckling i omställningslabbet.",
    },
]


VISION_2050 = [
    "En internationell förebild för hållbar omställning av besöksområden i glesbygd.",
    "Bevarade naturvärden, skapade ekonomiska värden och goda livsmiljöer för fler åretruntboende.",
    "Fossilfria resor och anläggningar, delad mobilitet och nya affärsmodeller för service och infrastruktur.",
    "Besökare, boende och civilsamhälle som aktivt bidrar till naturvård, kulturliv och lokal utveckling.",
]


LAB_METHOD = [
    "Utgå från en lokal systemutmaning och en aktör med rådighet.",
    "Bygg ett minsta testbart arbetssätt, en tjänst eller en process.",
    "Mät med tidiga indikatorer och lär tillsammans med labbet.",
    "Förbättra lösningen och skapa förutsättningar för spridning och uppskalning.",
]


PLACE_SOURCE_STATUS = {
    "salen_by": ("Officiell plats", "Beskrivningen av Omställningslabb Sälenfjällen"),
    "lindvallen": ("Officiell plats", "Beskrivningen av Omställningslabb Sälenfjällen"),
    "klappen": ("Officiell plats", "Beskrivningen av Omställningslabb Sälenfjällen"),
    "hogfjallet": ("Officiell plats", "Beskrivningen av Omställningslabb Sälenfjällen"),
    "tandadalen": ("Officiell plats", "Beskrivningen av Omställningslabb Sälenfjällen"),
    "hundfjallet": ("Officiell plats", "Beskrivningen av Omställningslabb Sälenfjällen"),
    "stoten": ("Officiell plats", "Beskrivningen av Omställningslabb Sälenfjällen"),
    "faxfjallet": ("Officiell plats", "Beskrivningen av Omställningslabb Sälenfjällen"),
    "airport": ("Officiell plats", "Beskrivningen av Omställningslabb Sälenfjällen"),
    "rorbacksnas": ("Officiell plats", "Beskrivningen av Omställningslabb Sälenfjällen"),
    "lima": ("Angränsande geografi", "Beskrivningen av Omställningslabb Sälenfjällen"),
    "malung": ("Angränsande geografi", "Beskrivningen av Omställningslabb Sälenfjällen"),
    "salfjallstorget": ("GISlabs projekthypotes", "Minnesanteckningar och GISlabs tolkning"),
    "vastra_trollbacken": ("Behöver verifieras", "Tolkning av Hundfjället västra; kontrollera mot planhandling"),
}


PLACES: list[dict[str, Any]] = [
    {
        "id": "salen_by",
        "name": "Sälens by",
        "kind": "Åretruntort",
        "lat": 61.156,
        "lon": 13.268,
        "priority": "Hög",
        "summary": "Kommundelscentrum med permanentboende, service, skola och kollektivtrafik.",
        "opportunity": "Stärka vardagsservice, mötesplatser och kopplingen till fjällanläggningarna.",
        "groups": ["Fastboende", "Unga", "Pendlare"],
        "actors": ["Malung-Sälens kommun", "Malungshem", "Dalatrafik"],
        "challenges": ["bilberoende", "aret_runt", "inkludering"],
        "connections": ["lindvallen", "lima", "rv66"],
        "coordinate_status": "Översiktlig",
    },
    {
        "id": "salfjallstorget",
        "name": "Sälfjällstorget",
        "kind": "Mötesplats",
        "lat": 61.159,
        "lon": 13.192,
        "priority": "Hög",
        "summary": "Befintlig nod med verksamheter och potential som tredje plats.",
        "opportunity": "Testa hur en turismnod kan skapa värden även för vardagsliv och lokalsamhälle.",
        "groups": ["Fastboende", "Säsongsanställda", "Besökare", "Företag"],
        "actors": ["Lokala verksamheter", "SkiStar", "Malung-Sälens kommun"],
        "challenges": ["aret_runt", "inkludering"],
        "connections": ["lindvallen", "salen_by"],
        "coordinate_status": "Översiktlig",
    },
    {
        "id": "lindvallen",
        "name": "Lindvallen",
        "kind": "Fjällanläggning",
        "lat": 61.163,
        "lon": 13.195,
        "priority": "Medel",
        "summary": "Stor fjällanläggning nära Sälens by med service och arbetsplatser.",
        "opportunity": "Knyta samman boende, arbete och service med mindre behov av egen bil.",
        "groups": ["Säsongsanställda", "Besökare", "Fastboende"],
        "actors": ["SkiStar", "Malung-Sälens kommun"],
        "challenges": ["bilberoende", "aret_runt"],
        "connections": ["salen_by", "salfjallstorget", "hogfjallet", "rv66"],
        "coordinate_status": "Översiktlig",
    },
    {
        "id": "klappen",
        "name": "Kläppen",
        "kind": "Fjällanläggning",
        "lat": 61.031,
        "lon": 13.340,
        "priority": "Medel",
        "summary": "Expanderande familjeägd anläggning söder om Sälens by.",
        "opportunity": "Pröva ski-in/ski-out, klimatvänlig planering och vardagskopplingar.",
        "groups": ["Besökare", "Säsongsanställda", "Företag"],
        "actors": ["Kläppen Ski Resort", "Malung-Sälens kommun"],
        "challenges": ["bilberoende", "aret_runt"],
        "connections": ["salen_by", "rv66"],
        "coordinate_status": "Översiktlig",
    },
    {
        "id": "hogfjallet",
        "name": "Högfjället",
        "kind": "Fjällanläggning",
        "lat": 61.166,
        "lon": 13.127,
        "priority": "Medel",
        "summary": "Fjällanläggning mellan Lindvallen och Tandådalen–Hundfjället.",
        "opportunity": "Binda samman målpunkter och boenden längs fjällstråket.",
        "groups": ["Besökare", "Säsongsanställda"],
        "actors": ["SkiStar"],
        "challenges": ["bilberoende"],
        "connections": ["lindvallen", "tandadalen", "rv66"],
        "coordinate_status": "Översiktlig",
    },
    {
        "id": "tandadalen",
        "name": "Tandådalen",
        "kind": "Fjällanläggning",
        "lat": 61.177,
        "lon": 12.999,
        "priority": "Hög",
        "summary": "Sammanlänkat skidområde med Hundfjället och teststråk för autonom buss.",
        "opportunity": "Koppla befintliga mobilitetstester till boende och vardagsfunktioner.",
        "groups": ["Besökare", "Säsongsanställda", "Fastboende"],
        "actors": ["SkiStar", "Malung-Sälens kommun", "Region Dalarna"],
        "challenges": ["bilberoende", "aret_runt"],
        "connections": ["hogfjallet", "hundfjallet", "autonom_buss", "rv66"],
        "coordinate_status": "Översiktlig",
    },
    {
        "id": "hundfjallet",
        "name": "Hundfjället",
        "kind": "Fjällanläggning",
        "lat": 61.174,
        "lon": 12.965,
        "priority": "Hög",
        "summary": "Expansionsområde med bostäder, hotell, personalboenden och centrumfunktioner.",
        "opportunity": "Pröva om ny bebyggelse kan stödja ett bilsnålt åretruntliv.",
        "groups": ["Säsongsanställda", "Fastboende", "Besökare"],
        "actors": ["SkiStar", "Malung-Sälens kommun", "Lima besparingsskog"],
        "challenges": ["bilberoende", "aret_runt", "inkludering"],
        "connections": ["tandadalen", "vastra_trollbacken", "airport", "autonom_buss", "rv66"],
        "coordinate_status": "Översiktlig",
    },
    {
        "id": "vastra_trollbacken",
        "name": "Västra Trollbäcken",
        "kind": "Möjligt pilotområde",
        "lat": 61.181,
        "lon": 12.941,
        "priority": "Hög",
        "summary": "Pågående planering väster om Hundfjällets befintliga lift- och pistområde.",
        "opportunity": "Jämföra turistisk exploatering med sociala, vardagliga och mobilitetsmässiga värden.",
        "groups": ["Fastboende", "Säsongsanställda", "Besökare"],
        "actors": ["SkiStar", "Malung-Sälens kommun", "Lima besparingsskog"],
        "challenges": ["bilberoende", "aret_runt", "inkludering"],
        "connections": ["hundfjallet", "rv66"],
        "coordinate_status": "Preliminär – verifiera mot planhandling",
    },
    {
        "id": "stoten",
        "name": "Stöten",
        "kind": "Fjällanläggning",
        "lat": 61.263,
        "lon": 12.879,
        "priority": "Medel",
        "summary": "Nordlig anläggning med långt avstånd till Sälens by och ambition om helårsutveckling.",
        "opportunity": "Testa service och delad mobilitet i den mest perifera anläggningsnoden.",
        "groups": ["Besökare", "Säsongsanställda", "Företag"],
        "actors": ["Stöten i Sälen", "Malung-Sälens kommun"],
        "challenges": ["bilberoende", "aret_runt"],
        "connections": ["faxfjallet", "rv66", "norge"],
        "coordinate_status": "Översiktlig",
    },
    {
        "id": "faxfjallet",
        "name": "Faxfjället",
        "kind": "Planerat utvecklingsområde",
        "lat": 61.281,
        "lon": 12.823,
        "priority": "Medel",
        "summary": "Stort utvecklingsområde nära norska gränsen.",
        "opportunity": "Integrera cirkulär exploatering, naturvärden och bilsnål tillgänglighet tidigt.",
        "groups": ["Besökare", "Säsongsanställda", "Företag"],
        "actors": ["Stöten i Sälen", "Malung-Sälens kommun"],
        "challenges": ["bilberoende", "aret_runt"],
        "connections": ["stoten", "norge"],
        "coordinate_status": "Preliminär",
    },
    {
        "id": "airport",
        "name": "Scandinavian Mountains Airport",
        "kind": "Transportnod",
        "lat": 61.159,
        "lon": 12.840,
        "priority": "Medel",
        "summary": "Flygplats med nationella och internationella kopplingar nära Rörbäcksnäs.",
        "opportunity": "Koppla ankomstresor till gemensamma och fossilfria resor i fjällområdet.",
        "groups": ["Besökare", "Säsongsanställda"],
        "actors": ["Flygplatsen", "Region Dalarna", "Destination Sälenfjällen"],
        "challenges": ["bilberoende"],
        "connections": ["rorbacksnas", "hundfjallet", "framtida_jarnvag"],
        "coordinate_status": "Översiktlig",
    },
    {
        "id": "rorbacksnas",
        "name": "Rörbäcksnäs",
        "kind": "Ort",
        "lat": 61.129,
        "lon": 12.814,
        "priority": "Medel",
        "summary": "Ort nära flygplatsen och gränsen mot Norge.",
        "opportunity": "Synliggöra vardagsrelationer som ligger utanför anläggningsorterna.",
        "groups": ["Fastboende", "Pendlare"],
        "actors": ["Malung-Sälens kommun", "Lokalsamhället"],
        "challenges": ["bilberoende", "aret_runt", "inkludering"],
        "connections": ["airport", "norge", "rv66"],
        "coordinate_status": "Översiktlig",
    },
    {
        "id": "lima",
        "name": "Lima",
        "kind": "Ort",
        "lat": 60.936,
        "lon": 13.366,
        "priority": "Bakgrund",
        "summary": "Ort söder om Sälens by med service- och pendlingsrelationer.",
        "opportunity": "Förstå fjällområdets beroende av ett större vardagsgeografiskt system.",
        "groups": ["Fastboende", "Pendlare"],
        "actors": ["Malung-Sälens kommun", "Dalatrafik"],
        "challenges": ["bilberoende", "aret_runt"],
        "connections": ["salen_by", "malung", "rv66"],
        "coordinate_status": "Översiktlig",
    },
    {
        "id": "malung",
        "name": "Malung",
        "kind": "Kommunalt centrum",
        "lat": 60.683,
        "lon": 13.716,
        "priority": "Bakgrund",
        "summary": "Kommunens centralort och koppling till Västerdalsbanan.",
        "opportunity": "Visa regionala beroenden för service, arbete och framtida järnväg.",
        "groups": ["Fastboende", "Pendlare"],
        "actors": ["Malung-Sälens kommun", "Region Dalarna", "Trafikverket"],
        "challenges": ["bilberoende", "aret_runt"],
        "connections": ["lima", "framtida_jarnvag", "rv66"],
        "coordinate_status": "Översiktlig",
    },
]


CONCEPT_NODES = {
    "rv66": {"name": "Riksväg 66", "kind": "Mobilitet"},
    "autonom_buss": {"name": "Autonom buss Tandådalen–Hundfjället", "kind": "Mobilitet"},
    "framtida_jarnvag": {"name": "Möjlig framtida järnväg", "kind": "Mobilitet"},
    "norge": {"name": "Trysil och Norge", "kind": "Geografi"},
}


FUNDED_PROJECTS = [
    {
        "reference": "2025-03099",
        "title": "Delade mobilitetssystem mellan kommuner minskar bilberoende",
        "lead": "Region Gotland",
        "focus": "Samverkan mellan turistkommuner för hållbar mobilitet.",
        "watch": "Vår idé bör tillföra ett tydligt bebyggelse-, vardagslivs- eller platsutvecklingsperspektiv.",
    },
    {
        "reference": "2025-03072",
        "title": "Integrerad samhällsplanering och mobilitet för fjällmiljö",
        "lead": "Trivector Mobility AB",
        "focus": "Planeringsmodeller anpassade för fjäll- och turistområden.",
        "watch": "Sök samverkan eller en avgränsad GIS-modul i stället för att duplicera en planeringsmodell.",
    },
    {
        "reference": "2025-03098",
        "title": "Datadriven mobilitetsomställning och integrerad planering",
        "lead": "Lindholmen Science Park AB",
        "focus": "Analys av rörelsemönster för att minska bilberoende.",
        "watch": "Undvik en generell mobilitetsdashboard; koppla data till fysisk miljö och social konsekvens.",
    },
    {
        "reference": "2025-03075",
        "title": "Cirkulära boenden, minskat bilberoende och systemintegration",
        "lead": "RISE Research Institutes of Sweden AB",
        "focus": "Flexibla bostadslösningar för säsongsanställda.",
        "watch": "Komplettera med lokalisering, vardagsservice, mötesplatser eller uppföljningsindikatorer.",
    },
]


PROJECT_TRACKS = [
    {
        "id": "aret_runt",
        "title": "Från turistbäddar till åretruntliv",
        "case": "Västra Trollbäcken och Hundfjället",
        "question": "Hur kan ny bebyggelse skapa vardagsvärden även för fastboende och säsongsanställda?",
        "test": "Jämför ett traditionellt exploateringsscenario med ett scenario där service, mötesplatser och delad mobilitet byggs in från början.",
        "indicators": ["Närhet till vardagsservice", "Tillgång utan egen bil", "Åretruntfunktioner", "Berörda målgrupper"],
        "fit": "Tydlig koppling mellan byggd miljö, mobilitet och social hållbarhet.",
    },
    {
        "id": "tredje_platsen",
        "title": "Den tredje platsen i fjällmiljö",
        "case": "Sälfjällstorget och Lindvallen",
        "question": "Hur kan en turismnod bli en inkluderande mötesplats för hela lokalsamhället?",
        "test": "Prototypa program, öppettider och tillgänglighetsåtgärder tillsammans med olika användargrupper.",
        "indicators": ["Åretruntöppna funktioner", "Blandning av målgrupper", "Upplevd tillhörighet", "Resmöjligheter"],
        "fit": "Förenar fysisk planering, rumslig gestaltning, geografisk analys och dialog om platsens kvaliteter.",
    },
    {
        "id": "vardag_utan_bil",
        "title": "Vardagen utan egen bil",
        "case": "Sälens by–Lindvallen–Hundfjället",
        "question": "Hur påverkar lokaliseringen av bostäder, arbete och service möjligheten att leva utan egen bil?",
        "test": "Bygg en enkel nulägesbild och pröva ett fåtal förändringar i service- och mobilitetsnoder.",
        "indicators": ["Restid till arbete och service", "Antal nåbara målpunkter", "Säsongsskillnader", "Transportfattigdom"],
        "fit": "Relevant men måste avgränsas mot de redan finansierade mobilitetsprojekten.",
    },
]


CONSORTIUM_ROLES = [
    {
        "name": "GISlab",
        "role": "GIS-expert och utvecklare",
        "contribution": (
            "Geografisk analys, dataintegration och snabb utveckling av interaktiva verktyg. "
            "Gör frågor, rumsliga samband och alternativa framtider möjliga att undersöka "
            "tillsammans och synliggör antaganden och kunskapsbehov."
        ),
        "status": "Kompetens och möjligt bidrag",
    },
    {
        "name": "Kia",
        "role": "Kommunal planarkitekt · Malung-Sälen",
        "contribution": (
            "Fysisk planering, lokal förankring och kunskap om kommunens planeringsprocesser. "
            "Kopplar idéer till aktuella planeringsfrågor och hjälper till att identifiera "
            "berörda aktörer, rådighet och möjliga vägar till genomförande."
        ),
        "status": "Kompetens och möjligt bidrag",
    },
    {
        "name": "Alexander",
        "role": "Arkitekt och samhällsplanerare",
        "contribution": (
            "Utvecklar rumsliga alternativ och gestaltar samband mellan bebyggelse, "
            "landskap och vardagsliv. Gör det möjligt att diskutera hur olika strukturer "
            "skapar platskvaliteter och påverkar människors möjligheter."
        ),
        "status": "Kompetens och möjligt bidrag",
    },
    {
        "name": "Christina",
        "role": "Kommunikatör",
        "contribution": (
            "Kommunikation, begriplighet och dialog genom hela processen. Hjälper till "
            "att formulera frågor, fånga olika erfarenheter och dokumentera gemensamt "
            "lärande samt varför förslag förändras."
        ),
        "status": "Kompetens och möjligt bidrag",
    },
    {
        "name": "Daniel",
        "role": "Statsvetare och konstvetare",
        "contribution": (
            "Om Daniel medverkar kan han tillföra perspektiv på inflytande, representation "
            "och hur förändringar "
            "får legitimitet. Bidrar även till frågor om kultur, platsens identitet och "
            "hur olika grupper uppfattar samma miljö."
        ),
        "status": "Möjligt bidrag om han medverkar",
    },
]


CONSORTIUM_STRENGTH = (
    "Konsortiet förenar platsförståelse, geografisk analys, fysisk planering, gestaltning "
    "och dialog. Tillsammans kan vi undersöka hur en plats fungerar, utveckla möjliga "
    "förändringar och göra konsekvenserna begripliga för dem som berörs och kan agera."
)

COLLABORATION_OPPORTUNITY = (
    "En möjlig roll är att tillsammans med Trivector utveckla, genomföra och pröva ett "
    "samverkansbaserat arbetssätt nära kopplat till planeringsmodellen. Berättelser om "
    "vardagsliv kan konkretiseras i kartor och rumsliga alternativ, diskuteras med "
    "berörda aktörer och bearbetas genom gemensamt lärande. Detta är en "
    "samarbetsmöjlighet; uppdrag, ansvar och resurser behöver förankras tillsammans."
)


SOURCE_NOTES = [
    "Beskrivning av Omställningslabb Sälenfjällen (Formas/ShiftSweden)",
    "Minnesanteckningar från möte om gemensamt projekt i Sälen, 1 juli 2026",
    "Formas sammanställning av beviljade geografiska innovationsprojekt, 28 april 2026",
]

SOURCE_LINKS = [
    {
        "label": "Beskrivning av Omställningslabb Sälenfjällen",
        "url": PROJECT_DESCRIPTION_URL,
    },
    {
        "label": "Formas: beviljade projekt i geografiska omställningslabb",
        "url": FUNDED_PROJECTS_URL,
    },
    {
        "label": "Malung-Sälens kommun: pågående planering",
        "url": "https://malung-salen.se/bygga-bo-och-miljo/bygg-och-plan/kommunens-planarbete/detaljplanering/pagaende-planering",
    },
]


def place_by_id(place_id: str) -> dict[str, Any]:
    return next(place for place in PLACES if place["id"] == place_id)


def place_name_map() -> dict[str, str]:
    return {place["id"]: place["name"] for place in PLACES}
