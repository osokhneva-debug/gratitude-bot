# ThanksBot: users, DAU, WAU (as of 2026-10-10)

Question: total users; DAU per day for 14 days (2026-09-26..2026-10-09) and mean; WAU for 7 days ending 2026-10-09.

Data: `data/gratitude-2026-10-10.sqlite` - snapshot of `/srv/thanks-bot/data/gratitude.sqlite` taken 2026-10-10 13:17 UTC via sqlite backup API. `data/journal-updates-2026-10-10.txt` - incoming Telegram update lines from `journalctl -u gratitude-bot.service` since 2026-10-04 (no user id, context only).

Activity = row in `entries` for the user on that date (`DATE(entries.created_at)`, stored in UTC). Broad variant adds `pending_gratitudes.from_user_id` and `users.created_at`. The DB has no per-message log, so "any message" per user is not computable.

Result (result.json): users 163, users with any entry 100, DAU mean 3.79 (median 3.5), WAU strict 7, broad 8, 30-day active 14.

Report for Olya: `~/SecondBrain/30-work/_raw/2026-10-10-thanksbot-dau-wau.md`.

Repeat: `python3 build.py <snapshot.sqlite> <as_of YYYY-MM-DD> && python3 verify.py`.
