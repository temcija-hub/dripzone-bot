import asyncio
import json
import logging
import os
import re
import sqlite3
import threading
import time
import urllib.request
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputMediaPhoto,
    KeyboardButton,
    ReplyKeyboardMarkup,
)
from flask import Flask

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
if not BOT_TOKEN:
    raise RuntimeError("Не задан BOT_TOKEN в переменных окружения")

GSHEET_WEBHOOK_URL = os.getenv("GSHEET_WEBHOOK_URL", "").strip()
ADMIN_ID = 2125409043
MENU_VERSION = 5
RESTART_ID = "release_1"

DEFAULT_SOCIAL_LINKS = [
    {"title": "✈️ Telegram", "url": "https://t.me/Dripzonshop"},
    {"title": "🎵 TikTok", "url": "https://www.tiktok.com/@dripzone.streetwe"},
]

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

TEXTS = {
    "uk": {
        "choose_lang": "Оберіть мову / Выберите язык:",
        "lang_saved": "✅ Мову змінено на <b>Українську</b>.",
        "menu_updated": "🔄 Меню оновлено.",
        "restart_notify": "🔄 Ми оновили бота! Натисніть /start або користуйтесь меню — ваш чат і профіль збережено.",
        "welcome": "Вітаємо у <b>DripZone</b>! 🔥\nОбирай стильний одяг та оформлюй замовлення в кілька кліків.",
        "main_menu": "Головне меню DripZone:",
        "btn_catalog": "🛍 Каталог",
        "btn_cart": "🛒 Кошик",
        "btn_profile": "👤 Профіль",
        "btn_how_to_order": "📦 Як замовити?",
        "btn_reviews": "⭐ Відгуки",
        "btn_manager": "📞 З'вязок з менеджером",
        "btn_socials": "🌐 Наші соцмережі",
        "btn_admin": "⚙️ Адмін-панель",
        "socials_title": "🌐 <b>Наші соцмережі та посилання:</b>",
        "socials_empty": "Поки що посилань не додано.",
        "cat_title": "Обери категорію товарів:",
        "cat_pants": "👖 Штани",
        "cat_hoodies": "🧥 Кофти / Худі",
        "cat_puffers": "🧥 Пуханы",
        "cat_sneakers": "👟 Кросівки",
        "cat_tshirts": "👕 Футболки",
        "cat_accessories": "🕶 Аксесуари",
        "cat_header_pants": "👖 Штани в наявності:",
        "cat_header_hoodies": "🧥 Кофти та худі в наявності:",
        "cat_header_puffers": "🧥 Пуханы в наявності:",
        "cat_header_sneakers": "👟 Кросівки в наявності:",
        "cat_header_tshirts": "👕 Футболки в наявності:",
        "cat_header_accessories": "🕶 Аксесуари в наявності:",
        "cat_header_default": "📦 Товари:",
        "btn_back_cats": "⬅️ Назад до категорій",
        "btn_back_catalog": "⬅️ До каталогу",
        "btn_back_home": "⬅️ Головне меню",
        "btn_buy": "🛒 Купити (Додати в кошик)",
        "choose_size": "📏 <b>Оберіть розмір для «{name}»:</b>",
        "size_label": "Розмір",
        "btn_cancel_size": "⬅️ Назад до товару",
        "item_not_found": "Товар не знайдено!",
        "added_to_cart": "✅ Товар «{name}» додано до кошика!",
        "cart_empty": "🛒 Ваш кошик наразі порожній.",
        "cart_header": "🛒 <b>Ваш кошик:</b>\n\n",
        "cart_total": "\n💵 <b>Загальна сума:</b> {total} грн",
        "btn_checkout": "✅ Оформити замовлення",
        "btn_clear_cart": "🗑 Очистити кошик",
        "cart_cleared": "🛒 Ваш кошик очищено.",
        "checkout_empty_alert": "Кошик порожній!",
        "checkout_done_alert": "Заявку успішно відправлено!",
        "buyer_order_done": (
            "✅ <b>Заявку на замовлення оформлено!</b>\n\n"
            "📋 <b>Що далі:</b>\n"
            "1. Менеджер перевірить наявність вашого розміру на складі та зв'яжеться з вами.\n"
            "2. Після підтвердження наявності ви отримаєте реквізити складу для мінімальної передоплати за доставку (решта — накладеним платежем на Новій Пошті).\n"
            "3. Для швидкого зв'язку можете написати менеджеру напряму:\n"
            "👉 @Armenhik_gang"
        ),
        "btn_write_manager": "✍️ Написати менеджеру",
        "how_to_order_text": (
            "📦 <b>Як оформити замовлення в DripZone:</b>\n\n"
            "1️⃣ Обери потрібну річ у <b>🛍 Каталозі</b> та додай її в <b>🛒 Кошик</b>.\n"
            "2️⃣ Натисни <b>«✅ Оформити замовлення»</b> — менеджер уточнить наявність потрібного розміру на складі.\n"
            "3. Після підтвердження наявності вноситься <b>мінімальна передоплата за доставку</b> на реквізити складу, а решту суми ти оплачуєш <b>накладеним платежем</b> при отриманні на Новій Пошті.\n"
            "4️⃣ Оглядай та приміряй річ <b>одразу на відділенні пошти</b> до оплати посилки.\n\n"
            "ℹ️ <i>Магазин здійснює підбір і супровід замовлення, а відправка та розрахунок за доставку проводяться напряму зі складу-партнера. У разі обміну розміру або відмови доставка оплачується отримувачем.</i>\n"
            "📏 Потрібна допомога з розміром? Пиши менеджеру — підберемо за зростом і вагою!"
        ),
        "reviews_text": "⭐ Усі реальні відгуки про наш магазин читайте у нашому каналі:",
        "btn_open_reviews": "🔗 Перейти до відгуків",
        "manager_text": "📩 З питань замовлень, розмірів та наявності звертайтесь до менеджера:",
        "profile_not_set": "не вказано",
        "profile_text": (
            "👤 <b>Ваш профіль DripZone</b>\n\n"
            "• Ім'я: <b>{name}</b>\n"
            "• Username: {username}\n"
            "• ID: <code>{user_id}</code>\n"
            "• Товарів у кошику: <b>{cart_count}</b>\n"
            "• Оформлених замовлень: <b>{orders_count}</b>"
        ),
        "btn_go_cart": "🛒 Перейти до кошика",
        "btn_change_lang": "🌐 Змінити мову / Сменить язык",
    },
    "ru": {
        "choose_lang": "Выберите язык / Оберіть мову:",
        "lang_saved": "✅ Язык изменён на <b>Русский</b>.",
        "menu_updated": "🔄 Меню обновлено.",
        "restart_notify": "🔄 Мы обновили бота! Нажмите /start или пользуйтесь меню — ваш чат и профиль сохранены.",
        "welcome": "Добро пожаловать в <b>DripZone</b>! 🔥\nВыбирай стильную одежду и оформляй заказ в пару кликов.",
        "main_menu": "Главное меню DripZone:",
        "btn_catalog": "🛍 Каталог",
        "btn_cart": "🛒 Корзина",
        "btn_profile": "👤 Профиль",
        "btn_how_to_order": "📦 Как заказать?",
        "btn_reviews": "⭐ Отзывы",
        "btn_manager": "📞 Связь с менеджером",
        "btn_socials": "🌐 Наши соцсети",
        "btn_admin": "⚙️ Админ-панель",
        "socials_title": "🌐 <b>Наши соцсети и ссылки:</b>",
        "socials_empty": "Пока ссылки не добавлены.",
        "cat_title": "Выбери категорию товаров:",
        "cat_pants": "👖 Штаны",
        "cat_hoodies": "🧥 Кофты / Худи",
        "cat_puffers": "🧥 Пуханы",
        "cat_sneakers": "👟 Кроссовки",
        "cat_tshirts": "👕 Футболки",
        "cat_accessories": "🕶 Аксессуары",
        "cat_header_pants": "👖 Штаны в наличии:",
        "cat_header_hoodies": "🧥 Кофты и худи в наличии:",
        "cat_header_puffers": "🧥 Пуханы в наличии:",
        "cat_header_sneakers": "👟 Кроссовки в наличии:",
        "cat_header_tshirts": "👕 Футболки в наличии:",
        "cat_header_accessories": "🕶 Аксессуары в наличии:",
        "cat_header_default": "📦 Товары:",
        "btn_back_cats": "⬅️ Назад к категориям",
        "btn_back_catalog": "⬅️ В каталог",
        "btn_back_home": "⬅️ Главное меню",
        "btn_buy": "🛒 Купить (Добавить в корзину)",
        "choose_size": "📏 <b>Выберите размер для «{name}»:</b>",
        "size_label": "Размер",
        "btn_cancel_size": "⬅️ Назад к товару",
        "item_not_found": "Товар не найден!",
        "added_to_cart": "✅ Товар «{name}» добавлен в корзину!",
        "cart_empty": "🛒 Ваша корзина пока пуста.",
        "cart_header": "🛒 <b>Ваша корзина:</b>\n\n",
        "cart_total": "\n💵 <b>Итоговая сумма:</b> {total} грн",
        "btn_checkout": "✅ Оформить заказ",
        "btn_clear_cart": "🗑 Очистить корзину",
        "cart_cleared": "🛒 Ваша корзина очищена.",
        "checkout_empty_alert": "Корзина пуста!",
        "checkout_done_alert": "Заявка успешно отправлена!",
        "buyer_order_done": (
            "✅ <b>Заявка на заказ оформлена!</b>\n\n"
            "📋 <b>Что дальше:</b>\n"
            "1. Менеджер проверит наличие вашего размера на складе и свяжется с вами.\n"
            "2. После подтверждения наличия вы получите реквизиты склада для минимальной предоплаты за доставку (остаток — наложенным платежом на Новой Почте).\n"
            "3. Для быстрой связи можете написать менеджеру напрямую:\n"
            "👉 @Armenhik_gang"
        ),
        "btn_write_manager": "✍️ Написать менеджеру",
        "how_to_order_text": (
            "📦 <b>Как оформить заказ в DripZone:</b>\n\n"
            "1️⃣ Выбери нужную вещь в <b>🛍 Каталоге</b> и добавь её в <b>🛒 Корзину</b>.\n"
            "2️⃣ Нажми <b>«✅ Оформить заказ»</b> — менеджер уточнит наличие нужного размера на складе.\n"
            "3. После подтверждения наличия вносится <b>минимальная предоплата за доставку</b> на реквизиты склада, а остаток суммы ты оплачиваешь <b>наложенным платежом</b> при получении на Новой Почте.\n"
            "4️⃣ Осматривай и примеряй вещь <b>сразу на отделении почты</b> до оплаты посылки.\n\n"
            "ℹ️ <i>Магазин осуществляет подбор и сопровождение заказа, а отправка и расчёт за доставку ведутся напрямую со склада-партнёра. В случае обмена размера или отказа доставка оплачивается получателем.</i>\n"
            "📏 Нужна помощь с размером? Пиши менеджеру — подберём по росту и весу!"
        ),
        "reviews_text": "⭐ Все реальные отзывы о нашем магазине читайте в нашем канале:",
        "btn_open_reviews": "🔗 Перейти к отзывам",
        "manager_text": "📩 По вопросам заказов, размеров и наличия обращайтесь к менеджеру:",
        "profile_not_set": "не указан",
        "profile_text": (
            "👤 <b>Ваш профиль DripZone</b>\n\n"
            "• Имя: <b>{name}</b>\n"
            "• Username: {username}\n"
            "• ID: <code>{user_id}</code>\n"
            "• Товаров в корзине: <b>{cart_count}</b>\n"
            "• Оформленных заказов: <b>{orders_count}</b>"
        ),
        "btn_go_cart": "🛒 Перейти в корзину",
        "btn_change_lang": "🌐 Сменить язык / Змінити мову",
    },
}

