from __future__ import annotations

from collections.abc import Mapping

from salen_app.catalog import COLLABORATION_OPPORTUNITY, CONSORTIUM_ROLES
from salen_app.workshop_geography import geography_summary


def build_project_card(values: Mapping[str, object]) -> str:
    indicators = values.get("indicators") or []
    data_needs = values.get("data_needs") or []
    indicator_lines = "\n".join(f"- {item}" for item in indicators) or "- Behöver formuleras"
    data_lines = "\n".join(f"- {item}" for item in data_needs) or "- Behöver kartläggas"
    geography_lines = geography_summary(list(values.get("geographic_features") or []))
    role_lines = "\n".join(
        f"- **{role['name']} ({role['role']}):** {role['contribution']}"
        for role in CONSORTIUM_ROLES
    )

    return f"""# Projektkort: {values.get('title') or 'Arbetsnamn saknas'}

## Utgångspunkt

- **Plats:** {values.get('place') or 'Inte vald'}
- **Primär målgrupp:** {values.get('target_group') or 'Inte vald'}
- **Systemutmaning:** {values.get('challenge') or 'Inte vald'}
- **Behovsägare/rådighet:** {values.get('owner') or 'Behöver identifieras'}

## Problemhypotes

{values.get('problem') or 'Behöver formuleras.'}

## Önskad förändring

{values.get('change') or 'Behöver formuleras.'}

## Test eller experiment

{values.get('test') or 'Behöver formuleras.'}

## Geografiska objekt

{geography_lines}

## Tänkbara indikatorer

{indicator_lines}

## Data som behövs

{data_lines}

## Konsortiets preliminära bidrag

{role_lines}

{COLLABORATION_OPPORTUNITY}

Behovsägare, berörda användare och eventuell följeforskning identifieras för det valda fallet.

## Öppna frågor

{values.get('open_questions') or 'Vilket beslut ska projektet påverka? Vem kan genomföra testet?'}

---

Arbetsutkast skapat i Projektverkstad Sälenfjällen. Innehållet är ett diskussionsunderlag, inte en färdig ansökan.
"""
