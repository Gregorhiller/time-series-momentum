"""
Time Series Momentum – Replikation von Moskowitz, Ooi & Pedersen (2012)

Trendfolge auf Futures: War ein Markt über die letzten 12 Monate positiv,
ist die Strategie im nächsten Monat long, sonst short. Jeder Markt wird
so gewichtet, dass er rund 40 % Volatilität pro Jahr beisteuert.

Daten: frei verfügbare Futures-Daten aus pysystemtrade (Rob Carver).
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# =====================================================================
# EINSTELLUNGEN
# =====================================================================

BASE = "https://raw.githubusercontent.com/robcarver17/pysystemtrade/master/data/futures"

# Markt -> Rolls pro Jahr (Näherungswerte, für die Rollkosten)
MARKETS = {
    # Aktienindizes
    "SP500": 4, "NASDAQ": 4, "DAX": 4,
    # Anleihen
    "US2": 4, "US10": 4, "US30": 4, "BUND": 4,
    # Rohstoffe
    "GOLD": 6, "SILVER": 5, "COPPER": 5, "CRUDE_W": 12, "GAS_US": 12,
    "CORN": 5, "WHEAT": 5, "SOYBEAN": 7,
    # Währungen
    "EUR": 4, "JPY": 4, "GBP": 4, "AUD": 4,
}

LOOKBACK_MONTHS = 12   # Länge des Trendsignals
TARGET_VOL = 0.40      # Zielvolatilität je Markt (wie im Paper)
VOL_COM = 60           # Center of Mass der EWMA-Volatilität (Tage, wie im Paper)
COST = 0.0002          # Kosten je gehandeltem Nominalwert: 2 Basispunkte
PUBLICATION = "2012-01-01"

PLOT_DIR = Path("plots")
SHOW_PLOTS = False     # True: Grafiken zusätzlich in Fenstern anzeigen


# =====================================================================
# DATEN LADEN
# =====================================================================

def load_returns(market):
    """Tägliche Überrenditen eines Marktes.

    Bereinigte Preise (ohne Rollsprünge) können in der Vergangenheit
    negativ sein. Deshalb: Preisänderung des bereinigten Preises geteilt
    durch den echten Preis des gehandelten Kontrakts am Vortag.
    """
    adj = pd.read_csv(f"{BASE}/adjusted_prices_csv/{market}.csv",
                      index_col=0, parse_dates=True)["price"]
    raw = pd.read_csv(f"{BASE}/multiple_prices_csv/{market}.csv",
                      index_col=0, parse_dates=True)["PRICE"]
    adj = adj.resample("B").last().ffill()
    raw = raw.resample("B").last().ffill()
    return adj.diff() / raw.shift(1)


# =====================================================================
# TRENDSIGNAL
# =====================================================================

def trend_signal(daily):
    """+1 (long), wenn die Rendite der letzten 12 Monate positiv war, sonst -1."""
    monthly = daily.resample("ME").sum()
    return np.sign(monthly.rolling(LOOKBACK_MONTHS).sum())


# =====================================================================
# POSITIONSGRÖSSE
# =====================================================================

def vol_weights(daily):
    """Gewicht = Zielvola / geschätzte Jahresvola, gemessen am Monatsende."""
    vol = (daily.ewm(com=VOL_COM).std() * np.sqrt(252)).resample("ME").last()
    return TARGET_VOL / vol


# =====================================================================
# BACKTEST MIT KOSTEN
# =====================================================================

def backtest(daily):
    """Monatliche Portfolio-Renditen brutto und netto."""
    monthly = daily.resample("ME").sum()

    # Signal und Gewicht vom Monatsende erst im NÄCHSTEN Monat handeln
    position = (trend_signal(daily) * vol_weights(daily)).shift(1)
    gross = position * monthly

    # Umschichtungskosten: Positionsänderung zum Vormonat (inkl. Einstieg)
    trade_cost = position.fillna(0).diff().abs() * COST
    # Rollkosten: je Roll alte Position schließen + neue öffnen (2 Trades)
    roll_cost = position.abs() * COST * 2 * pd.Series(MARKETS) / 12

    net = gross - trade_cost - roll_cost
    costs = {"Umschichten": trade_cost.mean(axis=1).mean() * 12,
             "Rollen": roll_cost.mean(axis=1).mean() * 12}
    # Portfolio = Durchschnitt über alle Märkte, die es gerade gibt
    return gross.mean(axis=1), net.mean(axis=1), costs


# =====================================================================
# AUSWERTUNG
# =====================================================================

def stats(p):
    """Rendite, Volatilität und Sharpe Ratio pro Jahr aus Monatsrenditen."""
    r = p.mean() * 12
    v = p.std() * np.sqrt(12)
    return r, v, r / v


def print_period_table(gross, net):
    periods = {
        "Gesamt": (None, None),
        "Bis 2009 (Zeitraum des Papers)": (None, "2009-12-31"),
        "2010-2011": ("2010-01-01", "2011-12-31"),
        "Ab 2012 (nach Veröffentlichung)": (PUBLICATION, None),
    }
    print(f"\n{'Zeitraum':33} {'Brutto':>16} {'Sharpe':>7} {'Netto':>14} {'Sharpe':>7}")
    for name, (start, end) in periods.items():
        b = stats(gross.loc[start:end])
        n = stats(net.loc[start:end])
        print(f"{name:33} {b[0]:15.1%} {b[2]:7.2f} {n[0]:13.1%} {n[2]:7.2f}")


def save_plots(daily, gross, net):
    PLOT_DIR.mkdir(exist_ok=True)

    # 1) Plausibilitäts-Check der Daten: Wertentwicklung je Markt
    ax = (1 + daily).cumprod().plot(logy=True, figsize=(10, 6), legend=False,
                                    title="Wertentwicklung der Märkte (Überrendite, log.)")
    ax.figure.savefig(PLOT_DIR / "maerkte.png", dpi=150, bbox_inches="tight")
    if not SHOW_PLOTS:
        plt.close(ax.figure)

    # 2) Strategie brutto vs. netto
    ax = pd.DataFrame({"Brutto": gross.cumsum(), "Netto": net.cumsum()}).plot(
        figsize=(10, 6), title=f"Time Series Momentum – {len(MARKETS)} Märkte")
    ax.axvline(pd.Timestamp(PUBLICATION), color="red", linestyle="--",
               label="Veröffentlichung 2012")
    ax.set_ylabel("Kumulierte Rendite")
    ax.legend()
    ax.figure.savefig(PLOT_DIR / "strategie.png", dpi=150, bbox_inches="tight")
    if not SHOW_PLOTS:
        plt.close(ax.figure)

    # 3) Rollierende 3-Jahres-Sharpe (netto)
    roll = net.rolling(36)
    ax = (roll.mean() / roll.std() * np.sqrt(12)).plot(
        figsize=(10, 6), title="Rollierende 3-Jahres-Sharpe (netto)")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.axvline(pd.Timestamp(PUBLICATION), color="red", linestyle="--",
               label="Veröffentlichung 2012")
    ax.legend()
    ax.figure.savefig(PLOT_DIR / "rolling_sharpe.png", dpi=150, bbox_inches="tight")
    if not SHOW_PLOTS:
        plt.close(ax.figure)


# =====================================================================
# HAUPTPROGRAMM
# =====================================================================

if __name__ == "__main__":
    print(f"Lade {len(MARKETS)} Märkte ...")
    daily = pd.DataFrame({m: load_returns(m) for m in MARKETS})

    gross, net, costs = backtest(daily)

    print(f"\nKosten ({COST * 1e4:.0f} bp je Trade): "
          f"Umschichten {costs['Umschichten']:.2%} p.a. | Rollen {costs['Rollen']:.2%} p.a.")
    print_period_table(gross, net)

    save_plots(daily, gross, net)
    print(f"\nPlots gespeichert in: {PLOT_DIR.resolve()}")
    if SHOW_PLOTS:
        plt.show()