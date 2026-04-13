
from __future__ import annotations

import csv
import io
import json
import os
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from flask import Flask, jsonify, render_template, request, session

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "pool.db"
APP_SECRET = os.environ.get("POOL_APP_SECRET", "dev-secret-change-me")
MOUNTAIN_OFFSET = timezone(timedelta(hours=-6))

app = Flask(__name__)
app.config["SECRET_KEY"] = APP_SECRET

SYNC_LOCK = threading.Lock()

DEFAULT_SETTINGS = {
    "pool_name": "Perry's Master Pool",
    "entry_fee": 25.0,
    "lock_time": "2026-04-08T23:59:00-06:00",
    "admin_password": "mastersadmin",
    "finalized": 0,
    "last_refreshed_at": "",
    "leaderboard_mode": "projected",
    "year_label": "2026 Masters",
    "public_note": "Projected standings refresh every 5 minutes when a live provider is connected.",
}

SEED_PLAYERS = [
    "Ludvig Åberg", "Daniel Berger", "Akshay Bhatia", "Keegan Bradley", "Michael Brennan", "Jacob Bridgeman",
    "Sam Burns", "Angel Cabrera", "Brian Campbell", "Patrick Cantlay", "Wyndham Clark", "Corey Conners",
    "Fred Couples", "Jason Day", "Bryson DeChambeau", "Nicolas Echavarria", "Harris English", "Ethan Fang",
    "Matt Fitzpatrick", "Tommy Fleetwood", "Ryan Fox", "Sergio Garcia", "Ryan Gerard", "Chris Gotterup",
    "Max Greyserman", "Ben Griffin", "Harry Hall", "Brian Harman", "Tyrrell Hatton", "Russell Henley",
    "Jackson Herrington", "Nicolai Højgaard", "Rasmus Højgaard", "Brandon Holtz", "Max Homa", "Viktor Hovland",
    "Mason Howell", "Sungjae Im", "Casey Jarvis", "Dustin Johnson", "Zach Johnson", "Naoyuki Kataoka",
    "John Keefer", "Michael Kim", "Si Woo Kim", "Kurt Kitayama", "Jake Knapp", "Brooks Koepka",
    "Fifa Laopakdee", "Min Woo Lee", "Haotong Li", "Shane Lowry", "Robert MacIntyre", "Hideki Matsuyama",
    "Matt McCarty", "Rory McIlroy", "Tom McKibbin", "Maverick McNealy", "Collin Morikawa", "Rasmus Neergaard-Petersen",
    "Alex Noren", "Andrew Novak", "Jose Maria Olazabal", "Carlos Ortiz", "Marco Penge", "Aldrich Potgieter",
    "Mateo Pulcini", "Jon Rahm", "Aaron Rai", "Patrick Reed", "Kristoffer Reitan", "Davis Riley",
    "Justin Rose", "Xander Schauffele", "Scottie Scheffler", "Charl Schwartzel", "Adam Scott", "Vijay Singh",
    "Cameron Smith", "J.J. Spaun", "Jordan Spieth", "Samuel Stevens", "Sepp Straka", "Nick Taylor",
    "Justin Thomas", "Sami Valimaki", "Bubba Watson", "Mike Weir", "Danny Willett", "Gary Woodland",
    "Cameron Young",
]

# Sample payout rows seeded for local testing. Admin can replace by paste or CSV each year.
SEED_PAYOUTS = [
    (1, 4500000), (2, 2430000), (3, 1530000), (4, 1080000), (5, 900000),
    (6, 810000), (7, 725625), (8, 725625), (9, 630000), (10, 630000),
    (11, 540000), (12, 495000), (13, 450000), (14, 405000), (15, 360000),
    (16, 315000), (17, 288000), (18, 270000), (19, 252000), (20, 234000),
    (21, 216000), (22, 204000), (23, 192000), (24, 180000), (25, 168000),
    (26, 162000), (27, 159000), (28, 156000), (29, 154500), (30, 153000),
    (31, 145000), (32, 138000), (33, 131000), (34, 124000), (35, 117000),
    (36, 110000), (37, 103000), (38, 96000), (39, 90000), (40, 84000),
    (41, 78000), (42, 72000), (43, 69000), (44, 66000), (45, 63000),
    (46, 60000), (47, 58500), (48, 57000), (49, 55500), (50, 54000),
]

