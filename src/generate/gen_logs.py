"""
gen_logs.py  (Member 2 – Phase 1)

Creates two fake log files for EventPulse:
  data/raw/clickstream.jsonl  -> website clicks, from viewing an event to buying
  data/raw/checkins.jsonl     -> ticket scans at the event gate

It reuses the other members' data so everything joins together later:
  - events.csv        (Member 3) -> real event IDs and start times
  - source_db.sqlite  (Member 1) -> real customers, orders and ticket IDs
If one of those files is missing, it falls back to made-up IDs and warns you.
Run it LAST, after gen_events.py and gen_db.py.

Planned mistakes (Phase 3 cleaning will fix these):
  1. Some clickstream lines say "userId" instead of "customer_id"
  2. Repeated gate scans (exact copies, and re-scans a few seconds later)
  3. A few broken lines in both files (cut off halfway)
  4. Bonus: clicks on events that don't exist (E081–E099)
  5. Bonus: a few check-ins that happen before the ticket was bought

Run from the repo root:
    python src/generate/gen_logs.py
"""

import json
import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
from faker import Faker

# ---------------------------------------------------------------- settings
SEED = 42                      # same seed as the rest of the team
REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = REPO_ROOT / "data" / "raw"

BROWSE_SESSIONS_PER_ORDER = 3  # visits that don't buy, per visit that buys (~25% conversion)
NO_SHOW_RATE = 0.15            # 15% of tickets are never scanned at the gate
USERID_SESSION_RATE = 0.05     # mistake 1: 5% of visits use "userId"
REPEAT_SCAN_RATE = 0.03        # mistake 2: 3% of scans are repeated
BROKEN_LINE_RATE = 0.003       # mistake 3: 0.3% of lines are cut off
FAKE_EVENT_RATE = 0.005        # mistake 4: 0.5% of browse visits click a non-existent event
EARLY_CHECKIN_COUNT = 15       # mistake 5: check-ins before purchase

DEVICES = ["mobile", "desktop", "tablet"]
DEVICE_WEIGHTS = [0.65, 0.28, 0.07]
GATES = ["A", "B", "C", "D"]
PAID_STATUSES = {"paid", "completed", "confirmed"}  # only these orders get scanned

random.seed(SEED)
Faker.seed(SEED)
fake = Faker()


# ---------------------------------------------------------------- helpers
def find_file(name):
    """Look for a teammate's file in data/raw/ first, then data/."""
    for folder in (RAW_DIR, REPO_ROOT / "data"):
        path = folder / name
        if path.exists():
            return path
    return None


def iso(ts):
    return ts.strftime("%Y-%m-%dT%H:%M:%S")


def load_events():
    """Return {event_id: start_datetime} from Member 3's events.csv."""
    path = find_file("events.csv")
    if path is None:
        print("WARNING: events.csv not found -> using made-up events E001–E080")
        base = datetime(2026, 3, 1, 20, 0)
        return {f"E{i:03d}": base + timedelta(days=random.randint(0, 180)) for i in range(1, 81)}

    df = pd.read_csv(path, dtype=str)
    # Member 3's file has "event_date"; the plan called it "start_ts". Accept either.
    date_col = "start_ts" if "start_ts" in df.columns else "event_date"
    starts = pd.to_datetime(df[date_col], errors="coerce")
    events = {}
    for event_id, start in zip(df["event_id"].str.strip(), starts):
        if pd.isna(start):  # unreadable date -> give it a random one
            start = datetime(2026, 3, 1, 20, 0) + timedelta(days=random.randint(0, 180))
        start = start.to_pydatetime()
        if start.hour == 0 and start.minute == 0:  # date only, no time -> doors at 8 pm
            start = start.replace(hour=20)
        events[event_id] = start
    print(f"Loaded {len(events)} events from {path.relative_to(REPO_ROOT)}")
    return events


