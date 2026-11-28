"""
charts.py  (Phase 5, Member 2)

Two charts built from the KPI views in the warehouse:
  funnel_chart()      -> how many visits reach each step, from viewing an event to a paid purchase
  attendance_chart()  -> tickets sold vs people who showed up, per event

Both return a Plotly figure, so the dashboard can show them with st.plotly_chart(fig),
and both take the dashboard's filters: region, start_date, end_date ("YYYY-MM-DD").

Run on its own (from the repo root) to save both charts as HTML in reports/:
    python dashboard/charts.py
"""

import sqlite3
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_FILE = PROJECT_ROOT / "data" / "warehouse" / "eventpulse_dw.db"
REPORTS_DIR = PROJECT_ROOT / "reports"

BLUE = "#257de0"     # series 1
ORANGE = "#f47230"   # series 2
TEXT = "#191919"
MUTED = "#666666"
GRID = "#ececec"

FUNNEL_STEPS = [
    ("viewed", "Viewed an event"),
    ("added_to_cart", "Added to cart"),
    ("reached_checkout", "Reached checkout"),
    ("purchased", "Bought (paid)"),
]


def query(sql, params=()):
    with sqlite3.connect(DB_FILE) as conn:
        return pd.read_sql(sql, conn, params=params)


def filters_sql(date_col, region_col, region=None, start_date=None, end_date=None):
    """Build a WHERE clause for the dashboard filters."""
    conditions, params = [], []
    if region and region != "All":
        conditions.append(f"{region_col} = ?")
        params.append(region)
    if start_date:
        conditions.append(f"{date_col} >= ?")
        params.append(str(start_date))
    if end_date:
        conditions.append(f"{date_col} <= ?")
        params.append(str(end_date))
    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    return where, params


def base_layout(fig, title, height):
    fig.update_layout(
        title=dict(text=title, font=dict(size=17, color=TEXT)),
        plot_bgcolor="white", paper_bgcolor="white",
        font=dict(family="Helvetica, Arial, sans-serif", color=TEXT, size=13),
        height=height, margin=dict(l=20, r=40, t=80, b=40),
    )
    return fig


# ------------------------------------------------------------------ funnel
def funnel_data(region=None, start_date=None, end_date=None):
    where, params = filters_sql("date", "customer_region", region, start_date, end_date)
    sums = ", ".join(f"COALESCE(SUM({col}), 0) AS {col}" for col, _ in FUNNEL_STEPS)
    row = query(f"SELECT {sums} FROM kpi_conversion_funnel {where}", params).iloc[0]
    return pd.DataFrame({
        "step": [label for _, label in FUNNEL_STEPS],
        "visits": [int(row[col]) for col, _ in FUNNEL_STEPS],
    })


def funnel_chart(region=None, start_date=None, end_date=None):
    data = funnel_data(region, start_date, end_date)
    viewed = data["visits"].iloc[0]
    rate = data["visits"].iloc[-1] / viewed if viewed else 0

    fig = go.Figure(go.Funnel(
        y=data["step"], x=data["visits"],
        marker=dict(color=BLUE),
        texttemplate="%{value:,}<br>%{percentInitial:.0%}",
        textfont=dict(color="white", size=14),
        connector=dict(fillcolor="#e6eef9", line=dict(width=0)),
        hovertemplate="%{y}: %{x:,} visits<br>%{percentInitial:.1%} of visits that viewed<extra></extra>",
    ))
    fig.update_yaxes(tickfont=dict(size=14, color=TEXT))
    return base_layout(fig, f"Conversion funnel: {rate:.1%} of visits that viewed an event ended in a paid purchase", 420)


# ------------------------------------------------------------------ attendance
def attendance_data(region=None, start_date=None, end_date=None, top_n=15):
    where, params = filters_sql("event_date", "region", region, start_date, end_date)
    data = query(f"SELECT * FROM kpi_attendance {where} ORDER BY tickets_sold DESC", params)
    return data.head(top_n)


def attendance_chart(region=None, start_date=None, end_date=None, top_n=15):
    data = attendance_data(region, start_date, end_date, top_n)
    if data.empty:
        return base_layout(go.Figure(), "Attendance: no events match these filters", 300)

    sold, came = data["tickets_sold"].sum(), data["attended"].sum()
    labels = data["title"] + " (" + data["event_date"] + ")"

    fig = go.Figure()
    for column, name, color in [("tickets_sold", "Tickets sold", BLUE), ("attended", "Showed up", ORANGE)]:
        fig.add_trace(go.Bar(
            y=labels, x=data[column], name=name, orientation="h",
            marker=dict(color=color, cornerradius=4),
            text=data[column], textposition="outside", cliponaxis=False,
            textfont=dict(color=TEXT, size=12),
            hovertemplate="%{y}<br>" + name + ": %{x}<extra></extra>",
        ))
    fig.update_layout(
        barmode="group", bargap=0.35, bargroupgap=0.08,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0),
    )
    fig.update_yaxes(autorange="reversed", tickfont=dict(color=TEXT))
    fig.update_xaxes(showgrid=True, gridcolor=GRID, tickfont=dict(color=MUTED),
                     title=dict(text="Tickets", font=dict(color=MUTED)))
    title = (f"Attendance for the top {len(data)} events: {came:,} of {sold:,} ticket holders "
             f"showed up ({1 - came / sold:.1%} no-shows)")
    return base_layout(fig, title, 160 + 38 * len(data))


def main():
    if not DB_FILE.exists():
        raise FileNotFoundError(f"{DB_FILE} not found. Run load.py and create_views.py first.")
    REPORTS_DIR.mkdir(exist_ok=True)
    config = {"toImageButtonOptions": {"format": "png", "scale": 2}}

    funnel = funnel_chart()
    funnel.write_html(REPORTS_DIR / "conversion_funnel.html", include_plotlyjs="cdn", config=config)
    attendance = attendance_chart()
    attendance.write_html(REPORTS_DIR / "attendance_chart.html", include_plotlyjs="cdn", config=config)

    print(funnel_data().to_string(index=False))
    print()
    print(attendance_data().head(5)[["title", "event_date", "tickets_sold", "attended", "no_shows"]].to_string(index=False))
    print("\nSaved reports/conversion_funnel.html and reports/attendance_chart.html")


if __name__ == "__main__":
    main()
