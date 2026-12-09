#!/usr/bin/env python3
"""ThanksBot: total users, DAU for 14 days, WAU for 7 days.

Source: snapshot of /srv/thanks-bot/data/gratitude.sqlite (sqlite backup API).
Activity definitions (the DB has no per-message log):
  strict = user has a row in `entries` for that date (DATE(entries.created_at));
           this is the same definition the bot itself uses in get_active_users_yesterday().
  broad  = strict  OR  user sent a gratitude to someone (pending_gratitudes.from_user_id, created_at)
                   OR  user registered that day (users.created_at = first /start).
Dates are taken as stored (server clock; UTC on assistant-hel since 04.10.2026).
Usage: python3 build.py [snapshot.sqlite] [as_of=YYYY-MM-DD]
"""
import json, sqlite3, statistics, sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
DB = sys.argv[1] if len(sys.argv) > 1 else str(HERE / "data/gratitude-2026-10-10.sqlite")
AS_OF = date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else date(2026, 10, 10)
LAST = AS_OF - timedelta(days=1)                      # last complete day
DAU_DAYS = [LAST - timedelta(days=i) for i in range(13, -1, -1)]   # 14 days ending LAST
WAU_FROM, WAU_TO = LAST - timedelta(days=6), LAST     # 7 days ending LAST

c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
q = lambda sql, *a: c.execute(sql, a).fetchall()

print(f"DB: {DB}  as_of={AS_OF}  last complete day={LAST}")
total_users = q("SELECT COUNT(*) FROM users")[0][0]
total_entries = q("SELECT COUNT(*) FROM entries")[0][0]
total_pending = q("SELECT COUNT(*) FROM pending_gratitudes")[0][0]
print(f"rows: users={total_users} entries={total_entries} pending_gratitudes={total_pending}")
print("entries created_at range:", q("SELECT MIN(created_at), MAX(created_at) FROM entries")[0])
print("users   created_at range:", q("SELECT MIN(created_at), MAX(created_at) FROM users")[0])
print("users with >=1 entry ever:", q("SELECT COUNT(DISTINCT user_id) FROM entries")[0][0])

# hour-of-day of entries, to sanity-check the clock the timestamps are in
print("\nentries by hour (stored clock), last 30 days vs before 2026-10-04:")
for label, where in (("since 2026-10-04", "created_at >= '2026-10-04'"),
                     ("2026-09-04..2026-10-03", "created_at >= '2026-09-04' AND created_at < '2026-10-04'")):
    hrs = Counter(int(r[0]) for r in q(f"SELECT strftime('%H', created_at) FROM entries WHERE {where}"))
    top = sorted(hrs.items(), key=lambda x: -x[1])[:5]
    print(f"  {label}: n={sum(hrs.values())} top hours={top}")

def users_on(day, broad):
    d = day.isoformat()
    s = set(r[0] for r in q("SELECT DISTINCT user_id FROM entries WHERE DATE(created_at)=?", d))
    if broad:
        s |= set(r[0] for r in q("SELECT DISTINCT from_user_id FROM pending_gratitudes WHERE DATE(created_at)=?", d))
        s |= set(r[0] for r in q("SELECT user_id FROM users WHERE DATE(created_at)=?", d))
    return s

def users_between(a, b, broad):
    a, b = a.isoformat(), b.isoformat()
    s = set(r[0] for r in q("SELECT DISTINCT user_id FROM entries WHERE DATE(created_at) BETWEEN ? AND ?", a, b))
    if broad:
        s |= set(r[0] for r in q("SELECT DISTINCT from_user_id FROM pending_gratitudes WHERE DATE(created_at) BETWEEN ? AND ?", a, b))
        s |= set(r[0] for r in q("SELECT user_id FROM users WHERE DATE(created_at) BETWEEN ? AND ?", a, b))
    return s

# journal: incoming Telegram updates per day (any message/callback, no user id) - context only
journal = Counter()
jp = HERE / "data/journal-updates-2026-10-10.txt"
if jp.exists():
    mon = {"Sep": 9, "Oct": 10}
    for line in jp.read_text().splitlines():
        m, d = line.split()
        journal[date(2026, mon[m], int(d)).isoformat()] += 1

print(f"\nDAU by day ({DAU_DAYS[0]}..{DAU_DAYS[-1]}):")
print("date        strict broad entries_rows new_users sent_to_others journal_updates")
dau_strict, dau_broad, rows = [], [], []
for d in DAU_DAYS:
    s, b = users_on(d, False), users_on(d, True)
    er = q("SELECT COUNT(*) FROM entries WHERE DATE(created_at)=?", d.isoformat())[0][0]
    nu = q("SELECT COUNT(*) FROM users WHERE DATE(created_at)=?", d.isoformat())[0][0]
    pg = q("SELECT COUNT(*) FROM pending_gratitudes WHERE DATE(created_at)=?", d.isoformat())[0][0]
    ju = journal.get(d.isoformat(), "-" if d < date(2026, 10, 4) else 0)
    print(f"{d}  {len(s):6d} {len(b):5d} {er:12d} {nu:9d} {pg:14d} {str(ju):>15}")
    dau_strict.append(len(s)); dau_broad.append(len(b))
    rows.append({"date": d.isoformat(), "dau_strict": len(s), "dau_broad": len(b),
                 "entries_rows": er, "new_users": nu, "sent_to_others": pg,
                 "journal_updates": None if ju == "-" else ju})

today_s, today_b = users_on(AS_OF, False), users_on(AS_OF, True)
print(f"{AS_OF} (today, incomplete, not in averages): strict={len(today_s)} broad={len(today_b)}")

wau_s, wau_b = users_between(WAU_FROM, WAU_TO, False), users_between(WAU_FROM, WAU_TO, True)
mau_s = users_between(LAST - timedelta(days=29), LAST, False)

summary = {
    "as_of": AS_OF.isoformat(), "db_snapshot": Path(DB).name,
    "total_users": total_users, "total_entries": total_entries,
    "users_with_any_entry_ever": q("SELECT COUNT(DISTINCT user_id) FROM entries")[0][0],
    "dau_window": [DAU_DAYS[0].isoformat(), DAU_DAYS[-1].isoformat()],
    "dau_strict_mean": round(statistics.mean(dau_strict), 2),
    "dau_strict_median": statistics.median(dau_strict),
    "dau_broad_mean": round(statistics.mean(dau_broad), 2),
    "dau_broad_median": statistics.median(dau_broad),
    "wau_window": [WAU_FROM.isoformat(), WAU_TO.isoformat()],
    "wau_strict": len(wau_s), "wau_broad": len(wau_b),
    "wau_strict_user_ids": sorted(wau_s), "wau_broad_user_ids": sorted(wau_b),
    "mau30_strict": len(mau_s),
    "days": rows,
}
print("\nSUMMARY")
for k in ("total_users", "users_with_any_entry_ever", "dau_strict_mean", "dau_strict_median",
          "dau_broad_mean", "dau_broad_median", "wau_strict", "wau_broad", "mau30_strict"):
    print(f"  {k} = {summary[k]}")
(HERE / "result.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1))
print("written result.json")