SAMPLE_LEADERBOARD = [
    {"player": "Rory McIlroy", "pos": "1", "status": "active", "official_amount": 4500000, "projected_amount": 4500000, "sort_rank": 1},
    {"player": "Scottie Scheffler", "pos": "2", "status": "active", "official_amount": 2430000, "projected_amount": 2430000, "sort_rank": 2},
    {"player": "Tyrrell Hatton", "pos": "T3", "status": "active", "official_amount": 1080000, "projected_amount": 1080000, "sort_rank": 3},
    {"player": "Russell Henley", "pos": "T3", "status": "active", "official_amount": 1080000, "projected_amount": 1080000, "sort_rank": 3},
    {"player": "Justin Rose", "pos": "T3", "status": "active", "official_amount": 1080000, "projected_amount": 1080000, "sort_rank": 3},
    {"player": "Cameron Young", "pos": "T3", "status": "active", "official_amount": 1080000, "projected_amount": 1080000, "sort_rank": 3},
    {"player": "Collin Morikawa", "pos": "T7", "status": "active", "official_amount": 725625, "projected_amount": 725625, "sort_rank": 7},
    {"player": "Sam Burns", "pos": "T7", "status": "active", "official_amount": 725625, "projected_amount": 725625, "sort_rank": 7},
    {"player": "Max Homa", "pos": "T9", "status": "active", "official_amount": 630000, "projected_amount": 630000, "sort_rank": 9},
    {"player": "Xander Schauffele", "pos": "T9", "status": "active", "official_amount": 630000, "projected_amount": 630000, "sort_rank": 9},
    {"player": "Shane Lowry", "pos": "T30", "status": "active", "official_amount": 153000, "projected_amount": 153000, "sort_rank": 30},
    {"player": "Charl Schwartzel", "pos": "54", "status": "active", "official_amount": 52200, "projected_amount": 52200, "sort_rank": 54},
]

SEED_TEAMS = [
    ("Green Jacket Chasers", ["Scottie Scheffler", "Justin Rose", "Shane Lowry", "Max Homa", "Corey Conners"]),
    ("Amen Corner Syndicate", ["Rory McIlroy", "Tyrrell Hatton", "Sam Burns", "Jason Day", "Jordan Spieth"]),
    ("Sunday Charge", ["Cameron Young", "Collin Morikawa", "Russell Henley", "Tommy Fleetwood", "Hideki Matsuyama"]),
    ("Prairie Putters", ["Ludvig Åberg", "Scottie Scheffler", "Xander Schauffele", "Justin Thomas", "Nick Taylor"]),
    ("Augusta Accountants", ["Patrick Cantlay", "Corey Conners", "Rory McIlroy", "Bryson DeChambeau", "Sam Burns"]),
]


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def now_iso() -> str:
    return datetime.now(MOUNTAIN_OFFSET).isoformat(timespec="seconds")


def parse_lock_dt(value: str) -> datetime:
    if not value:
        return datetime.now(MOUNTAIN_OFFSET)
    return datetime.fromisoformat(value)