def t(lang: str, key: str) -> str:
    lang_dict = TEXTS.get(lang, TEXTS["uk"])
    return lang_dict.get(key, TEXTS["uk"].get(key, key))

def extract_sizes_from_desc(desc: str) -> list[str]:
    """Автоматически извлекает размеры (S, M, L, XL, 41, 42 и т.д.) из текста описания."""
    if not desc:
        return []

    clean_text = re.sub(r"<[^>]+>", " ", desc)
    sizes: list[str] = []

    def add_size(raw: str):
        val = raw.strip().upper()
        if val in ("ONE SIZE", "ONESIZE"):
            val = "OS"
        if val and val not in sizes:
            sizes.append(val)

    # 1. Ищем строки вида "• S:", "- M:", "L:", "42:" в начале строки или после маркера
    for line in clean_text.splitlines():
        m = re.match(
            r"^\s*[•\-\*▪▫🔹🔸]?\s*(XXS|XS|S|M|L|XL|XXL|XXXL|2XL|3XL|4XL|OS|ONE\s*SIZE|\d{2}(?:[.,]5)?)\s*[:\-–—]",
            line,
            re.IGNORECASE,
        )
        if m:
            add_size(m.group(1))

    if sizes:
        return sizes

    # 2. Ищем строку после слова "Розміри" / "Размеры" / "Розмір" / "Размер"
    header_match = re.search(
        r"(?:розмір(?:и)?|размер(?:ы)?)\s*[:\-–—]?\s*([^\n]+)",
        clean_text,
        re.IGNORECASE,
    )
    if header_match:
        tail = header_match.group(1)
        range_match = re.search(r"\b(3[5-9]|4[0-7])\s*[-–—]\s*(3[5-9]|4[0-7])\b", tail)
        if range_match:
            start_n, end_n = int(range_match.group(1)), int(range_match.group(2))
            if start_n <= end_n and (end_n - start_n) <= 12:
                for n in range(start_n, end_n + 1):
                    add_size(str(n))
                return sizes

        tokens = re.findall(
            r"\b(XXS|XS|S|M|L|XL|XXL|XXXL|2XL|3XL|4XL|OS|3[5-9]|4[0-7]|2[6-9]|3[0-4])\b",
            tail,
            re.IGNORECASE,
        )
        for tok in tokens:
            add_size(tok)

    return sizes

def normalize_url(raw_url: str) -> str | None:
    s = (raw_url or "").strip()
    if not s:
        return None
    if s.startswith("@"):
        username = s[1:].strip()
        return f"https://t.me/{username}" if username else None
    if s.startswith("t.me/") or s.startswith("www.") or s.startswith("tiktok.com/"):
        s = "https://" + s
    if not (s.startswith("https://") or s.startswith("http://")):
        return None
    return s

def normalize_social_links(raw_links) -> list[dict[str, str]]:
    result: list[dict[str, str]] = []
    if not isinstance(raw_links, list):
        return result
    for entry in raw_links:
        if not isinstance(entry, dict):
            continue
        title = str(entry.get("title") or entry.get("name") or "").strip()
        url = normalize_url(str(entry.get("url") or entry.get("link") or ""))
        if title and url:
            result.append({"title": title, "url": url})
    return result

def extract_file_ids(item: dict) -> list[str]:
    raw_ids = item.get("file_ids")
    result: list[str] = []
    if isinstance(raw_ids, list):
        for fid in raw_ids:
            s = str(fid or "").strip()
            if s and s not in result:
                result.append(s)
    elif isinstance(raw_ids, str) and raw_ids.strip():
        try:
            parsed = json.loads(raw_ids)
            if isinstance(parsed, list):
                for fid in parsed:
                    s = str(fid or "").strip()
                    if s and s not in result:
                        result.append(s)
        except Exception:
            pass
    single = str(item.get("file_id") or "").strip()
    if single and single not in result:
        result.insert(0, single)
    return result

def sync_product_photos(item: dict, photo_ids: list[str]):
    cleaned: list[str] = []
    for fid in photo_ids:
        s = str(fid or "").strip()
        if s and s not in cleaned:
            cleaned.append(s)
    item["file_ids"] = cleaned
    item["file_id"] = cleaned[0] if cleaned else ""

class AdminStates(StatesGroup):
    waiting_for_new_price = State()
    waiting_for_new_desc = State()
    waiting_for_edit_photos = State()
    waiting_for_add_key = State()
    waiting_for_add_name = State()
    waiting_for_add_category = State()
    waiting_for_add_price = State()
    waiting_for_add_desc = State()
    waiting_for_add_photo = State()
    waiting_for_social_title = State()
    waiting_for_social_url = State()

