# Datenqualität

Regeln, die bei der Transformation Bronze → Silver angewendet werden:

| Regel | entfernt | Grund |
|-------|----------|-------|
| Fuel != 'Gazole' | 59.887 Zeilen | Nur Diesel relevant |
| Koordinaten fehlen (lat oder lon = NULL) | 0 Zeilen | Alle Stationen haben Koordinaten |
| Preis < 1.00 oder > 3.50 € | 0 Zeilen | Keine Ausreißer gefunden |
| Außerhalb 30km Radius um Kehl | 8.693 Zeilen | Außerhalb Untersuchungsgebiet |

## Weitere Befunde

- Nur 148 von 233 Stationen führen Diesel (Gazole)
- Mindestpreis 1,200 € ist verdächtig niedrig; der Plausibilitätsfilter (1,00–3,50 €) fängt ihn nicht ab


## Gold-Schicht

- Stundenraster: 616.145 Zeilen (Station × Stunde), Preis per ASOF JOIN fortgeschrieben
- 1 Station fällt im Stundenraster weg (nur 1 Meldung → kein gültiger Preis zur vollen Stunde)
- Regel: Stationen mit < 50 Meldungen (≈ 1 pro Woche) werden aus dem Ranking ausgeschlossen,
  da ihr fortgeschriebener Preis vom Markt abweicht → 7 Stationen entfernt, 79 verbleiben
- Beispiel: 67170012 hatte nur 8 Meldungen in 1.009 Stunden und erschien fälschlich als günstigste Station (−12,09 ct)
- Ergebnisse:
  - KPI-Marktpreis (zeitgewichtet): 2,118 € (naiv: 2,105 €)
  - H1 (Tageszeit-Spanne ≥ 3 ct/l): WIDERLEGT, Spanne nur 0,68 ct/l
  - Break-even (günstigste vs. Median ≥ 3,1 ct/l): ERREICHT, 10,28 ct/l
  - Robust: ohne Filter 10,83 ct/l, gleiche Schlussfolgerung