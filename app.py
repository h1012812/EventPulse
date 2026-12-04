
import sqlite3
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dashboard.charts import attendance_chart, funnel_chart

DB_FILE = PROJECT_ROOT / "data" / "warehouse" / "eventpulse_dw.db"

st.set_page_config(
    page_title="EventPulse Dashboard",
    page_icon="📊",
    layout="wide",
)


@st.cache_data(show_spinner=False)
def query_df(sql: str, params: tuple = ()) -> pd.DataFrame:
    with sqlite3.connect(DB_FILE) as conn:
        return pd.read_sql(sql, conn, params=params)


@st.cache_data(show_spinner=False)
def get_filter_bounds():
    regions_df = query_df(
        """
        SELECT DISTINCT region FROM kpi_revenue_by_region
        WHERE region IS NOT NULL
        UNION
        SELECT DISTINCT region FROM kpi_attendance
        WHERE region IS NOT NULL
        UNION
        SELECT DISTINCT customer_region AS region
        FROM kpi_conversion_funnel
        WHERE customer_region IS NOT NULL
        ORDER BY region
        """
    )

    regions = ["All"] + regions_df["region"].dropna().astype(str).tolist()

    dates_df = query_df(
        """
        SELECT MIN(d) AS min_date, MAX(d) AS max_date
        FROM (
            SELECT date AS d FROM kpi_revenue_by_region
            UNION ALL
            SELECT event_date AS d FROM kpi_attendance
            UNION ALL
            SELECT date AS d FROM kpi_conversion_funnel
        )
        WHERE d IS NOT NULL
        """
    )

    min_d = pd.to_datetime(dates_df["min_date"].iloc[0]).date()
    max_d = pd.to_datetime(dates_df["max_date"].iloc[0]).date()

    return regions, min_d, max_d


def build_where(
    date_col: str,
    region_col: str,
    region: str,
    start_str: str | None,
    end_str: str | None,
):
    clauses, params = [], []

    if region and region != "All":
        clauses.append(f"{region_col} = ?")
        params.append(region)

    if start_str:
        clauses.append(f"{date_col} >= ?")
        params.append(start_str)

    if end_str:
        clauses.append(f"{date_col} <= ?")
        params.append(end_str)

    where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""

    return where_sql, params


def style_dark_chart(fig, height: int = 380, title_size: int = 14):
    fig.update_layout(
        plot_bgcolor="#16181d",
        paper_bgcolor="#16181d",
        font=dict(color="#f0f2f6", size=12),
        title=dict(font=dict(color="#f0f2f6", size=title_size)),
        legend=dict(font=dict(color="#f0f2f6")),
        margin=dict(l=20, r=20, t=65, b=20),
        height=height,
    )

    fig.update_xaxes(
        color="#e6e8ec",
        title_font=dict(color="#f0f2f6"),
        tickfont=dict(color="#e6e8ec"),
        gridcolor="#2b2f3a",
    )

    fig.update_yaxes(
        color="#e6e8ec",
        title_font=dict(color="#f0f2f6"),
        tickfont=dict(color="#e6e8ec"),
        gridcolor="#2b2f3a",
    )

    return fig


