
import pandas as pd


def summarize_visits(clickstream):
    """Create one summary row for each customer session."""

    if clickstream.empty:
        return pd.DataFrame()

    data = clickstream.copy()

    data["ts"] = pd.to_datetime(data["ts"], errors="coerce")

    summaries = []

    for (session_id, customer_id), group in data.groupby(
        ["session_id", "customer_id"],
        dropna=False
    ):
        viewed = group.loc[
            group["action"] == "view_event", "event_id"
        ].dropna().unique().tolist()

        cart = group.loc[
            group["action"] == "add_to_cart", "event_id"
        ].dropna().unique().tolist()

        checkout = group.loc[
            group["action"] == "checkout", "event_id"
        ].dropna().unique().tolist()

        summaries.append({
            "session_id": session_id,
            "customer_id": customer_id,
            "viewed_events": viewed,
            "cart_events": cart,
            "checkout_events": checkout,
            "view_count": len(viewed),
            "cart_count": len(cart),
            "checkout_count": len(checkout),
            "total_actions": len(group),
            "visit_start": group["ts"].min(),
            "visit_end": group["ts"].max()
        })

    return pd.DataFrame(summaries)


def summarize_customers(tables):
    """Create a summary of each customer's activity and purchases."""

    customers = tables["customers"].copy()
    orders = tables["orders"].copy()
    items = tables["order_items"].copy()
    clickstream = tables["clickstream"].copy()

    # Count customer visits and activities
    if not clickstream.empty:
        activity = clickstream.groupby("customer_id").agg(
            sessions_count=("session_id", "nunique"),
            views_count=("action", lambda x: (x == "view_event").sum()),
            cart_count=("action", lambda x: (x == "add_to_cart").sum()),
            checkout_count=("action", lambda x: (x == "checkout").sum())
        ).reset_index()
    else:
        activity = pd.DataFrame(
            columns=[
                "customer_id",
                "sessions_count",
                "views_count",
                "cart_count",
                "checkout_count"
            ]
        )

    # Count paid orders for each customer
    paid_orders = orders[
        orders["status"].astype("string").str.lower() == "paid"
    ].copy()

    purchases = paid_orders.groupby("customer_id").agg(
        paid_orders_count=("order_id", "nunique"),
        total_paid_amount=("total_amount", "sum")
    ).reset_index()

    # Find events purchased by each customer
    paid_items = paid_orders[["order_id", "customer_id"]].merge(
        items[["order_id", "event_id"]],
        on="order_id",
        how="inner"
    )

    purchased_events = paid_items.groupby("customer_id")[
        "event_id"
    ].agg(lambda x: x.dropna().unique().tolist()).reset_index()

    purchased_events = purchased_events.rename(
        columns={"event_id": "purchased_events"}
    )

    # Combine customer information
    summary = customers.merge(
        activity,
        on="customer_id",
        how="left"
    )

    summary = summary.merge(
        purchases,
        on="customer_id",
        how="left"
    )

    summary = summary.merge(
        purchased_events,
        on="customer_id",
        how="left"
    )

    count_columns = [
        "sessions_count",
        "views_count",
        "cart_count",
        "checkout_count",
        "paid_orders_count"
    ]

    summary[count_columns] = summary[count_columns].fillna(0)

    summary["total_paid_amount"] = (
        summary["total_paid_amount"].fillna(0)
    )

    summary["has_paid_order"] = (
        summary["paid_orders_count"] > 0
    )

    summary["purchased_events"] = summary[
        "purchased_events"
    ].apply(
        lambda x: x if isinstance(x, list) else []
    )

    return summary


def enrich_visits(visits, customers):
    """Add customer purchase information to visit summaries."""

    if visits.empty:
        return visits

    customer_info = customers[
        [
            "customer_id",
            "has_paid_order",
            "purchased_events"
        ]
    ]

    return visits.merge(
        customer_info,
        on="customer_id",
        how="left"
    )


def join_ticket_attendance(tables):
    """Mark every ticket as attended or not attended."""

    items = tables["order_items"].copy()
    checkins = tables["checkins"].copy()

    if checkins.empty:
        items["attended"] = False
        items["scan_count"] = 0
        items["last_scan_ts"] = pd.NaT
        return items

    checkins["is_valid_scan"] = (
        checkins["scan_status"]
        .astype("string")
        .str.lower()
        .eq("valid")
    )

    attendance = checkins.groupby(
        ["ticket_id", "event_id"]
    ).agg(
        attended=("is_valid_scan", "any"),
        scan_count=("scan_id", "nunique"),
        last_scan_ts=("scan_ts", "max")
    ).reset_index()

    tickets = items.merge(
        attendance,
        on=["ticket_id", "event_id"],
        how="left"
    )

    tickets["attended"] = (
        tickets["attended"].fillna(False).astype(bool)
    )

    tickets["scan_count"] = (
        tickets["scan_count"].fillna(0).astype(int)
    )

    return tickets


def enrich_data(tables):
    """Run all enrichment operations."""

    print("\nStarting data enrichment...")

    visits = summarize_visits(tables["clickstream"])

    customers = summarize_customers(tables)

    visits = enrich_visits(visits, customers)

    tickets = join_ticket_attendance(tables)

    # Add customer summaries to orders
    customer_columns = [
        "customer_id",
        "sessions_count",
        "views_count",
        "cart_count",
        "checkout_count",
        "paid_orders_count",
        "total_paid_amount",
        "has_paid_order",
        "purchased_events"
    ]

    enriched_orders = tables["orders"].merge(
        customers[customer_columns],
        on="customer_id",
        how="left"
    )

    print("\nData enrichment completed!")

    print(f"Visit summaries: {len(visits)}")
    print(f"Customer summaries: {len(customers)}")
    print(f"Enriched orders: {len(enriched_orders)}")
    print(f"Ticket attendance records: {len(tickets)}")

    print("\nAttendance summary:")
    print(tickets["attended"].value_counts().to_string())

    return {
        **tables,
        "visit_summary": visits,
        "customer_summary": customers,
        "enriched_orders": enriched_orders,
        "enriched_tickets": tickets
    }


if __name__ == "__main__":
    print("enrich.py is ready.")
