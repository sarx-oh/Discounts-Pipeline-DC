"""Render the audited aggregate field/feature catalogue without reading private data."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
x=json.loads((HERE/'variable_catalogue.json').read_text())
lines=['# Audited field and feature catalogue','','96 observed source field paths; 57 constructed candidates. Selection uses training-window variability, not full-sample statistics.','','## Source fields','','| Field | Present | Null | Disposition | Reason |','|---|---:|---:|---|---|']
for r in x['raw_fields']:lines.append(f"| `{r['field']}` | {r['present']} | {r['null']} | {r['disposition']} | {r['reason']} |")
lines+=['','## Constructed variables','','| Variable | Kind | Definition |','|---|---|---|']
for r in x['derived_features']:lines.append(f"| `{r['name']}` | {r['kind']} | {r['definition']} |")
(HERE/'VARIABLE_CATALOGUE.md').write_text('\n'.join(lines)+'\n')
