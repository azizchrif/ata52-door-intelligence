"""Build the README figures from the door_reports table in PostgreSQL."""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.dates import DateFormatter
from matplotlib.ticker import StrMethodFormatter
from sqlalchemy import create_engine

DB_URL = "postgresql+psycopg2://ata52:ata52@localhost:5432/ata52"
FIG_DIR = Path("docs/figures")

# Colors (light mode, static image)
BLUE = "#257de0"      # series 1
ORANGE = "#f47230"    # series 2
INK = "#191919"       # primary text
INK_2 = "#666666"     # secondary text
GRID = "#e6e6e6"

AD_DATE = pd.Timestamp("2025-07-02")   # FAA AD 2025-08-01 effective date

JASC_NAMES = {
    "5210": "5210 Passenger/crew doors",
    "5220": "5220 Emergency exits",
    "5230": "5230 Cargo doors",
    "5240": "5240 Service doors",
    "5250": "5250 Fixed interior doors",
    "5270": "5270 Door warning",
}


def style(ax, title: str, subtitle: str, value_axis: str = "y") -> None:
    """Shared look: left-aligned title, light grid on the value axis, no box."""
    ax.set_title(title, loc="left", fontsize=13, color=INK, pad=24, fontweight="bold")
    ax.text(0, 1.02, subtitle, transform=ax.transAxes, fontsize=9.5, color=INK_2)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(INK_2)
    ax.tick_params(colors=INK_2, labelsize=9, length=0)
    ax.grid(axis=value_axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    value = ax.yaxis if value_axis == "y" else ax.xaxis
    value.set_major_formatter(StrMethodFormatter("{x:,.0f}"))   # 8000 -> 8,000


def plot_yearly(yearly: pd.DataFrame, out: Path) -> None:
    """Bar chart: door reports per year, with their share of all SDRs."""
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    bars = ax.bar(yearly["year"].astype(str), yearly["door_reports"], color=BLUE, width=0.55)
    for bar, n, share in zip(bars, yearly["door_reports"], yearly["door_share"]):
        ax.text(bar.get_x() + bar.get_width() / 2, n + 80, f"{n:,}\n{share:.1%} of all SDRs",
                ha="center", va="bottom", fontsize=8.5, color=INK_2)
    ax.set_ylim(0, yearly["door_reports"].max() * 1.25)
    style(ax, "Door reports (ATA 52) per year", "FAA Service Difficulty Reports, 2021-2025")
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def plot_exits(quarterly: pd.DataFrame, out: Path) -> None:
    """Line chart: emergency-exit reports per quarter, A321-231 vs A321neo."""
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    series = [("a321_231", "A321-231 (ceo)", BLUE), ("a321neo", "A321neo", ORANGE)]
    for col, label, color in series:
        ax.plot(quarterly["quarter"], quarterly[col], color=color, linewidth=2,
                marker="o", markersize=5)
        last = quarterly.iloc[-1]
        ax.annotate(label, (last["quarter"], last[col]), xytext=(8, 0),
                    textcoords="offset points", va="center", fontsize=9, color=INK)

    ax.axvline(AD_DATE, color=INK_2, linewidth=1, linestyle="--")
    ax.text(AD_DATE, ax.get_ylim()[1] * 0.97, "  FAA AD 2025-08-01\n  effective (A321neo)",
            fontsize=8.5, color=INK_2, va="top")

    ax.xaxis.set_major_formatter(DateFormatter("%b %Y"))
    ax.set_xlim(quarterly["quarter"].min() - pd.Timedelta(days=30),
                quarterly["quarter"].max() + pd.Timedelta(days=150))
    style(ax, "Emergency-exit reports (JASC 5220) on the A321",
          "Reports per quarter, plotted at the start of each quarter")
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def plot_subcodes(subcodes: pd.DataFrame, out: Path) -> None:
    """Horizontal bars: door reports by JASC sub-code, 2021-2025."""
    data = subcodes.sort_values("n")
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    ax.barh(data["label"], data["n"], color=BLUE, height=0.55)
    for y, n in enumerate(data["n"]):
        ax.text(n + data["n"].max() * 0.015, y, f"{n:,}", va="center", fontsize=8.5, color=INK_2)
    ax.set_xlim(0, data["n"].max() * 1.12)
    style(ax, "Door reports by sub-system", "JASC code, FAA SDRs 2021-2025", value_axis="x")
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def main() -> None:
    engine = create_engine(DB_URL)

    yearly = pd.read_sql("""
        SELECT year, COUNT(*) AS door_reports
        FROM door_reports
        GROUP BY year
        ORDER BY year
    """, engine)
    # Share of all SDRs: yearly totals from load_sdr.py (the DB only holds door reports)
    all_reports = {2021: 64633, 2022: 62612, 2023: 62691, 2024: 66080, 2025: 67652}
    yearly["door_share"] = yearly["door_reports"] / yearly["year"].map(all_reports)

    # %% = a literal % for the driver (a single % is read as a parameter marker)
    quarterly = pd.read_sql("""
        SELECT date_trunc('quarter', difficulty_date)::date AS quarter,
               COUNT(*) FILTER (WHERE aircraft_model LIKE 'A321%%NX') AS a321neo,
               COUNT(*) FILTER (WHERE aircraft_model = 'A321231')   AS a321_231
        FROM door_reports
        WHERE jasc_code = '5220' AND year >= 2024
        GROUP BY 1
        ORDER BY 1
    """, engine, parse_dates=["quarter"])

    subcodes = pd.read_sql("""
        SELECT jasc_code, COUNT(*) AS n
        FROM door_reports
        GROUP BY jasc_code
    """, engine)
    subcodes = subcodes[subcodes["jasc_code"].isin(JASC_NAMES)].copy()
    subcodes["label"] = subcodes["jasc_code"].map(JASC_NAMES)

    FIG_DIR.mkdir(parents=True, exist_ok=True)
    plot_yearly(yearly, FIG_DIR / "door_reports_per_year.png")
    plot_exits(quarterly, FIG_DIR / "a321_emergency_exits.png")
    plot_subcodes(subcodes, FIG_DIR / "door_subcodes.png")
    print(f"Saved 3 figures to {FIG_DIR}")


if __name__ == "__main__":
    main()