def init_db(force_reset: bool = False):
    if force_reset and DB_PATH.exists():
        DB_PATH.unlink()
    with get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS players (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS payouts (
                position INTEGER PRIMARY KEY,
                amount REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS teams (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                team_name TEXT NOT NULL,
                submitted_name TEXT NOT NULL,
                golfers_json TEXT NOT NULL,
                signature TEXT NOT NULL UNIQUE,
                submitted_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS leaderboard (
                player TEXT PRIMARY KEY,
                pos TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active',
                projected_amount REAL NOT NULL DEFAULT 0,
                official_amount REAL,
                official_override REAL,
                sort_rank INTEGER NOT NULL DEFAULT 999
            );
            """
        )

        if conn.execute("SELECT COUNT(*) FROM settings").fetchone()[0] == 0:
            for key, value in DEFAULT_SETTINGS.items():
                conn.execute("INSERT INTO settings(key, value) VALUES(?, ?)", (key, str(value)))

        if conn.execute("SELECT COUNT(*) FROM players").fetchone()[0] == 0:
            conn.executemany("INSERT INTO players(name, is_active) VALUES(?, 1)", [(p,) for p in SEED_PLAYERS])

        if conn.execute("SELECT COUNT(*) FROM payouts").fetchone()[0] == 0:
            conn.executemany("INSERT INTO payouts(position, amount) VALUES(?, ?)", SEED_PAYOUTS)

        if conn.execute("SELECT COUNT(*) FROM leaderboard").fetchone()[0] == 0:
            seed_leaderboard(conn)

        if conn.execute("SELECT COUNT(*) FROM teams").fetchone()[0] == 0:
            for team_name, golfers in SEED_TEAMS:
                create_team(conn, team_name, golfers)


def seed_leaderboard(conn: sqlite3.Connection):
    live_names = {row["player"] for row in SAMPLE_LEADERBOARD}
    conn.executemany(
        """INSERT OR REPLACE INTO leaderboard(player, pos, status, projected_amount, official_amount, official_override, sort_rank)
           VALUES(?, ?, ?, ?, ?, NULL, ?)""",
        [(r["player"], r["pos"], r["status"], r["projected_amount"], r["official_amount"], r["sort_rank"]) for r in SAMPLE_LEADERBOARD],
    )
    for player in SEED_PLAYERS:
        if player not in live_names:
            conn.execute(
                """INSERT OR REPLACE INTO leaderboard(player, pos, status, projected_amount, official_amount, official_override, sort_rank)
                   VALUES(?, 'MC', 'missed_cut', 25000, 25000, NULL, 999)""",
                (player,),
            )
    set_setting(conn, "last_refreshed_at", now_iso())


def get_settings(conn) -> Dict[str, str]:
    rows = conn.execute("SELECT key, value FROM settings").fetchall()
    return {row["key"]: row["value"] for row in rows}


def set_setting(conn, key: str, value):
    conn.execute("INSERT INTO settings(key, value) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))


def get_players(conn) -> List[str]:
    rows = conn.execute("SELECT name FROM players WHERE is_active = 1 ORDER BY name COLLATE NOCASE").fetchall()
    return [row["name"] for row in rows]


def get_payout_map(conn) -> Dict[int, float]:
    rows = conn.execute("SELECT position, amount FROM payouts ORDER BY position").fetchall()
    return {int(row["position"]): float(row["amount"]) for row in rows}


def normalize_signature(golfers: List[str]) -> str:
    return "|".join(sorted(golfers, key=lambda s: s.casefold()))


def unique_team_name(conn, desired: str) -> str:
    desired = desired.strip() or "Untitled Team"
    rows = conn.execute("SELECT team_name FROM teams WHERE lower(team_name) = lower(?) OR lower(team_name) LIKE lower(?)", (desired, f"{desired} (%")).fetchall()
    existing = {row["team_name"].lower() for row in rows}
    if desired.lower() not in existing:
        return desired
    counter = 2
    while True:
        candidate = f"{desired} ({counter})"
        if candidate.lower() not in existing:
            return candidate
        counter += 1


def create_team(conn, submitted_name: str, golfers: List[str]) -> sqlite3.Row:
    final_name = unique_team_name(conn, submitted_name)
    signature = normalize_signature(golfers)
    submitted_at = now_iso()
    conn.execute(
        "INSERT INTO teams(team_name, submitted_name, golfers_json, signature, submitted_at) VALUES(?, ?, ?, ?, ?)",
        (final_name, submitted_name.strip() or final_name, json.dumps(golfers), signature, submitted_at),
    )
    return conn.execute("SELECT * FROM teams WHERE id = last_insert_rowid()").fetchone()


def get_teams(conn) -> List[Dict]:
    rows = conn.execute("SELECT * FROM teams ORDER BY submitted_at ASC, id ASC").fetchall()
    return [
        {
            "id": row["id"],
            "team_name": row["team_name"],
            "submitted_name": row["submitted_name"],
            "golfers": json.loads(row["golfers_json"]),
            "signature": row["signature"],
            "submitted_at": row["submitted_at"],
        }
        for row in rows
    ]


def get_leaderboard(conn) -> List[Dict]:
    rows = conn.execute(
        "SELECT player, pos, status, projected_amount, official_amount, official_override, sort_rank FROM leaderboard ORDER BY sort_rank ASC, player COLLATE NOCASE"
    ).fetchall()
    finalized = int(get_settings(conn).get("finalized", "0")) == 1
    out = []
    for row in rows:
        amount = row["official_override"] if row["official_override"] is not None else row["official_amount"]
        if amount is None or not finalized:
            amount = row["projected_amount"]
        out.append(
            {
                "player": row["player"],
                "pos": row["pos"],
                "status": row["status"],
                "projected_amount": float(row["projected_amount"] or 0),
                "official_amount": float(row["official_amount"] or 0) if row["official_amount"] is not None else None,
                "official_override": float(row["official_override"] or 0) if row["official_override"] is not None else None,
                "effective_amount": float(amount or 0),
                "sort_rank": int(row["sort_rank"]),
            }
        )
    return out


def get_leaderboard_amounts(conn) -> Dict[str, float]:
    return {row["player"]: row["effective_amount"] for row in get_leaderboard(conn)}


def compute_team_totals(conn) -> List[Dict]:
    amount_map = get_leaderboard_amounts(conn)
    teams = []
    for team in get_teams(conn):
        golfer_amounts = [{"golfer": g, "amount": float(amount_map.get(g, 0))} for g in team["golfers"]]
        if all(item["amount"] == 0 for item in golfer_amounts):
            golfer_amounts.sort(key=lambda item: item["golfer"].casefold())
        else:
            golfer_amounts.sort(key=lambda item: (-item["amount"], item["golfer"].casefold()))
        total = round(sum(item["amount"] for item in golfer_amounts), 2)
        ordered_golfers = [item["golfer"] for item in golfer_amounts]
        teams.append({**team, "golfers": ordered_golfers, "golfer_amounts": golfer_amounts, "total": total})
    teams.sort(key=lambda t: (-t["total"], t["team_name"].casefold()))
    for idx, team in enumerate(teams, start=1):
        team["rank"] = idx
    return teams


def is_locked(conn) -> bool:
    settings = get_settings(conn)
    return datetime.now(MOUNTAIN_OFFSET) > parse_lock_dt(settings["lock_time"])


def avg_amount_for_positions(payout_map: Dict[int, float], start_pos: int, tie_count: int) -> float:
    slots = [payout_map.get(pos, 25000) for pos in range(start_pos, start_pos + tie_count)]
    return round(sum(slots) / len(slots), 2)


def parse_position_value(pos_text: str) -> Optional[int]:
    if not pos_text:
        return None
    raw = pos_text.strip().upper()
    if raw in {"MC", "WD", "DQ"}:
        return None
    raw = raw.replace("T", "")
    digits = "".join(ch for ch in raw if ch.isdigit())
    return int(digits) if digits else None


def apply_positions_to_projection(conn, rows: List[Dict]):
    payout_map = get_payout_map(conn)
    grouped: Dict[int, List[Dict]] = {}
    specials = []
    for row in rows:
        position = parse_position_value(row["pos"])
        if position is None:
            specials.append(row)
        else:
            grouped.setdefault(position, []).append(row)

    for start_pos, group_rows in grouped.items():
        amount = avg_amount_for_positions(payout_map, start_pos, len(group_rows))
        for row in group_rows:
            row["projected_amount"] = amount
            row["sort_rank"] = start_pos

    for row in specials:
        status = row.get("status", "active")
        row["sort_rank"] = 999
        if status in {"missed_cut", "wd", "dq"} or row["pos"].upper() in {"MC", "WD", "DQ"}:
            row["projected_amount"] = 25000 if row["pos"].upper() == "MC" or status == "missed_cut" else 0
        else:
            row["projected_amount"] = row.get("projected_amount", 0)

    conn.execute("DELETE FROM leaderboard")
    conn.executemany(
        """INSERT INTO leaderboard(player, pos, status, projected_amount, official_amount, official_override, sort_rank)
           VALUES(?, ?, ?, ?, ?, ?, ?)""",
        [(
            row["player"], row["pos"], row.get("status", "active"), float(row.get("projected_amount", 0)),
            float(row.get("official_amount", 0)) if row.get("official_amount") not in (None, "") else None,
            float(row.get("official_override", 0)) if row.get("official_override") not in (None, "") else None,
            int(row.get("sort_rank", 999)),
        ) for row in rows],
    )
    set_setting(conn, "last_refreshed_at", now_iso())


def parse_payout_csv(text: str) -> List[Tuple[int, float]]:
    rows = []
    reader = csv.reader(io.StringIO(text.strip()))
    for record in reader:
        if not record:
            continue
        if len(record) < 2:
            raise ValueError("Each payout row needs position and amount.")
        pos = int(str(record[0]).strip())
        amount = float(str(record[1]).replace("$", "").replace(",", "").strip())
        rows.append((pos, amount))
    return rows


def parse_leaderboard_csv(text: str) -> List[Dict]:
    raw = text.strip()
    if not raw:
        raise ValueError("Leaderboard data is empty.")
    reader = csv.DictReader(io.StringIO(raw))
    required = {"player", "pos"}
    lower_fields = {field.lower(): field for field in (reader.fieldnames or [])}
    if not required.issubset(lower_fields):
        raise ValueError("Leaderboard CSV must include player and pos columns.")
    rows = []
    for record in reader:
        player = (record.get(lower_fields["player"]) or "").strip()
        pos = (record.get(lower_fields["pos"]) or "").strip()
        if not player or not pos:
            continue
        official_amount = None
        if "official_amount" in lower_fields:
            raw_amount = (record.get(lower_fields["official_amount"]) or "").strip()
            if raw_amount:
                official_amount = float(raw_amount.replace("$", "").replace(",", ""))
        status = (record.get(lower_fields.get("status", "")) or "active").strip().lower() if "status" in lower_fields else "active"
        rows.append({"player": player, "pos": pos, "official_amount": official_amount, "status": status})
    if not rows:
        raise ValueError("No valid leaderboard rows found.")
    return rows


def should_auto_sync(conn) -> bool:
    settings = get_settings(conn)
    last = settings.get("last_refreshed_at", "")
    if not os.environ.get("SPORTRADAR_API_KEY"):
        return False
    if not last:
        return True
    try:
        return datetime.now(MOUNTAIN_OFFSET) - datetime.fromisoformat(last) > timedelta(minutes=5)
    except Exception:
        return True


def sync_from_provider(conn, force: bool = False) -> Tuple[bool, str]:
    if not force and not should_auto_sync(conn):
        return False, "No sync needed."
    api_key = os.environ.get("SPORTRADAR_API_KEY")
    if not api_key:
        return False, "Live provider is not configured."
    # Placeholder for real provider integration. We keep the sample data in place until credentials are available.
    # The app is structured so this function can be replaced with a live fetch and normalization step.
    set_setting(conn, "last_refreshed_at", now_iso())
    return True, "Provider ping completed. Replace sync_from_provider with live tournament fetch when key is ready."


def settings_payload(conn) -> Dict:
    settings = get_settings(conn)
    entry_fee = float(settings.get("entry_fee", 0) or 0)
    teams = compute_team_totals(conn)
    return {
        "pool_name": settings.get("pool_name", DEFAULT_SETTINGS["pool_name"]),
        "entry_fee": entry_fee,
        "lock_time": settings.get("lock_time", DEFAULT_SETTINGS["lock_time"]),
        "finalized": int(settings.get("finalized", "0")) == 1,
        "last_refreshed_at": settings.get("last_refreshed_at", ""),
        "leaderboard_mode": settings.get("leaderboard_mode", "projected"),
        "year_label": settings.get("year_label", "2026 Masters"),
        "public_note": settings.get("public_note", DEFAULT_SETTINGS["public_note"]),
        "team_count": len(teams),
        "total_pool": round(entry_fee * len(teams), 2),
        "winner_receives": round(entry_fee * len(teams), 2),
        "locked": is_locked(conn),
    }


@app.before_request
def maybe_auto_sync():
    if request.path.startswith("/api") or request.path == "/":
        with get_db() as conn:
            if should_auto_sync(conn):
                with SYNC_LOCK:
                    sync_from_provider(conn)


@app.route("/")
def home():
    return render_template("index.html")


@app.get("/api/public/bootstrap")
def api_bootstrap():
    with get_db() as conn:
        return jsonify({
            "settings": settings_payload(conn),
            "players": get_players(conn),
            "teams": compute_team_totals(conn),
            "leaderboard": get_leaderboard(conn),
        })


@app.post("/api/public/teams")
def api_create_team():
    payload = request.get_json(force=True)
    submitted_name = (payload.get("team_name") or "").strip()
    golfers = payload.get("golfers") or []
    with get_db() as conn:
        if is_locked(conn):
            return jsonify({"error": "Entries are locked."}), 400
        players = set(get_players(conn))
        if not submitted_name:
            return jsonify({"error": "Team name is required."}), 400
        if len(golfers) != 5:
            return jsonify({"error": "You must select exactly 5 golfers."}), 400
        if len(set(golfers)) != 5:
            return jsonify({"error": "A golfer can only be selected once within a team."}), 400
        if any(g not in players for g in golfers):
            return jsonify({"error": "One or more golfers are not in the current Masters field."}), 400
        signature = normalize_signature(golfers)
        existing = conn.execute("SELECT 1 FROM teams WHERE signature = ?", (signature,)).fetchone()
        if existing:
            return jsonify({"error": "That exact 5-golfer team already exists."}), 400
        team = create_team(conn, submitted_name, golfers)
        return jsonify({"message": f'Team submitted as "{team["team_name"]}".'})


def require_admin() -> Optional[Tuple[Dict, int]]:
    if not session.get("is_admin"):
        return {"error": "Admin login required."}, 401
    return None


@app.post("/api/admin/login")
def api_admin_login():
    payload = request.get_json(force=True)
    password = payload.get("password") or ""
    with get_db() as conn:
        settings = get_settings(conn)
        if password == settings.get("admin_password"):
            session["is_admin"] = True
            return jsonify({"message": "Logged in."})
    return jsonify({"error": "Incorrect password."}), 401


@app.post("/api/admin/logout")
def api_admin_logout():
    session.clear()
    return jsonify({"message": "Logged out."})


@app.get("/api/admin/bootstrap")
def api_admin_bootstrap():
    auth = require_admin()
    if auth:
        return jsonify(auth[0]), auth[1]
    with get_db() as conn:
        return jsonify({
            "settings": settings_payload(conn) | {"admin_password": get_settings(conn).get("admin_password")},
            "players": get_players(conn),
            "payouts": [{"position": pos, "amount": amt} for pos, amt in sorted(get_payout_map(conn).items())],
            "teams": compute_team_totals(conn),
            "leaderboard": get_leaderboard(conn),
        })


@app.put("/api/admin/settings")
def api_save_settings():
    auth = require_admin()
    if auth:
        return jsonify(auth[0]), auth[1]
    payload = request.get_json(force=True)
    with get_db() as conn:
        for key in ["pool_name", "entry_fee", "lock_time", "admin_password", "year_label", "public_note"]:
            if key in payload:
                set_setting(conn, key, payload[key])
        if "finalized" in payload:
            set_setting(conn, "finalized", 1 if payload["finalized"] else 0)
            set_setting(conn, "leaderboard_mode", "official" if payload["finalized"] else "projected")
        return jsonify({"message": "Settings saved."})


@app.put("/api/admin/players")
def api_save_players():
    auth = require_admin()
    if auth:
        return jsonify(auth[0]), auth[1]
    payload = request.get_json(force=True)
    names = payload.get("players") or []
    cleaned = sorted({name.strip() for name in names if name.strip()}, key=lambda s: s.casefold())
    with get_db() as conn:
        conn.execute("DELETE FROM players")
        conn.executemany("INSERT INTO players(name, is_active) VALUES(?, 1)", [(name,) for name in cleaned])
        # Keep leaderboard rows for existing players, add MC rows for new ones.
        existing_rows = {row["player"] for row in conn.execute("SELECT player FROM leaderboard").fetchall()}
        for player in cleaned:
            if player not in existing_rows:
                conn.execute(
                    "INSERT INTO leaderboard(player, pos, status, projected_amount, official_amount, official_override, sort_rank) VALUES(?, 'MC', 'missed_cut', 25000, 25000, NULL, 999)",
                    (player,),
                )
        return jsonify({"message": "Field updated."})


@app.put("/api/admin/payouts")
def api_save_payouts():
    auth = require_admin()
    if auth:
        return jsonify(auth[0]), auth[1]
    payload = request.get_json(force=True)
    text = payload.get("csv_text", "")
    try:
        rows = parse_payout_csv(text)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    with get_db() as conn:
        conn.execute("DELETE FROM payouts")
        conn.executemany("INSERT INTO payouts(position, amount) VALUES(?, ?)", rows)
        leaderboard_rows = get_leaderboard(conn)
        raw_rows = [{"player": r["player"], "pos": r["pos"], "status": r["status"], "official_amount": r["official_amount"], "official_override": r["official_override"]} for r in leaderboard_rows]
        apply_positions_to_projection(conn, raw_rows)
        return jsonify({"message": "Payout table saved and projections recalculated."})


@app.put("/api/admin/leaderboard")
def api_import_leaderboard():
    auth = require_admin()
    if auth:
        return jsonify(auth[0]), auth[1]
    payload = request.get_json(force=True)
    try:
        rows = parse_leaderboard_csv(payload.get("csv_text", ""))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    with get_db() as conn:
        apply_positions_to_projection(conn, rows)
        set_setting(conn, "leaderboard_mode", "projected")
        set_setting(conn, "finalized", 0)
        return jsonify({"message": "Leaderboard imported and projections refreshed."})


@app.post("/api/admin/manual-refresh")
def api_manual_refresh():
    auth = require_admin()
    if auth:
        return jsonify(auth[0]), auth[1]
    with get_db() as conn:
        with SYNC_LOCK:
            ok, message = sync_from_provider(conn, force=True)
        status = 200 if ok else 400
        return jsonify({"message": message}), status


@app.put("/api/admin/overrides")
def api_save_overrides():
    auth = require_admin()
    if auth:
        return jsonify(auth[0]), auth[1]
    payload = request.get_json(force=True)
    overrides = payload.get("overrides") or {}
    with get_db() as conn:
        for player, amount in overrides.items():
            if amount in (None, ""):
                conn.execute("UPDATE leaderboard SET official_override = NULL WHERE player = ?", (player,))
            else:
                conn.execute("UPDATE leaderboard SET official_override = ? WHERE player = ?", (float(amount), player))
        return jsonify({"message": "Overrides saved."})


@app.post("/api/admin/confirm-final")
def api_confirm_final():
    auth = require_admin()
    if auth:
        return jsonify(auth[0]), auth[1]
    with get_db() as conn:
        set_setting(conn, "finalized", 1)
        set_setting(conn, "leaderboard_mode", "official")
        return jsonify({"message": "Final standings are now live."})


@app.delete("/api/admin/teams/<int:team_id>")
def api_delete_team(team_id: int):
    auth = require_admin()
    if auth:
        return jsonify(auth[0]), auth[1]
    with get_db() as conn:
        conn.execute("DELETE FROM teams WHERE id = ?", (team_id,))
        return jsonify({"message": "Team deleted."})


@app.post("/api/admin/reset")
def api_reset():
    auth = require_admin()
    if auth:
        return jsonify(auth[0]), auth[1]
    init_db(force_reset=True)
    return jsonify({"message": "App reset to seeded Phase 2 sample data."})


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5050)