def init_db():
    conn = sqlite3.connect("dripzone.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            lang TEXT,
            menu_ver INTEGER DEFAULT 0
        )
    """)
    cursor.execute("PRAGMA table_info(users)")
    columns = [col[1] for col in cursor.fetchall()]
    if "lang" not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN lang TEXT")
    if "menu_ver" not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN menu_ver INTEGER DEFAULT 0")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cart (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            item_key TEXT,
            item_name TEXT,
            item_price TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            item_name TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS meta (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

def _post_to_gsheet(payload: dict):
    if not GSHEET_WEBHOOK_URL:
        print("GSheet POST skipped: GSHEET_WEBHOOK_URL is empty")
        return
    try:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            GSHEET_WEBHOOK_URL,
            data=data,
            headers={"Content-Type": "application/json; charset=utf-8"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            print(f"GSheet POST ({payload.get('action')}) -> {resp.status}: {body[:200]}")
    except Exception as e:
        print(f"GSheet POST error: {e}")

def sync_gsheet(payload: dict):
    threading.Thread(target=_post_to_gsheet, args=(payload,), daemon=True).start()

def _get_gsheet_json(query_params: str, timeout: int = 12):
    if not GSHEET_WEBHOOK_URL:
        return None
    try:
        sep = "&" if "?" in GSHEET_WEBHOOK_URL else "?"
        url = f"{GSHEET_WEBHOOK_URL}{sep}{query_params}"
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8").strip()
        if not raw:
            return None
        return json.loads(raw)
    except Exception as e:
        print(f"GSheet GET error ({query_params}): {e}")
        return None

def _read_local_social_links() -> list[dict[str, str]] | None:
    conn = sqlite3.connect("dripzone.db")
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM meta WHERE key = 'social_links_json'")
    row = cursor.fetchone()
    conn.close()
    if not row or not row[0]:
        return None
    try:
        parsed = json.loads(row[0])
        return normalize_social_links(parsed)
    except Exception:
        return None

def _write_local_social_links(links: list[dict[str, str]]):
    conn = sqlite3.connect("dripzone.db")
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO meta (key, value) VALUES ('social_links_json', ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (json.dumps(links, ensure_ascii=False),),
    )
    conn.commit()
    conn.close()

def load_social_links() -> list[dict[str, str]]:
    local_links = _read_local_social_links()
    if local_links is not None:
        return local_links

    parsed = _get_gsheet_json("action=get_social_links", timeout=10)
    if isinstance(parsed, dict) and "links" in parsed:
        remote_links = normalize_social_links(parsed.get("links"))
        if remote_links:
            _write_local_social_links(remote_links)
            return remote_links

    defaults = normalize_social_links(DEFAULT_SOCIAL_LINKS)
    _write_local_social_links(defaults)
    sync_gsheet({"action": "save_social_links", "links": defaults})
    return defaults

def save_social_links(links: list[dict[str, str]]):
    cleaned = normalize_social_links(links)
    SOCIAL_LINKS.clear()
    SOCIAL_LINKS.extend(cleaned)
    _write_local_social_links(cleaned)
    sync_gsheet({"action": "save_social_links", "links": cleaned})

def load_products_from_gsheet(default_products: dict) -> dict:
    fallback = {k: dict(v) for k, v in default_products.items()}
    for item in fallback.values():
        sync_product_photos(item, extract_file_ids(item))

    if not GSHEET_WEBHOOK_URL:
        return fallback

    parsed = _get_gsheet_json("action=get_products", timeout=15)
    if parsed is None:
        return fallback

    rows = parsed.get("products", parsed) if isinstance(parsed, dict) else parsed
    if isinstance(rows, list):
        loaded = {}
        for row in rows:
            if not isinstance(row, dict):
                continue
            key = str(row.get("key") or row.get("item_key") or "").strip()
            if not key:
                continue
            fids = extract_file_ids(row)
            loaded[key] = {
                "name": str(row.get("name") or ""),
                "price": str(row.get("price") or ""),
                "category": str(row.get("category") or "").strip().lower(),
                "desc": str(row.get("desc") or ""),
                "file_id": fids[0] if fids else str(row.get("file_id") or ""),
                "file_ids": fids,
            }
            print(f"Loaded product '{key}' with {len(fids)} photo(s)")
        return loaded

    return fallback

def fetch_user_lang_from_gsheet(user_id: int) -> str | None:
    parsed = _get_gsheet_json(f"action=get_user_lang&user_id={user_id}", timeout=10)
    if isinstance(parsed, dict):
        lang = str(parsed.get("lang") or "").strip()
        if lang in ("uk", "ru"):
            return lang
    return None

def get_user_orders_count(user_id: int) -> int:
    conn = sqlite3.connect("dripzone.db")
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM orders WHERE user_id = ?", (user_id,))
    local_count = cursor.fetchone()[0]
    conn.close()

    if local_count > 0:
        return local_count

    parsed = _get_gsheet_json(f"action=get_user_orders&user_id={user_id}", timeout=10)
    if isinstance(parsed, dict):
        orders = parsed.get("orders")
        if isinstance(orders, list) and orders:
            conn = sqlite3.connect("dripzone.db")
            cursor = conn.cursor()
            for item in orders:
                name = item.get("item_name", "") if isinstance(item, dict) else str(item)
                cursor.execute("INSERT INTO orders (user_id, item_name) VALUES (?, ?)", (user_id, name))
            conn.commit()
            conn.close()
            return len(orders)
        if isinstance(parsed.get("count"), int):
            return parsed["count"]
    return 0

def get_all_known_user_ids() -> list[int]:
    ids: set[int] = set()
    conn = sqlite3.connect("dripzone.db")
    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM users")
    for (uid,) in cursor.fetchall():
        if uid:
            ids.add(int(uid))
    cursor.execute("SELECT DISTINCT user_id FROM orders")
    for (uid,) in cursor.fetchall():
        if uid:
            ids.add(int(uid))
    conn.close()

    parsed = _get_gsheet_json("action=get_users", timeout=12)
    if isinstance(parsed, dict) and isinstance(parsed.get("users"), list):
        for item in parsed["users"]:
            uid = item.get("user_id") if isinstance(item, dict) else item
            try:
                if uid is not None:
                    ids.add(int(uid))
            except (TypeError, ValueError):
                pass
    return sorted(ids)

def is_new_user(user_id: int) -> bool:
    conn = sqlite3.connect("dripzone.db")
    cursor = conn.cursor()
    cursor.execute("SELECT lang FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    if row and row[0] in ("uk", "ru"):
        return False
    remote_lang = fetch_user_lang_from_gsheet(user_id)
    if remote_lang in ("uk", "ru"):
        conn = sqlite3.connect("dripzone.db")
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (user_id, lang, menu_ver) VALUES (?, ?, 0) "
            "ON CONFLICT(user_id) DO UPDATE SET lang = excluded.lang",
            (user_id, remote_lang),
        )
        conn.commit()
        conn.close()
        return False
    return True

def get_user_lang(user_id: int) -> str:
    conn = sqlite3.connect("dripzone.db")
    cursor = conn.cursor()
    cursor.execute("SELECT lang FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    if row and row[0] in ("uk", "ru"):
        return row[0]
    remote_lang = fetch_user_lang_from_gsheet(user_id)
    if remote_lang in ("uk", "ru"):
        conn = sqlite3.connect("dripzone.db")
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (user_id, lang, menu_ver) VALUES (?, ?, 0) "
            "ON CONFLICT(user_id) DO UPDATE SET lang = excluded.lang",
            (user_id, remote_lang),
        )
        conn.commit()
        conn.close()
        return remote_lang
    return "uk"

def set_user_lang(user_id: int, lang: str):
    chosen = lang if lang in ("uk", "ru") else "uk"
    conn = sqlite3.connect("dripzone.db")
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO users (user_id, lang, menu_ver) VALUES (?, ?, ?) "
        "ON CONFLICT(user_id) DO UPDATE SET lang = excluded.lang, menu_ver = ?",
        (user_id, chosen, MENU_VERSION, MENU_VERSION),
    )
    conn.commit()
    conn.close()
    sync_gsheet({"action": "save_user_lang", "user_id": user_id, "lang": chosen})
    sync_gsheet({"action": "add_user", "user_id": user_id, "lang": chosen})

async def ensure_fresh_menu(message: types.Message, lang: str):
    user_id = message.from_user.id
    conn = sqlite3.connect("dripzone.db")
    cursor = conn.cursor()
    cursor.execute("SELECT menu_ver FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    current_ver = row[0] if row and row[0] is not None else 0
    if current_ver < MENU_VERSION:
        cursor.execute(
            "INSERT INTO users (user_id, lang, menu_ver) VALUES (?, ?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET menu_ver = ?",
            (user_id, lang, MENU_VERSION, MENU_VERSION),
        )
        conn.commit()
        conn.close()
        await message.answer(
            t(lang, "menu_updated"),
            reply_markup=get_reply_keyboard(user_id, lang),
        )
    else:
        conn.close()

async def notify_users_after_restart():
    if not RESTART_ID:
        return
    conn = sqlite3.connect("dripzone.db")
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM meta WHERE key = 'last_notified_restart'")
    row = cursor.fetchone()
    last_id = row[0] if row else None
    if last_id == RESTART_ID:
        conn.close()
        return
    cursor.execute(
        "INSERT INTO meta (key, value) VALUES ('last_notified_restart', ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (RESTART_ID,),
    )
    conn.commit()
    conn.close()

    user_ids = get_all_known_user_ids()
    for uid in user_ids:
        try:
            lang = get_user_lang(uid)
            await bot.send_message(
                uid,
                t(lang, "restart_notify"),
                reply_markup=get_reply_keyboard(uid, lang),
            )
            await asyncio.sleep(0.05)
        except Exception as e:
            print(f"Restart notify error for {uid}: {e}")

def get_stats():
    known_users = set(get_all_known_user_ids())

    conn = sqlite3.connect("dripzone.db")
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM orders")
    orders_count = cursor.fetchone()[0]
    conn.close()

    return len(known_users), orders_count

app = Flask("")

@app.route("/")
def home():
    return "DripZone Bot is alive 24/7!"

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)

def self_ping():
    time.sleep(10)
    while True:
        try:
            render_url = os.environ.get("RENDER_EXTERNAL_URL")
            url = render_url if render_url else "http://127.0.0.1:10000/"
            urllib.request.urlopen(url, timeout=10)
        except Exception:
            pass
        time.sleep(240)

DEFAULT_PRODUCTS = {}

PRODUCTS = load_products_from_gsheet(DEFAULT_PRODUCTS)
SOCIAL_LINKS = load_social_links()

def get_lang_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🇺🇦 Українська", callback_data="setlang_uk"),
                InlineKeyboardButton(text="🇷🇺 Русский", callback_data="setlang_ru"),
            ]
        ]
    )

def get_reply_keyboard(user_id: int, lang: str = "uk"):
    keyboard = [
        [KeyboardButton(text=t(lang, "btn_catalog")), KeyboardButton(text=t(lang, "btn_cart"))],
        [KeyboardButton(text=t(lang, "btn_profile")), KeyboardButton(text=t(lang, "btn_how_to_order"))],
        [KeyboardButton(text=t(lang, "btn_reviews")), KeyboardButton(text=t(lang, "btn_manager"))],
        [KeyboardButton(text=t(lang, "btn_socials"))],
    ]
    if user_id == ADMIN_ID:
        keyboard.append([KeyboardButton(text=t(lang, "btn_admin"))])
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

def get_socials_keyboard() -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for entry in SOCIAL_LINKS:
        rows.append([InlineKeyboardButton(text=entry["title"], url=entry["url"])])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def get_admin_main_keyboard(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")],
            [InlineKeyboardButton(text="📝 Редагувати / Додати товари", callback_data="admin_edit_menu")],
            [InlineKeyboardButton(text="🌐 Керувати соцмережами", callback_data="admin_socials_menu")],
            [InlineKeyboardButton(text=t(lang, "btn_back_home"), callback_data="back_home")],
        ]
    )

def get_admin_socials_keyboard() -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = [
        [InlineKeyboardButton(text="➕ Додати посилання", callback_data="adm_social_add")],
    ]
    if SOCIAL_LINKS:
        rows.append([InlineKeyboardButton(text="🗑 Видалити посилання", callback_data="adm_social_del_menu")])
    rows.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def get_admin_socials_delete_keyboard() -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for idx, entry in enumerate(SOCIAL_LINKS):
        rows.append([
            InlineKeyboardButton(
                text=f"❌ {entry['title']}",
                callback_data=f"adm_social_del_{idx}",
            )
        ])
    rows.append([InlineKeyboardButton(text="⬅️ Назад до соцмереж", callback_data="admin_socials_menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def format_admin_socials_text() -> str:
    if not SOCIAL_LINKS:
        return "🌐 <b>Керування соцмережами:</b>\n\nСписок посилань наразі порожній."
    lines = ["🌐 <b>Поточні посилання у меню:</b>\n"]
    for idx, entry in enumerate(SOCIAL_LINKS, start=1):
        lines.append(f"{idx}. <b>{entry['title']}</b> — {entry['url']}")
    return "\n".join(lines)

def get_catalog_keyboard(lang: str):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, "cat_pants"), callback_data="cat_pants")],
            [InlineKeyboardButton(text=t(lang, "cat_hoodies"), callback_data="cat_hoodies")],
            [InlineKeyboardButton(text=t(lang, "cat_puffers"), callback_data="cat_puffers")],
            [InlineKeyboardButton(text=t(lang, "cat_sneakers"), callback_data="cat_sneakers")],
            [InlineKeyboardButton(text=t(lang, "cat_tshirts"), callback_data="cat_tshirts")],
            [InlineKeyboardButton(text=t(lang, "cat_accessories"), callback_data="cat_accessories")],
        ]
    )

def get_product_keyboard(item_key: str, lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, "btn_buy"), callback_data=f"buy_{item_key}")],
            [InlineKeyboardButton(text=t(lang, "btn_back_catalog"), callback_data="back_catalog")],
        ]
    )

def get_size_selection_keyboard(item_key: str, sizes: list[str], lang: str) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    row: list[InlineKeyboardButton] = []
    for sz in sizes:
        row.append(InlineKeyboardButton(text=f"📏 {sz}", callback_data=f"buysz_{item_key}_{sz}"))
        if len(row) == 3:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton(text=t(lang, "btn_cancel_size"), callback_data=f"cancel_sz_{item_key}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def get_finish_photos_keyboard(callback_data: str = "adm_finish_photos", label: str = "✅ Готово (Зберегти товар)"):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=label, callback_data=callback_data)]
        ]
    )

async def send_cart(chat_id: int, user_id: int, lang: str):
    conn = sqlite3.connect("dripzone.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, item_name, item_price FROM cart WHERE user_id = ?", (user_id,))
    items = cursor.fetchall()
    conn.close()

    if not items:
        await bot.send_message(chat_id, t(lang, "cart_empty"))
        return

    cart_text = t(lang, "cart_header")
    total_price = 0

    for item_id, name, price in items:
        cart_text += f"• <b>{name}</b> — {price}\n"
        digits = re.sub(r"\D", "", price)
        if digits:
            total_price += int(digits)

    cart_text += t(lang, "cart_total").format(total=total_price)

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, "btn_checkout"), callback_data="checkout_cart")],
            [InlineKeyboardButton(text=t(lang, "btn_clear_cart"), callback_data="clear_cart")],
        ]
    )
    await bot.send_message(chat_id, cart_text, reply_markup=keyboard, parse_mode="HTML")

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    user_id = message.from_user.id
    if is_new_user(user_id):
        await message.answer(
            TEXTS["uk"]["choose_lang"],
            reply_markup=get_lang_keyboard(),
        )
        return

    lang = get_user_lang(user_id)
    conn = sqlite3.connect("dripzone.db")
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO users (user_id, lang, menu_ver) VALUES (?, ?, ?) "
        "ON CONFLICT(user_id) DO UPDATE SET menu_ver = ?",
        (user_id, lang, MENU_VERSION, MENU_VERSION),
    )
    conn.commit()
    conn.close()

    await message.answer(
        t(lang, "welcome"),
        reply_markup=get_reply_keyboard(user_id, lang),
        parse_mode="HTML",
    )

@dp.callback_query(F.data.startswith("setlang_"))
async def process_set_lang(callback: types.CallbackQuery):
    lang = callback.data.split("_")[1]
    user_id = callback.from_user.id
    set_user_lang(user_id, lang)

    await callback.answer(t(lang, "lang_saved").replace("<b>", "").replace("</b>", ""))
    try:
        await callback.message.delete()
    except Exception:
        pass

    await bot.send_message(
        callback.message.chat.id,
        f"{t(lang, 'lang_saved')}\n\n{t(lang, 'welcome')}",
        reply_markup=get_reply_keyboard(user_id, lang),
        parse_mode="HTML",
    )

@dp.message(F.text.in_({TEXTS["uk"]["btn_profile"], TEXTS["ru"]["btn_profile"]}))
async def text_profile(message: types.Message):
    user = message.from_user
    lang = get_user_lang(user.id)
    await ensure_fresh_menu(message, lang)

    conn = sqlite3.connect("dripzone.db")
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM cart WHERE user_id = ?", (user.id,))
    cart_count = cursor.fetchone()[0]
    conn.close()

    orders_count = get_user_orders_count(user.id)

    username_text = f"@{user.username}" if user.username else t(lang, "profile_not_set")
    profile_text = t(lang, "profile_text").format(
        name=user.full_name,
        username=username_text,
        user_id=user.id,
        cart_count=cart_count,
        orders_count=orders_count,
    )

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, "btn_go_cart"), callback_data="open_cart_from_profile")],
            [InlineKeyboardButton(text=t(lang, "btn_change_lang"), callback_data="ask_change_lang")],
        ]
    )
    await message.answer(profile_text, reply_markup=keyboard, parse_mode="HTML")

@dp.callback_query(F.data == "ask_change_lang")
async def ask_change_lang(callback: types.CallbackQuery):
    lang = get_user_lang(callback.from_user.id)
    await callback.answer()
    await callback.message.answer(
        t(lang, "choose_lang"),
        reply_markup=get_lang_keyboard(),
    )

@dp.callback_query(F.data == "open_cart_from_profile")
async def open_cart_from_profile(callback: types.CallbackQuery):
    lang = get_user_lang(callback.from_user.id)
    await callback.answer()
    await send_cart(callback.message.chat.id, callback.from_user.id, lang)

@dp.message(F.text.in_({TEXTS["uk"]["btn_catalog"], TEXTS["ru"]["btn_catalog"]}))
async def text_catalog(message: types.Message):
    lang = get_user_lang(message.from_user.id)
    await ensure_fresh_menu(message, lang)
    await message.answer(t(lang, "cat_title"), reply_markup=get_catalog_keyboard(lang))

@dp.message(F.text.in_({TEXTS["uk"]["btn_cart"], TEXTS["ru"]["btn_cart"]}))
async def text_cart(message: types.Message):
    lang = get_user_lang(message.from_user.id)
    await ensure_fresh_menu(message, lang)
    await send_cart(message.chat.id, message.from_user.id, lang)

@dp.message(F.text.in_({TEXTS["uk"]["btn_socials"], TEXTS["ru"]["btn_socials"]}))
async def text_socials(message: types.Message):
    lang = get_user_lang(message.from_user.id)
    await ensure_fresh_menu(message, lang)
    if not SOCIAL_LINKS:
        await message.answer(t(lang, "socials_empty"))
        return
    await message.answer(
        t(lang, "socials_title"),
        reply_markup=get_socials_keyboard(),
        parse_mode="HTML",
    )

@dp.callback_query(F.data == "clear_cart")
async def clear_cart(callback: types.CallbackQuery):
    lang = get_user_lang(callback.from_user.id)
    conn = sqlite3.connect("dripzone.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM cart WHERE user_id = ?", (callback.from_user.id,))
    conn.commit()
    conn.close()
    await callback.message.edit_text(t(lang, "cart_cleared"))
    await callback.answer()

@dp.callback_query(F.data == "checkout_cart")
async def checkout_cart(callback: types.CallbackQuery):
    user = callback.from_user
    lang = get_user_lang(user.id)
    conn = sqlite3.connect("dripzone.db")
    cursor = conn.cursor()
    cursor.execute("SELECT item_name, item_price FROM cart WHERE user_id = ?", (user.id,))
    items = cursor.fetchall()

    if not items:
        await callback.answer(t(lang, "checkout_empty_alert"), show_alert=True)
        conn.close()
        return

    items_list_str = ""
    for name, price in items:
        items_list_str += f"• {name} ({price})\n"
        cursor.execute("INSERT INTO orders (user_id, item_name) VALUES (?, ?)", (user.id, name))
        sync_gsheet({
            "action": "add_order",
            "user_id": user.id,
            "username": user.username or "",
            "first_name": user.first_name or "",
            "item_name": name,
            "item_price": price,
        })

    cursor.execute("DELETE FROM cart WHERE user_id = ?", (user.id,))
    conn.commit()
    conn.close()

    username_str = f"@{user.username}" if user.username else f"<a href='tg://user?id={user.id}'>{user.first_name}</a>"

    admin_text = (
        "🚨 <b>НОВЕ ЗАМОВЛЕННЯ З КОШИКА!</b>\n\n"
        f"📦 <b>Товари:</b>\n{items_list_str}\n"
        f"👤 Покупець: {username_str}\n"
        f"🆔 ID: <code>{user.id}</code>"
    )
    try:
        await bot.send_message(ADMIN_ID, admin_text, parse_mode="HTML")
    except Exception as e:
        print(f"Помилка відправки адміну: {e}")

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, "btn_write_manager"), url="https://t.me/Armenhik_gang")],
            [InlineKeyboardButton(text=t(lang, "btn_back_home"), callback_data="back_home")],
        ]
    )

    await callback.message.edit_text(t(lang, "buyer_order_done"), reply_markup=keyboard, parse_mode="HTML")
    await callback.answer(t(lang, "checkout_done_alert"), show_alert=True)

@dp.message(F.text.in_({TEXTS["uk"]["btn_how_to_order"], TEXTS["ru"]["btn_how_to_order"]}))
async def text_how_to_order(message: types.Message):
    lang = get_user_lang(message.from_user.id)
    await ensure_fresh_menu(message, lang)
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, "btn_write_manager"), url="https://t.me/Armenhik_gang")]
        ]
    )
    await message.answer(t(lang, "how_to_order_text"), reply_markup=keyboard, parse_mode="HTML")

@dp.message(F.text.in_({TEXTS["uk"]["btn_reviews"], TEXTS["ru"]["btn_reviews"]}))
async def text_reviews(message: types.Message):
    lang = get_user_lang(message.from_user.id)
    await ensure_fresh_menu(message, lang)
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, "btn_open_reviews"), url="https://t.me/dripproe")]
        ]
    )
    await message.answer(t(lang, "reviews_text"), reply_markup=keyboard)

@dp.message(F.text.in_({TEXTS["uk"]["btn_manager"], TEXTS["ru"]["btn_manager"]}))
async def text_manager(message: types.Message):
    lang = get_user_lang(message.from_user.id)
    await ensure_fresh_menu(message, lang)
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, "btn_write_manager"), url="https://t.me/Armenhik_gang")]
        ]
    )
    await message.answer(t(lang, "manager_text"), reply_markup=keyboard)

@dp.message(F.text.in_({TEXTS["uk"]["btn_admin"], TEXTS["ru"]["btn_admin"]}))
async def text_admin(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    lang = get_user_lang(message.from_user.id)
    await ensure_fresh_menu(message, lang)
    await message.answer("⚙️ Панель адміністратора DripZone:", reply_markup=get_admin_main_keyboard(lang))

@dp.callback_query(F.data == "admin_socials_menu")
async def admin_socials_menu(callback: types.CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    await state.clear()
    await callback.message.edit_text(
        format_admin_socials_text(),
        reply_markup=get_admin_socials_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()

@dp.callback_query(F.data == "adm_social_add")
async def admin_social_add_start(callback: types.CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    await callback.message.answer(
        "Введи назву кнопки для соцмережі або сайту (наприклад: <code>🌐 Сайт</code> або <code>📸 Instagram</code>):",
        parse_mode="HTML",
    )
    await state.set_state(AdminStates.waiting_for_social_title)
    await callback.answer()

@dp.message(AdminStates.waiting_for_social_title)
async def admin_social_save_title(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    title = (message.text or "").strip()
    if not title:
        await message.answer("⚠️ Назва не може бути порожньою. Введи назву кнопки:")
        return
    await state.update_data(new_social_title=title)
    await message.answer(
        "Тепер надішли посилання (наприклад: <code>https://dripzone11.netlify.app/</code> або <code>@username</code>):",
        parse_mode="HTML",
    )
    await state.set_state(AdminStates.waiting_for_social_url)

@dp.message(AdminStates.waiting_for_social_url)
async def admin_social_save_url(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    clean_url = normalize_url(message.text or "")
    if not clean_url:
        await message.answer(
            "⚠️ Некоректне посилання. Надішли валідну адресу з <code>https://</code>, <code>t.me/</code> або <code>@username</code>:",
            parse_mode="HTML",
        )
        return

    data = await state.get_data()
    title = str(data.get("new_social_title") or "").strip()
    updated = list(SOCIAL_LINKS)
    updated.append({"title": title, "url": clean_url})
    save_social_links(updated)

    await state.clear()
    lang = get_user_lang(message.from_user.id)
    await message.answer(
        f"✅ Додано посилання <b>{title}</b> ({clean_url}).",
        reply_markup=get_reply_keyboard(message.from_user.id, lang),
        parse_mode="HTML",
    )
    await message.answer(
        format_admin_socials_text(),
        reply_markup=get_admin_socials_keyboard(),
        parse_mode="HTML",
    )

@dp.callback_query(F.data == "adm_social_del_menu")
async def admin_social_delete_menu(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    if not SOCIAL_LINKS:
        await callback.answer("Список посилань порожній.", show_alert=True)
        return
    await callback.message.edit_text(
        "🗑 <b>Обери посилання, яке потрібно видалити:</b>",
        reply_markup=get_admin_socials_delete_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("adm_social_del_"))
async def admin_social_delete_item(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    raw_idx = callback.data.removeprefix("adm_social_del_")
    try:
        idx = int(raw_idx)
    except ValueError:
        await callback.answer("Помилка індексу.", show_alert=True)
        return

    if idx < 0 or idx >= len(SOCIAL_LINKS):
        await callback.answer("Посилання вже видалено.", show_alert=True)
        return

    removed = SOCIAL_LINKS[idx]
    updated = [item for i, item in enumerate(SOCIAL_LINKS) if i != idx]
    save_social_links(updated)

    await callback.answer(f"✅ Видалено: {removed['title']}", show_alert=True)
    if updated:
        await callback.message.edit_text(
            "🗑 <b>Обери посилання, яке потрібно видалити:</b>",
            reply_markup=get_admin_socials_delete_keyboard(),
            parse_mode="HTML",
        )
    else:
        await callback.message.edit_text(
            format_admin_socials_text(),
            reply_markup=get_admin_socials_keyboard(),
            parse_mode="HTML",
        )

@dp.callback_query(F.data.startswith("cat_"))
async def show_category_items(callback: types.CallbackQuery):
    lang = get_user_lang(callback.from_user.id)
    cat = callback.data.split("_")[1]

    items_buttons = []
    for key, item in PRODUCTS.items():
        if str(item.get("category") or "").strip().lower() == cat:
            items_buttons.append([InlineKeyboardButton(text=f"{item['name']} ({item['price']})", callback_data=f"item_{key}")])

    items_buttons.append([InlineKeyboardButton(text=t(lang, "btn_back_cats"), callback_data="back_catalog")])

    keyboard = InlineKeyboardMarkup(inline_keyboard=items_buttons)

    category_names = {
        "pants": t(lang, "cat_header_pants"),
        "hoodies": t(lang, "cat_header_hoodies"),
        "puffers": t(lang, "cat_header_puffers"),
        "sneakers": t(lang, "cat_header_sneakers"),
        "tshirts": t(lang, "cat_header_tshirts"),
        "accessories": t(lang, "cat_header_accessories"),
    }

    await callback.message.edit_text(category_names.get(cat, t(lang, "cat_header_default")), reply_markup=keyboard)
    await callback.answer()

@dp.callback_query(F.data == "back_catalog")
async def back_to_catalog(callback: types.CallbackQuery):
    lang = get_user_lang(callback.from_user.id)
    await callback.message.edit_text(t(lang, "cat_title"), reply_markup=get_catalog_keyboard(lang))
    await callback.answer()

@dp.callback_query(F.data.startswith("item_"))
async def show_product(callback: types.CallbackQuery):
    lang = get_user_lang(callback.from_user.id)
    item_key = callback.data.removeprefix("item_")
    item = PRODUCTS.get(item_key)

    if not item:
        await callback.answer(t(lang, "item_not_found"), show_alert=True)
        return

    keyboard = get_product_keyboard(item_key, lang)

    try:
        await callback.message.delete()
    except Exception:
        pass

    photo_ids = extract_file_ids(item)

    if len(photo_ids) > 1:
        media = [InputMediaPhoto(media=fid) for fid in photo_ids]
        await callback.message.answer_media_group(media=media)
        await callback.message.answer(
            item["desc"], reply_markup=keyboard, parse_mode="HTML"
        )
    elif len(photo_ids) == 1:
        await callback.message.answer_photo(
            photo=photo_ids[0], caption=item["desc"], reply_markup=keyboard, parse_mode="HTML"
        )
    else:
        await callback.message.answer(
            item["desc"], reply_markup=keyboard, parse_mode="HTML"
        )

    await callback.answer()

@dp.callback_query(F.data.startswith("buy_"))
async def process_buy(callback: types.CallbackQuery):
    lang = get_user_lang(callback.from_user.id)
    item_key = callback.data.removeprefix("buy_")
    item = PRODUCTS.get(item_key)
    user_id = callback.from_user.id

    if not item:
        await callback.answer(t(lang, "item_not_found"), show_alert=True)
        return

    sizes = extract_sizes_from_desc(item.get("desc", ""))
    if sizes:
        size_kb = get_size_selection_keyboard(item_key, sizes, lang)
        try:
            await callback.message.edit_reply_markup(reply_markup=size_kb)
        except Exception:
            await callback.message.answer(
                t(lang, "choose_size").format(name=item["name"]),
                reply_markup=size_kb,
                parse_mode="HTML",
            )
        await callback.answer()
        return

    conn = sqlite3.connect("dripzone.db")
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO cart (user_id, item_key, item_name, item_price) VALUES (?, ?, ?, ?)",
        (user_id, item_key, item["name"], item["price"]),
    )
    conn.commit()
    conn.close()

    await callback.answer(t(lang, "added_to_cart").format(name=item["name"]), show_alert=True)

@dp.callback_query(F.data.startswith("buysz_"))
async def process_buy_with_size(callback: types.CallbackQuery):
    lang = get_user_lang(callback.from_user.id)
    rest = callback.data.removeprefix("buysz_")
    try:
        item_key, chosen_size = rest.rsplit("_", 1)
    except ValueError:
        await callback.answer(t(lang, "item_not_found"), show_alert=True)
        return

    item = PRODUCTS.get(item_key)
    user_id = callback.from_user.id

    if not item:
        await callback.answer(t(lang, "item_not_found"), show_alert=True)
        return

    full_item_name = f"{item['name']} [{t(lang, 'size_label')}: {chosen_size}]"

    conn = sqlite3.connect("dripzone.db")
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO cart (user_id, item_key, item_name, item_price) VALUES (?, ?, ?, ?)",
        (user_id, item_key, full_item_name, item["price"]),
    )
    conn.commit()
    conn.close()

    try:
        await callback.message.edit_reply_markup(reply_markup=get_product_keyboard(item_key, lang))
    except Exception:
        pass

    await callback.answer(t(lang, "added_to_cart").format(name=full_item_name), show_alert=True)

@dp.callback_query(F.data.startswith("cancel_sz_"))
async def cancel_size_selection(callback: types.CallbackQuery):
    lang = get_user_lang(callback.from_user.id)
    item_key = callback.data.removeprefix("cancel_sz_")
    try:
        await callback.message.edit_reply_markup(reply_markup=get_product_keyboard(item_key, lang))
    except Exception:
        pass
    await callback.answer()

@dp.callback_query(F.data == "back_home")
async def back_home(callback: types.CallbackQuery):
    lang = get_user_lang(callback.from_user.id)
    try:
        await callback.message.delete()
    except Exception:
        pass
    await callback.message.answer(
        t(lang, "main_menu"),
        reply_markup=get_reply_keyboard(callback.from_user.id, lang),
    )
    await callback.answer()

@dp.callback_query(F.data == "admin_stats")
async def admin_stats(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Немає доступу!", show_alert=True)
        return

    users_count, orders_count = get_stats()
    catalog_items_count = len(PRODUCTS)

    text = (
        "📊 <b>Статистика бота DripZone:</b>\n\n"
        f"👥 Кількість користувачів: <b>{users_count}</b>\n"
        f"📦 Товарів у каталозі: <b>{catalog_items_count}</b>\n"
        f"🛒 Всього замовлень: <b>{orders_count}</b>"
    )

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back")]
        ]
    )
    await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()

@dp.callback_query(F.data == "admin_edit_menu")
async def admin_edit_menu(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return

    buttons = []
    for key, item in PRODUCTS.items():
        buttons.append([
            InlineKeyboardButton(text=f"✏️ {item['name']}", callback_data=f"adm_edit_{key}"),
            InlineKeyboardButton(text="❌ Видалити", callback_data=f"adm_del_{key}"),
        ])

    buttons.append([InlineKeyboardButton(text="➕ Додати новий товар", callback_data="adm_add_item")])
    buttons.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_back")])

    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback.message.edit_text("⚙️ <b>Керування товарами:</b>\nОбери товар для редагування або додай новий:", reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()

@dp.callback_query(F.data.startswith("adm_del_"))
async def admin_delete_item(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    item_key = callback.data.removeprefix("adm_del_")
    if item_key in PRODUCTS:
        del PRODUCTS[item_key]
        sync_gsheet({"action": "delete_product", "key": item_key})
        await callback.answer("✅ Товар успішно видалено!", show_alert=True)
    else:
        await callback.answer("Товар не знайдено.", show_alert=True)

    await admin_edit_menu(callback)

@dp.callback_query(F.data.startswith("adm_edit_"))
async def admin_edit_item_menu(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    item_key = callback.data.removeprefix("adm_edit_")
    item = PRODUCTS.get(item_key)
    if not item:
        await callback.answer("Товар не знайдено.", show_alert=True)
        return

    photos_count = len(extract_file_ids(item))
    detected_sizes = extract_sizes_from_desc(item.get("desc", ""))
    sizes_preview = ", ".join(detected_sizes) if detected_sizes else "не знайдено"
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💵 Змінити ціну", callback_data=f"set_price_{item_key}")],
            [InlineKeyboardButton(text="📝 Змінити опис / розміри", callback_data=f"set_desc_{item_key}")],
            [InlineKeyboardButton(text=f"🖼 Керувати фото ({photos_count})", callback_data=f"edit_photos_{item_key}")],
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_edit_menu")],
        ]
    )
    await callback.message.edit_text(
        f"Редагування товару: <b>{item['name']}</b>\n"
        f"📸 Фото: <b>{photos_count}</b>\n"
        f"📏 Розпізнані розміри: <b>{sizes_preview}</b>",
        reply_markup=keyboard,
        parse_mode="HTML",
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("edit_photos_"))
async def admin_edit_photos_menu(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    item_key = callback.data.removeprefix("edit_photos_")
    item = PRODUCTS.get(item_key)
    if not item:
        await callback.answer("Товар не знайдено.", show_alert=True)
        return

    photos = extract_file_ids(item)
    buttons = []
    for idx, _ in enumerate(photos):
        buttons.append([
            InlineKeyboardButton(text=f"🗑 Видалити фото №{idx + 1}", callback_data=f"delphoto_{item_key}_{idx}")
        ])
    buttons.append([InlineKeyboardButton(text="➕ Додати фото", callback_data=f"addphoto_{item_key}")])
    buttons.append([InlineKeyboardButton(text="⬅️ Назад до товару", callback_data=f"adm_edit_{item_key}")])

    await callback.message.edit_text(
        f"🖼 <b>Фото товару: {item['name']}</b>\nВсього фото: <b>{len(photos)}</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="HTML",
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("delphoto_"))
async def admin_delete_single_photo(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    rest = callback.data.removeprefix("delphoto_")
    try:
        item_key, idx_str = rest.rsplit("_", 1)
        idx = int(idx_str)
    except ValueError:
        await callback.answer("Помилка індексу фото.", show_alert=True)
        return

    item = PRODUCTS.get(item_key)
    if not item:
        await callback.answer("Товар не знайдено.", show_alert=True)
        return

    photos = extract_file_ids(item)
    if idx < 0 or idx >= len(photos):
        await callback.answer("Фото вже видалено.", show_alert=True)
        return

    photos.pop(idx)
    sync_product_photos(item, photos)
    sync_gsheet({"action": "save_product", "key": item_key, "product": item})
    await callback.answer("✅ Фото видалено!", show_alert=True)

    updated_photos = extract_file_ids(item)
    buttons = []
    for i, _ in enumerate(updated_photos):
        buttons.append([
            InlineKeyboardButton(text=f"🗑 Видалити фото №{i + 1}", callback_data=f"delphoto_{item_key}_{i}")
        ])
    buttons.append([InlineKeyboardButton(text="➕ Додати фото", callback_data=f"addphoto_{item_key}")])
    buttons.append([InlineKeyboardButton(text="⬅️ Назад до товару", callback_data=f"adm_edit_{item_key}")])

    await callback.message.edit_text(
        f"🖼 <b>Фото товару: {item['name']}</b>\nВсього фото: <b>{len(updated_photos)}</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="HTML",
    )

@dp.callback_query(F.data.startswith("addphoto_"))
async def admin_start_add_photos(callback: types.CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    item_key = callback.data.removeprefix("addphoto_")
    if item_key not in PRODUCTS:
        await callback.answer("Товар не знайдено.", show_alert=True)
        return

    await state.update_data(editing_photo_key=item_key, pending_photo_ids=[])
    await callback.message.answer(
        "Надішли одне або кілька нових фото для товару.\n"
        "Коли закінчиш — натисни кнопку нижче або надішли /done:",
        reply_markup=get_finish_photos_keyboard("adm_save_edit_photos", "✅ Зберегти нові фото"),
    )
    await state.set_state(AdminStates.waiting_for_edit_photos)
    await callback.answer()

@dp.message(AdminStates.waiting_for_edit_photos, F.photo)
async def admin_collect_edit_photos(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    photo_file_id = message.photo[-1].file_id
    data = await state.get_data()
    pending = list(data.get("pending_photo_ids") or [])
    if photo_file_id not in pending:
        pending.append(photo_file_id)
    await state.update_data(pending_photo_ids=pending)
    await message.answer(
        f"📸 Додано до черги: <b>{len(pending)}</b> фото. Можна надіслати ще або натиснути «Зберегти нові фото»:",
        reply_markup=get_finish_photos_keyboard("adm_save_edit_photos", "✅ Зберегти нові фото"),
        parse_mode="HTML",
    )

async def finalize_edit_photos(chat_id: int, user_id: int, state: FSMContext):
    data = await state.get_data()
    item_key = data.get("editing_photo_key")
    pending = list(data.get("pending_photo_ids") or [])
    item = PRODUCTS.get(item_key)

    if not item:
        await state.clear()
        await bot.send_message(chat_id, "Товар не знайдено.")
        return

    if not pending:
        await bot.send_message(
            chat_id,
            "⚠️ Ти ще не надіслав жодного нового фото!",
            reply_markup=get_finish_photos_keyboard("adm_save_edit_photos", "✅ Зберегти нові фото"),
        )
        return

    merged_photos = extract_file_ids(item)
    for fid in pending:
        if fid not in merged_photos:
            merged_photos.append(fid)

    sync_product_photos(item, merged_photos)
    sync_gsheet({"action": "save_product", "key": item_key, "product": item})

    lang = get_user_lang(user_id)
    await bot.send_message(
        chat_id,
        f"✅ Додано нових фото: <b>{len(pending)}</b>. Всього фото у товару: <b>{len(merged_photos)}</b>.",
        reply_markup=get_reply_keyboard(user_id, lang),
        parse_mode="HTML",
    )
    await state.clear()

@dp.callback_query(AdminStates.waiting_for_edit_photos, F.data == "adm_save_edit_photos")
async def finish_edit_photos_callback(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await finalize_edit_photos(callback.message.chat.id, callback.from_user.id, state)

@dp.message(AdminStates.waiting_for_edit_photos, Command("done"))
async def finish_edit_photos_cmd(message: types.Message, state: FSMContext):
    await finalize_edit_photos(message.chat.id, message.from_user.id, state)

@dp.callback_query(F.data.startswith("set_price_"))
async def start_change_price(callback: types.CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    item_key = callback.data.removeprefix("set_price_")
    await state.update_data(editing_key=item_key)
    await callback.message.answer("Введи нову ціну (наприклад: <code>2100 грн</code>):", parse_mode="HTML")
    await state.set_state(AdminStates.waiting_for_new_price)
    await callback.answer()

@dp.message(AdminStates.waiting_for_new_price)
async def save_new_price(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    data = await state.get_data()
    key = data.get("editing_key")
    new_price = message.text

    if key in PRODUCTS:
        PRODUCTS[key]["price"] = new_price
        sync_gsheet({"action": "save_product", "key": key, "product": PRODUCTS[key]})
        await message.answer(f"✅ Ціну успішно змінено на <b>{new_price}</b>!", parse_mode="HTML")

    await state.clear()

@dp.callback_query(F.data.startswith("set_desc_"))
async def start_change_desc(callback: types.CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    item_key = callback.data.removeprefix("set_desc_")
    await state.update_data(editing_key=item_key)
    await callback.message.answer("Введи новий повний опис та розміри для товару:", parse_mode="HTML")
    await state.set_state(AdminStates.waiting_for_new_desc)
    await callback.answer()

@dp.message(AdminStates.waiting_for_new_desc)
async def save_new_desc(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    data = await state.get_data()
    key = data.get("editing_key")
    new_desc = message.text

    if key in PRODUCTS:
        PRODUCTS[key]["desc"] = new_desc
        sync_gsheet({"action": "save_product", "key": key, "product": PRODUCTS[key]})
        detected = extract_sizes_from_desc(new_desc)
        sizes_info = f"\n📏 Розпізнані розміри для кнопок: <b>{', '.join(detected)}</b>" if detected else ""
        await message.answer(f"✅ Опис та розміри успішно оновлено!{sizes_info}", parse_mode="HTML")

    await state.clear()

@dp.callback_query(F.data == "adm_add_item")
async def start_add_item(callback: types.CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return
    await callback.message.answer("Введи унікальний системний ключ англійською (наприклад: <code>cargo_pants</code>):", parse_mode="HTML")
    await state.set_state(AdminStates.waiting_for_add_key)
    await callback.answer()

@dp.message(AdminStates.waiting_for_add_key)
async def add_item_key(message: types.Message, state: FSMContext):
    await state.update_data(new_key=message.text.strip())
    await message.answer("Введи назву товару (наприклад: <i>Штани Карго</i>):", parse_mode="HTML")
    await state.set_state(AdminStates.waiting_for_add_name)

@dp.message(AdminStates.waiting_for_add_name)
async def add_item_name(message: types.Message, state: FSMContext):
    await state.update_data(new_name=message.text)
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="👖 Штани", callback_data="addcat_pants")],
            [InlineKeyboardButton(text="🧥 Кофти / Худі", callback_data="addcat_hoodies")],
            [InlineKeyboardButton(text="🧥 Пуханы", callback_data="addcat_puffers")],
            [InlineKeyboardButton(text="👟 Кросівки", callback_data="addcat_sneakers")],
            [InlineKeyboardButton(text="👕 Футболки", callback_data="addcat_tshirts")],
            [InlineKeyboardButton(text="🕶 Аксесуари", callback_data="addcat_accessories")],
        ]
    )
    await message.answer("Обери розділ каталогу для цієї речі:", reply_markup=keyboard)
    await state.set_state(AdminStates.waiting_for_add_category)

@dp.callback_query(AdminStates.waiting_for_add_category, F.data.startswith("addcat_"))
async def add_item_category(callback: types.CallbackQuery, state: FSMContext):
    cat = callback.data.split("_")[1]
    await state.update_data(new_category=cat)
    await callback.message.edit_text("Введи ціну товару (наприклад: <code>2500 грн</code>):", parse_mode="HTML")
    await state.set_state(AdminStates.waiting_for_add_price)
    await callback.answer()

@dp.message(AdminStates.waiting_for_add_price)
async def add_item_price(message: types.Message, state: FSMContext):
    await state.update_data(new_price=message.text)
    await message.answer("Введи повний опис та розміри товару:")
    await state.set_state(AdminStates.waiting_for_add_desc)

@dp.message(AdminStates.waiting_for_add_desc)
async def add_item_desc(message: types.Message, state: FSMContext):
    desc_text = message.text or ""
    detected = extract_sizes_from_desc(desc_text)
    sizes_hint = (
        f"\n📏 Автоматично розпізнані розміри: <b>{', '.join(detected)}</b>"
        if detected
        else "\nℹ️ Розміри не знайдено (кнопка «Купити» додаватиме товар без вибору розміру)."
    )
    await state.update_data(new_desc=desc_text, new_photo_ids=[])
    await message.answer(
        f"Надішли одне або кілька фото товару (можна по черзі або альбомом).\n"
        f"Коли закінчиш — натисни кнопку нижче або надішли /done:{sizes_hint}",
        reply_markup=get_finish_photos_keyboard(),
        parse_mode="HTML",
    )
    await state.set_state(AdminStates.waiting_for_add_photo)

@dp.message(AdminStates.waiting_for_add_photo, F.photo)
async def add_item_photo(message: types.Message, state: FSMContext):
    photo_file_id = message.photo[-1].file_id
    data = await state.get_data()
    photo_ids = list(data.get("new_photo_ids") or [])
    if photo_file_id not in photo_ids:
        photo_ids.append(photo_file_id)
    await state.update_data(new_photo_ids=photo_ids)
    await message.answer(
        f"📸 Додано фото №{len(photo_ids)}. Можна скинути ще або натиснути «Готово»:",
        reply_markup=get_finish_photos_keyboard(),
    )

async def finalize_new_product(chat_id: int, user_id: int, state: FSMContext):
    data = await state.get_data()
    key = data.get("new_key")
    photo_ids = list(data.get("new_photo_ids") or [])

    if not photo_ids:
        await bot.send_message(
            chat_id,
            "⚠️ Ти ще не надіслав жодного фото! Скинь хоча б одне фото або натисни «Готово» після відправки.",
            reply_markup=get_finish_photos_keyboard(),
        )
        return

    new_product = {
        "name": data.get("new_name"),
        "price": data.get("new_price"),
        "category": data.get("new_category"),
        "desc": data.get("new_desc"),
        "file_id": photo_ids[0],
        "file_ids": photo_ids,
    }
    sync_product_photos(new_product, photo_ids)
    PRODUCTS[key] = new_product
    sync_gsheet({"action": "save_product", "key": key, "product": new_product})

    lang = get_user_lang(user_id)
    await bot.send_message(
        chat_id,
        f"✅ Новий товар додано (фото: <b>{len(photo_ids)}</b>)!",
        reply_markup=get_reply_keyboard(user_id, lang),
        parse_mode="HTML",
    )
    await state.clear()

@dp.callback_query(AdminStates.waiting_for_add_photo, F.data == "adm_finish_photos")
async def finish_add_item_photos_callback(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await finalize_new_product(callback.message.chat.id, callback.from_user.id, state)

@dp.message(AdminStates.waiting_for_add_photo, Command("done"))
async def finish_add_item_photos_cmd(message: types.Message, state: FSMContext):
    await finalize_new_product(message.chat.id, message.from_user.id, state)

@dp.callback_query(F.data == "admin_back")
async def admin_back(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    lang = get_user_lang(callback.from_user.id)
    await callback.message.edit_text("⚙️ Панель адміністратора DripZone:", reply_markup=get_admin_main_keyboard(lang))
    await callback.answer()

async def main():
    flask_thread = threading.Thread(target=run_flask)
    flask_thread.daemon = True
    flask_thread.start()

    ping_thread = threading.Thread(target=self_ping)
    ping_thread.daemon = True
    ping_thread.start()

    await notify_users_after_restart()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
