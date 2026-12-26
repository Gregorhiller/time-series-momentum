# Time Series Momentum – Replikation in Python

Nachbau der Trendfolge-Strategie aus *Time Series Momentum* (Moskowitz, Ooi & Pedersen, 2012) auf 19 Futures-Märkten seit 1975, inklusive Volatilitätsskalierung, Transaktionskosten und einem Test, ob die Strategie nach der Veröffentlichung noch funktioniert.

**Kurzfassung:** Die Strategie erreicht netto eine Sharpe Ratio von 0,75 über den gesamten Zeitraum. Nach der Veröffentlichung 2012 bleibt sie profitabel, aber schwächer (Netto-Sharpe 0,56 statt 0,80 bis 2009).

![Strategie brutto und netto](plots/strategie.png)

## Fragestellung

1. Lässt sich das Kernergebnis des Papers mit frei verfügbaren Daten nachbauen?
2. Was bleibt nach Transaktionskosten übrig?
3. Funktioniert die Strategie nach der Veröffentlichung 2012 noch?

## Daten

Quelle sind die frei verfügbaren Futures-Daten aus [pysystemtrade](https://github.com/robcarver17/pysystemtrade) von Rob Carver. Pro Markt werden zwei Reihen genutzt: bereinigte Preise (Rollsprünge rausgerechnet) und die echten Preise des jeweils gehandelten Kontrakts. Die Daten enden im März 2024.

| Anlageklasse | Märkte |
| --- | --- |
| Aktienindizes | S&P 500, Nasdaq 100, DAX |
| Anleihen | US 2Y, US 10Y, US 30Y, Bund |
| Rohstoffe | Gold, Silber, Kupfer, WTI-Rohöl, Erdgas, Mais, Weizen, Sojabohnen |
| Währungen | EUR, JPY, GBP, AUD |

Die Historie ist je Markt unterschiedlich lang (z. B. Gold ab 1975, S&P 500 ab 1982, Nasdaq ab 1999). Alle Renditen sind Überrenditen über den Geldmarktzins, da Futures-Preise keinen Zins enthalten.

## Methodik

1. **Tagesrenditen:** Preisänderung des bereinigten Preises geteilt durch den echten Preis vom Vortag. Ein einfaches `pct_change()` auf bereinigte Preise wäre falsch, weil diese in der Vergangenheit negativ werden können.
2. **Signal:** Summe der Monatsrenditen der letzten 12 Monate. Positiv → long (+1), negativ → short (−1).
3. **Positionsgröße:** Gewicht = 40 % / geschätzte Jahresvolatilität. Die Volatilität wird wie im Paper exponentiell gewichtet geschätzt (Center of Mass 60 Tage). So trägt jeder Markt ähnlich viel Risiko bei.
4. **Backtest:** Signal und Gewicht vom Monatsende werden erst im Folgemonat gehandelt, um Look-ahead-Bias zu vermeiden. Das Portfolio ist der Durchschnitt über alle zum jeweiligen Zeitpunkt verfügbaren Märkte.
5. **Kosten:** 2 Basispunkte je gehandeltem Nominalwert, angewendet auf Positionsänderungen und auf das Rollen der Kontrakte (zwei Trades je Roll, Rollfrequenz je Markt angenähert).

## Ergebnisse

### Gesamt und nach Zeiträumen

| Zeitraum | Rendite p. a. brutto | Sharpe brutto | Rendite p. a. netto | Sharpe netto |
| --- | --- | --- | --- | --- |
| Gesamt | 17,0 % | 0,80 | 16,0 % | 0,75 |
| Bis 2009 (Zeitraum des Papers) | 19,2 % | 0,84 | 18,4 % | 0,80 |
| 2010–2011 | 13,2 % | 0,79 | 12,2 % | 0,73 |
| Ab 2012 (nach Veröffentlichung) | 10,6 % | 0,65 | 9,1 % | 0,56 |

Die Volatilität liegt bei rund 21 % p. a. Die absolute Rendite hängt an der hohen Zielvolatilität je Markt; aussagekräftiger ist die Sharpe Ratio, die bei einer Skalierung auf niedrigere Volatilität gleich bleibt.

### Transaktionskosten

Bei 2 bp kosten Umschichtungen 0,19 % und das Rollen 0,72 % pro Jahr. Rund 80 % der Kosten entstehen also beim Rollen, nicht beim Handeln des Signals. Weil die Strategie nur monatlich handelt, ist sie robust gegenüber Kosten: In einem Test mit 5 Märkten wäre der Ertrag erst bei etwa 45 bp je Trade aufgezehrt.

### Nach der Veröffentlichung

![Rollierende 3-Jahres-Sharpe](plots/rolling_sharpe.png)

Die rollierende 3-Jahres-Sharpe lag vor 2012 meist zwischen 0,5 und 2,0. Danach folgte eine lange Schwächephase mit einem Tief um 2019, bevor die starken Trends im Inflationsjahr 2022 die Strategie wieder deutlich ins Plus brachten.

**Einordnung:** Mit gut 12 Jahren Daten ist die Sharpe Ratio ab 2012 auf etwa ±0,3 unsicher. Der Rückgang passt zur Beobachtung, dass Anomalien nach ihrer Veröffentlichung oft schwächer werden, ist allein aber kein statistisch sicherer Beleg.

## Grenzen

- **Korrelierte Märkte:** Märkte einer Anlageklasse laufen oft gemeinsam (2023/24 waren z. B. alle vier Anleihemärkte short). Die 19 Märkte entsprechen daher deutlich weniger unabhängigen Wetten, was die Volatilität hoch hält. Das Paper nutzt 58 Märkte.
- **Frühe Jahre:** Bis 1982 enthält das Portfolio nur wenige Märkte, die Ergebnisse dieser Phase sind entsprechend schwankend.
- **Vereinfachte Rollkosten:** In der Praxis wird über Calendar Spreads gerollt, was günstiger ist als zwei Einzeltrades. Die Kosten sind daher eher überschätzt.
- **Nicht berücksichtigt:** Verwaltungsgebühren, Slippage bei großen Orders, Zinsen auf Margin.

## Mögliche Erweiterungen

- Risiko zuerst gleichmäßig auf Anlageklassen verteilen, dann auf die Märkte
- Abgleich mit den [Originaldaten des Papers bei AQR](https://www.aqr.com/Insights/Datasets/Time-Series-Momentum-Original-Paper-Data)
- Weitere Lookback-Perioden (z. B. 1, 3, 6 Monate) testen

## Ausführen

```bash
pip install -r requirements.txt
python tsmom.py
```

Das Skript lädt die Daten direkt von GitHub, gibt die Kennzahlen im Terminal aus und speichert die Grafiken im Ordner `plots`.

## Quelle

Moskowitz, T. J., Ooi, Y. H. & Pedersen, L. H. (2012). Time Series Momentum. *Journal of Financial Economics*, 104(2), 228–250.