def load_orders(events):
    """Return a list of tickets: order_id, customer_id, order_ts, status, ticket_id, event_id."""
    path = find_file("source_db.sqlite")
    if path is None:
        print("WARNING: source_db.sqlite not found -> using made-up orders and tickets")
        print("         Run this script again after Member 1's gen_db.py so the IDs match.")
        event_ids = list(events)
        tickets = []
        for n in range(1, 4001):
            event_id = random.choice(event_ids)
            order_ts = events[event_id] - timedelta(days=random.randint(1, 45), minutes=random.randint(0, 1440))
            for k in range(random.choice([1, 1, 1, 2, 2, 3, 4])):
                tickets.append({
                    "order_id": f"ORD{n:06d}",
                    "customer_id": f"C{random.randint(1, 5000):04d}",
                    "order_ts": order_ts,
                    "status": "paid",
                    "ticket_id": f"T{len(tickets) + 1:06d}",
                    "event_id": event_id,
                })
        return tickets

    with sqlite3.connect(path) as con:
        df = pd.read_sql_query(
            """
            SELECT oi.order_id, o.customer_id, o.order_ts, o.status, oi.ticket_id, oi.event_id
            FROM order_items AS oi
            JOIN orders AS o ON o.order_id = oi.order_id
            """,
            con,
        )
    # Member 1 planted repeated orders; keep one copy of each ticket here
    df = df.drop_duplicates(subset=["ticket_id"])
    df["order_ts"] = pd.to_datetime(df["order_ts"], errors="coerce")
    df = df.dropna(subset=["order_ts"])
    df["status"] = df["status"].fillna("").astype(str)
    print(f"Loaded {len(df)} tickets from {df['order_id'].nunique()} orders in {path.relative_to(REPO_ROOT)}")
    return df.to_dict("records")


# ---------------------------------------------------------------- clickstream
def make_session(customer_id, event_ids, start, buys, device, ip):
    """One website visit. Returns a list of click dicts (no IDs yet)."""
    clicks = []
    ts = start
    for event_id in event_ids:
        clicks.append({"customer_id": customer_id, "event_id": event_id, "action": "view_event", "ts": ts})
        ts += timedelta(seconds=random.randint(10, 180))

    target = event_ids[-1]
    if buys:
        steps = ["add_to_cart", "checkout", "purchase"]
    else:  # drop off somewhere in the funnel
        steps = []
        if random.random() < 0.35:
            steps.append("add_to_cart")
            if random.random() < 0.40:
                steps.append("checkout")

    for action in steps:
        clicks.append({"customer_id": customer_id, "event_id": target, "action": action, "ts": ts})
        ts += timedelta(seconds=random.randint(15, 240))

    for c in clicks:
        c["device"] = device
        c["ip_address"] = ip
    return clicks


def build_clickstream(events, tickets):
    event_ids = list(events)
    sessions = []

    # 1) One buying visit per order, ending exactly when the order was placed
    orders = {}
    for t in tickets:
        orders.setdefault(t["order_id"], t)
    for order in orders.values():
        extra_views = random.sample(event_ids, k=random.choice([0, 0, 1, 2]))
        viewed = [e for e in extra_views if e != order["event_id"]] + [order["event_id"]]
        n_steps = len(viewed) + 2
        start = order["order_ts"] - timedelta(minutes=random.randint(2, 6) * n_steps)
        session = make_session(
            order["customer_id"], viewed, start, buys=True,
            device=random.choices(DEVICES, DEVICE_WEIGHTS)[0], ip=fake.ipv4_public(),
        )
        # Slide the whole visit so the "purchase" click lands exactly on the order time.
        # The warehouse links a visit to its order by checking the order time falls inside the visit.
        shift = order["order_ts"] - session[-1]["ts"]
        for click in session:
            click["ts"] += shift
        sessions.append(session)

    # 2) Visits that look around but don't buy
    order_times = [o["order_ts"] for o in orders.values()]
    first, last = min(order_times), max(order_times)
    span = int((last - first).total_seconds()) or 86400
    customers = sorted({o["customer_id"] for o in orders.values()})
    customers += [f"C{i:04d}" for i in range(1, 5001)]  # people who never bought anything

    for _ in range(len(orders) * BROWSE_SESSIONS_PER_ORDER):
        viewed = random.sample(event_ids, k=random.choice([1, 1, 2, 3]))
        if random.random() < FAKE_EVENT_RATE:
            viewed[-1] = f"E{random.randint(81, 99):03d}"  # mistake 4
        sessions.append(make_session(
            random.choice(customers), viewed,
            first + timedelta(seconds=random.randint(0, span)), buys=False,
            device=random.choices(DEVICES, DEVICE_WEIGHTS)[0], ip=fake.ipv4_public(),
        ))

    # Give IDs in time order
    sessions.sort(key=lambda s: s[0]["ts"])
    rows, userid_sessions = [], 0
    for s_num, session in enumerate(sessions, start=1):
        old_app = random.random() < USERID_SESSION_RATE  # mistake 1
        userid_sessions += old_app
        for click in session:
            row = {
                "click_id": None,
                "session_id": f"S{s_num:07d}",
                "customer_id": click["customer_id"],
                "event_id": click["event_id"],
                "action": click["action"],
                "ts": click["ts"],
                "device": click["device"],
                "ip_address": click["ip_address"],
            }
            if old_app:
                row["userId"] = row.pop("customer_id")
            rows.append(row)

    rows.sort(key=lambda r: r["ts"])
    for i, row in enumerate(rows, start=1):
        row["click_id"] = f"K{i:08d}"
        row["ts"] = iso(row["ts"])
    return rows, len(sessions), userid_sessions


