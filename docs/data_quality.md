# Datenqualität

Regeln, die bei der Transformation Bronze → Silver angewendet werden:

| Regel | entfernt | Grund |
|-------|----------|-------|
| Fuel != 'Gazole' | 59.887 Zeilen | Nur Diesel relevant |
| Koordinaten fehlen (lat oder lon = NULL) | 0 Stationen | Alle Stationen haben Koordinaten |
| Preis < 1.00 oder > 3.50 € | 0 Zeilen | Keine Ausreißer gefunden |
| Außerhalb 30km Radius um Kehl | 8.693 Zeilen | Außerhalb Untersuchungsgebiet |

## Weitere Befunde

- Nur 148 von 233 Stationen führen Diesel (Gazole)
- Mindestpreis 1,200 € ist verdächtig niedrig; der Plausibilitätsfilter (1,00–3,50 €) fängt ihn nicht ab