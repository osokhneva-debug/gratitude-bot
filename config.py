import os
from dotenv import load_dotenv

load_dotenv()

# Токен бота от @BotFather
BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не установлен! Добавь его в переменные окружения.")

# Файл SQLite (с 04.10.2026; Supabase удалена 09.10.2026)
GRATITUDE_DB = os.path.expanduser(os.getenv("GRATITUDE_DB", "~/state/gratitude.sqlite"))

# ID администраторов (могут смотреть статистику)
ADMIN_IDS = [int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()]