def main() -> None:
    st.title("📊 EventPulse Dashboard")
    st.caption(
        "Phase 5 — KPIs, Revenue & Categories, "
        "Conversion Funnel, and Attendance"
    )

    if not DB_FILE.exists():
        st.error(f"Database not found at: {DB_FILE}")
        return

    regions, min_date, max_date = get_filter_bounds()

    # Sidebar filters
    st.sidebar.header("Filters")

    selected_region = st.sidebar.selectbox(
        "Region",
        options=regions,
        index=0,
    )

    date_selection = st.sidebar.date_input(
        "Date range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )

    if isinstance(date_selection, tuple) and len(date_selection) == 2:
        start_date, end_date = date_selection
    elif isinstance(date_selection, tuple) and len(date_selection) == 1:
        start_date = end_date = date_selection[0]
    else:
        start_date = min_date
        end_date = max_date

    start_str = str(start_date) if start_date else None
    end_str = str(end_date) if end_date else None

    filter_region = (
        None if selected_region == "All" else selected_region
    )

    # 1. Revenue data
    rev_where, rev_params = build_where(
        "date",
        "region",
        selected_region,
        start_str,
        end_str,
    )

    rev_df = query_df(
        f"""
        SELECT date, region, tickets_sold, revenue
        FROM kpi_revenue_by_region
        {rev_where}
        ORDER BY date
        """,
        tuple(rev_params),
    )

    # 2. Attendance data
    att_where, att_params = build_where(
        "event_date",
        "region",
        selected_region,
        start_str,
        end_str,
    )

    att_df = query_df(
        f"""
        SELECT
            event_id,
            title,
            category,
            region,
            event_date,
            tickets_sold,
            attended,
            no_shows,
            attendance_rate
        FROM kpi_attendance
        {att_where}
        """,
        tuple(att_params),
    )

    # 3. Top categories data
    cat_where, cat_params = build_where(
        "d.date",
        "e.region",
        selected_region,
        start_str,
        end_str,
    )

    cat_df = query_df(
        f"""
        SELECT
            e.category,
            COUNT(*) AS tickets_sold
        FROM fact_ticket_sales s
        JOIN dim_event e
            ON e.event_key = s.event_key
        JOIN dim_date d
            ON d.date_key = s.date_key
        {cat_where}
        GROUP BY e.category
        ORDER BY tickets_sold DESC
        """,
        tuple(cat_params),
    )

    # 4. Conversion data
    fun_where, fun_params = build_where(
        "date",
        "customer_region",
        selected_region,
        start_str,
        end_str,
    )

    fun_df = query_df(
        f"""
        SELECT
            COALESCE(SUM(viewed), 0) AS viewed,
            COALESCE(SUM(purchased), 0) AS purchased
        FROM kpi_conversion_funnel
        {fun_where}
        """,
        tuple(fun_params),
    )

    # 5. KPI calculations
    total_revenue = (
        float(rev_df["revenue"].sum())
        if not rev_df.empty else 0.0
    )

    tickets_sold = (
        int(rev_df["tickets_sold"].sum())
        if not rev_df.empty else 0
    )

    viewed_visits = (
        int(fun_df["viewed"].iloc[0])
        if not fun_df.empty else 0
    )

    purchased_visits = (
        int(fun_df["purchased"].iloc[0])
        if not fun_df.empty else 0
    )

    conversion_rate = (
        purchased_visits / viewed_visits
        if viewed_visits > 0 else 0.0
    )

    att_tickets = (
        int(att_df["tickets_sold"].sum())
        if not att_df.empty else 0
    )

    no_shows = (
        int(att_df["no_shows"].sum())
        if not att_df.empty else 0
    )

    no_show_rate = (
        no_shows / att_tickets
        if att_tickets > 0 else 0.0
    )

    # 6. KPI Cards
    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Revenue",
        f"{total_revenue:,.2f} SAR",
    )

    col2.metric(
        "Tickets Sold",
        f"{tickets_sold:,}",
    )

    col3.metric(
        "Conversion Rate",
        f"{conversion_rate:.1%}",
    )

    col4.metric(
        "No-Show Rate",
        f"{no_show_rate:.1%}",
    )

    st.divider()

    # 7. Daily Revenue and Top Categories
    left_col, right_col = st.columns(2)

    with left_col:
        st.subheader("Total Daily Revenue")

        if rev_df.empty:
            st.info("No revenue data matches the selected filters.")
        else:
            daily_df = (
                rev_df.groupby("date", as_index=False)["revenue"]
                .sum()
                .sort_values("date")
            )

            fig_daily = px.line(
                daily_df,
                x="date",
                y="revenue",
                labels={
                    "date": "Date",
                    "revenue": "Revenue (SAR)",
                },
            )

            fig_daily.update_traces(
                line=dict(color="#4da3ff", width=2.5)
            )

            style_dark_chart(fig_daily, height=380)

            st.plotly_chart(
                fig_daily,
                use_container_width=True,
                config={"displayModeBar": False},
            )

    with right_col:
        st.subheader("Top-Selling Product Categories")

        if cat_df.empty:
            st.info("No category data matches the selected filters.")
        else:
            fig_cats = px.bar(
                cat_df,
                x="category",
                y="tickets_sold",
                text="tickets_sold",
                labels={
                    "category": "Category",
                    "tickets_sold": "Tickets Sold",
                },
            )

            fig_cats.update_traces(
                marker_color="#4da3ff",
                textposition="outside",
                textfont=dict(color="#f0f2f6", size=12),
                cliponaxis=False,
            )

            style_dark_chart(fig_cats, height=380)

            st.plotly_chart(
                fig_cats,
                use_container_width=True,
                config={"displayModeBar": False},
            )

    st.divider()

    # 8. Conversion Funnel and Attendance
    st.subheader("Conversion Funnel & Attendance")

    m2_left, m2_right = st.columns(2)

    with m2_left:
        fig_funnel = funnel_chart(
            region=filter_region,
            start_date=start_str,
            end_date=end_str,
        )

        style_dark_chart(
            fig_funnel,
            height=440,
            title_size=13,
        )

        st.plotly_chart(
            fig_funnel,
            use_container_width=True,
            config={"displayModeBar": False},
        )

    with m2_right:
        fig_attendance = attendance_chart(
            region=filter_region,
            start_date=start_str,
            end_date=end_str,
        )

        style_dark_chart(
            fig_attendance,
            height=510,
            title_size=11,
        )

        fig_attendance.update_layout(
            margin=dict(l=20, r=25, t=75, b=20)
        )

        st.plotly_chart(
            fig_attendance,
            use_container_width=True,
            config={"displayModeBar": False},
        )


if __name__ == "__main__":
    main()