# ---------------------------------------------------------------- check-ins
def build_checkins(events, tickets):
    rows = []
    skipped_unpaid = 0
    for t in tickets:
        status = t["status"].strip().lower()
        if status not in PAID_STATUSES:  # pending or cancelled -> no ticket, no scan
            skipped_unpaid += 1
            continue
        start = events.get(t["event_id"])
        if start is None or t["order_ts"] >= start:
            continue  # unknown event, or bought after it started
        if random.random() < NO_SHOW_RATE:
            continue  # no-show

        # Most people arrive 30–60 min early; a few come late
        minutes_early = max(-20, min(150, random.gauss(45, 25)))
        scan_ts = start - timedelta(minutes=minutes_early)
        gate = random.choice(GATES)

        if random.random() < 0.02:  # QR code didn't read the first time
            rows.append({"ticket_id": t["ticket_id"], "event_id": t["event_id"], "gate": gate,
                         "scan_ts": scan_ts, "scan_status": "invalid"})
            scan_ts += timedelta(seconds=random.randint(20, 120))
        rows.append({"ticket_id": t["ticket_id"], "event_id": t["event_id"], "gate": gate,
                     "scan_ts": scan_ts, "scan_status": "valid", "_order_ts": t["order_ts"]})

    # Mistake 5: a few check-ins before the ticket was bought
    valid = [r for r in rows if r["scan_status"] == "valid"]
    for r in random.sample(valid, k=min(EARLY_CHECKIN_COUNT, len(valid))):
        r["scan_ts"] = r["_order_ts"] - timedelta(days=random.randint(1, 5))

    # Mistake 2: repeated scans
    repeats = []
    for r in random.sample(valid, k=int(len(valid) * REPEAT_SCAN_RATE)):
        copy = dict(r)
        if random.random() < 0.5:
            copy["scan_ts"] = r["scan_ts"] + timedelta(seconds=random.randint(2, 30))  # scanned twice
        repeats.append(copy)  # else: exact same record sent twice
    rows += repeats

    rows.sort(key=lambda r: r["scan_ts"])
    for i, r in enumerate(rows, start=1):
        r.pop("_order_ts", None)
        r["scan_ts"] = iso(r["scan_ts"])
        rows[i - 1] = {"scan_id": f"SC{i:07d}", **r}
    return rows, len(repeats), skipped_unpaid


# ---------------------------------------------------------------- writing
def write_jsonl(rows, path):
    """Write one JSON object per line, cutting a few lines in half (mistake 3)."""
    broken = 0
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            line = json.dumps(row, ensure_ascii=False)
            if random.random() < BROKEN_LINE_RATE:
                line = line[: random.randint(5, len(line) - 5)]
                broken += 1
            f.write(line + "\n")
    return broken


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    events = load_events()
    tickets = load_orders(events)

    clicks, n_sessions, userid_sessions = build_clickstream(events, tickets)
    click_path = RAW_DIR / "clickstream.jsonl"
    broken_clicks = write_jsonl(clicks, click_path)

    scans, n_repeats, n_unpaid = build_checkins(events, tickets)
    scan_path = RAW_DIR / "checkins.jsonl"
    broken_scans = write_jsonl(scans, scan_path)

    print()
    print(f"clickstream.jsonl: {len(clicks):,} clicks in {n_sessions:,} visits")
    print(f"  - visits using 'userId' instead of 'customer_id': {userid_sessions:,}")
    print(f"  - broken lines: {broken_clicks}")
    print(f"checkins.jsonl: {len(scans):,} scans")
    print(f"  - repeated scans: {n_repeats:,}")
    print(f"  - check-ins before purchase: {EARLY_CHECKIN_COUNT}")
    print(f"  - broken lines: {broken_scans}")
    print(f"  - tickets not scanned because the order isn't paid (pending/cancelled): {n_unpaid:,}")
    print(f"\nSaved to {click_path.relative_to(REPO_ROOT)} and {scan_path.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
