#!/usr/bin/env python3
"""Loud checks for build.py output. Exit 1 on error."""
import json, sqlite3, sys
from pathlib import Path
HERE = Path(__file__).parent
r = json.loads((HERE / "result.json").read_text())
c = sqlite3.connect(f"file:{HERE/'data'/r['db_snapshot']}?mode=ro", uri=True)
errors, warns = [], []

# 1. total users vs independent sources: live DB and the systemd unit description (162 on 02.10)
live = sqlite3.connect("file:/srv/thanks-bot/data/gratitude.sqlite?mode=ro", uri=True).execute("SELECT COUNT(*) FROM users").fetchone()[0]
if live != r["total_users"]: warns.append(f"live users={live} != snapshot {r['total_users']} (bot got new users since snapshot?)")
if not (150 <= r["total_users"] <= 400): errors.append(f"total_users={r['total_users']} far from 162 known on 02.10")
backup = Path.home() / "SecondBrain/_state/gratitude.sqlite"
if backup.exists():
    b = sqlite3.connect(f"file:{backup}?mode=ro", uri=True).execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if abs(b - r["total_users"]) > 5: errors.append(f"nightly backup users={b} vs snapshot {r['total_users']}")
    else: print(f"ok: nightly backup users={b}, snapshot={r['total_users']}")

# 2. structure: 14 days, WAU >= max DAU, WAU <= total, strict <= broad
if len(r["days"]) != 14: errors.append("not 14 days")
if r["wau_strict"] < max(d["dau_strict"] for d in r["days"][-7:]): errors.append("WAU < max DAU in week")
if r["wau_strict"] > r["wau_broad"]: errors.append("strict > broad")
if r["wau_broad"] > r["total_users"]: errors.append("WAU > total users")
for d in r["days"]:
    if d["dau_strict"] > d["dau_broad"]: errors.append(f"{d['date']}: strict>broad")
    if d["dau_strict"] > d["entries_rows"]: errors.append(f"{d['date']}: distinct users > entry rows")
    if d["journal_updates"] is not None and d["dau_broad"] > d["journal_updates"] and d["journal_updates"] >= 0:
        warns.append(f"{d['date']}: active users {d['dau_broad']} > journal updates {d['journal_updates']} (journal may be incomplete)")

# 3. spot-check: recount WAU strict directly, by a different query shape
a, b = r["wau_window"]
direct = c.execute("SELECT COUNT(*) FROM (SELECT user_id FROM entries WHERE created_at >= ? AND created_at < DATE(?, '+1 day') GROUP BY user_id)", (a, b)).fetchone()[0]
if direct != r["wau_strict"]: errors.append(f"WAU recount {direct} != {r['wau_strict']}")
else: print(f"ok: WAU strict recount = {direct}")
# spot-check two days by raw rows
for d in r["days"][-2:]:
    raw = c.execute("SELECT user_id, created_at FROM entries WHERE DATE(created_at)=?", (d["date"],)).fetchall()
    if len(set(u for u, _ in raw)) != d["dau_strict"]: errors.append(f"{d['date']} spot-check mismatch")
    else: print(f"ok: {d['date']} raw rows={len(raw)} distinct users={d['dau_strict']}")
# 4. sanity: all-zero fortnight would be suspicious for a bot with 100+ reminder recipients
if sum(d["dau_strict"] for d in r["days"]) == 0: warns.append("zero activity in 14 days: check clock/date format")
# date format sanity
bad = c.execute("SELECT COUNT(*) FROM entries WHERE created_at NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]*'").fetchone()[0]
if bad: errors.append(f"{bad} entries with non-ISO created_at")

for w in warns: print("WARN:", w)
for e in errors: print("ERROR:", e)
print("VERIFY:", "FAIL" if errors else "PASS")
sys.exit(1 if errors else 0)
