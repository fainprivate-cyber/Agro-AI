import os
import logging
import requests
from bs4 import BeautifulSoup
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-1.5-flash:generateContent?key=" + GEMINI_API_KEY
)

# ─── Проверенные СНГ сайты по птицеводству ────────────────────────────────────
TRUSTED_SITES = [
    "fermer.ru",
    "gurukuru.ru",
    "forum.pticevod.com",
    "ferma.expert",
    "svoefermerstvo.ru",
    "vhoz.ru",
    "prokur.ru",
    "infofermer.ru",
    "agroexpert.kz",
    "dachnayazhizn.ru",
]

SYSTEM_PROMPT = """Ты — эксперт-консультант по птицеводству с 20-летним опытом.
Специализируешься на индюках, курах, гусях, утках и других домашних птицах.
Тебе дают контекст из проверенных СНГ-сайтов по птицеводству.
Используй этот контекст как основу ответа, дополняй своими знаниями.
Отвечай кратко, практично, с конкретными цифрами где нужно.
Если вопрос не по птицеводству — вежливо направь обратно к теме.
Отвечай на том языке, на котором пишет пользователь."""

# ─── Поиск через DuckDuckGo по доверенным сайтам ─────────────────────────────
def search_poultry_sites(query: str) -> str:
    """Ищет по топ-10 СНГ сайтам через DuckDuckGo и возвращает текст результатов."""
    site_filter = " OR ".join([f"site:{s}" for s in TRUSTED_SITES])
    full_query = f"{query} ({site_filter})"

    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; PoultryBot/1.0)"
    }

    try:
        # DuckDuckGo HTML search
        resp = requests.get(
            "https://html.duckduckgo.com/html/",
            params={"q": full_query, "kl": "ru-ru"},
            headers=headers,
            timeout=10
        )
        soup = BeautifulSoup(resp.text, "html.parser")
        results = soup.find_all("a", class_="result__snippet")

        snippets = []
        links = soup.find_all("a", class_="result__url")

        for i, (snippet, link) in enumerate(zip(results[:5], links[:5])):
            url = link.get_text(strip=True)
            text = snippet.get_text(strip=True)
            if text:
                snippets.append(f"[{url}]\n{text}")

        if snippets:
            return "\n\n".join(snippets)

    except Exception as e:
        logger.error(f"DuckDuckGo search error: {e}")

    return ""

def fetch_page_text(url: str, max_chars: int = 2000) -> str:
    """Скачивает страницу и извлекает основной текст."""
    try:
        if not url.startswith("http"):
            url = "https://" + url
        resp = requests.get(url, timeout=8, headers={
            "User-Agent": "Mozilla/5.0 (compatible; PoultryBot/1.0)"
        })
        soup = BeautifulSoup(resp.text, "html.parser")
        # Убираем навигацию, скрипты, стили
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()
        text = soup.get_text(separator=" ", strip=True)
        # Берём первые max_chars символов
        return text[:max_chars]
    except Exception as e:
        logger.error(f"Fetch error for {url}: {e}")
        return ""

def ask_gemini(user_text: str, context: str = "") -> str:
    """Отправляет запрос в Gemini с контекстом из сайтов."""
    if context:
        prompt = (
            f"Контекст из проверенных птицеводческих сайтов СНГ:\n"
            f"---\n{context}\n---\n\n"
            f"Вопрос пользователя: {user_text}"
        )
    else:
        prompt = user_text

    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"maxOutputTokens": 800, "temperature": 0.7}
    }
    try:
        r = requests.post(GEMINI_URL, json=payload, timeout=30)
        r.raise_for_status()
        data = r.json()
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        logger.error(f"Gemini error: {e}")
        return "⚠️ Ошибка при обращении к AI. Попробуй ещё раз."

# ─── Статичные разделы ────────────────────────────────────────────────────────
KNOWLEDGE = {
    "incubation": {
        "title": "🥚 Инкубация",
        "sections": {
            "turkey": (
                "🦃 *Инкубация яиц индюка*\n\n"
                "• Срок: *28 дней*\n"
                "• Температура: *37.8°C* (1–25 день), *37.5°C* (26–28 день)\n"
                "• Влажность: *60–65%* (1–25 день), *70–75%* (26–28 день)\n"
                "• Переворот: каждые *2–4 часа* до 25-го дня\n"
                "• Овоскопирование: 8-й, 14-й, 24-й день\n"
                "• На 25-й день — стоп переворот, поднять влажность"
            ),
            "chicken": (
                "🐔 *Инкубация куриных яиц*\n\n"
                "• Срок: *21 день*\n"
                "• Температура: *37.8°C* (1–18 день), *37.5°C* (19–21 день)\n"
                "• Влажность: *55–60%* (1–18 день), *65–70%* (19–21 день)\n"
                "• Переворот: каждые *3–4 часа* до 18-го дня\n"
                "• Овоскопирование: 7-й, 14-й, 18-й день"
            ),
        },
        "menu": [
            ("🦃 Индюк (28 дней)", "incubation:turkey"),
            ("🐔 Курица (21 день)", "incubation:chicken"),
            ("🤖 Спросить AI", "ai_mode"),
        ]
    },
    "chicks": {
        "title": "🐣 Выращивание птенцов",
        "sections": {
            "turkey_poult": (
                "🦃 *Индюшата — уход*\n\n"
                "*0–3 дня:* брудер 37–38°C, желток + творог + вода с глюкозой\n"
                "*3–7 дней:* ПК-5 или стартер, 35°C, свет 23 часа\n"
                "*1–4 недели:* снижать на 3°C каждую неделю\n"
                "*С 3–4 недель:* выгул при >20°C\n\n"
                "⚠️ Сквозняки и сырость — главные враги индюшат!"
            ),
            "spraddle": (
                "🦵 *Шпагат (раздвоение ног)*\n\n"
                "Причина: скользкий пол + нехватка B2\n\n"
                "Лечение:\n"
                "1. Стяжка лейкопластырем 1–1.5 см между ног\n"
                "2. Нескользящий пол (бумага, резина)\n"
                "3. Чиктоник 1 мл/л воды 5–7 дней\n"
                "4. Перевязывать каждые 2–3 дня\n\n"
                "Эффект через 5–10 дней ✅"
            ),
        },
        "menu": [
            ("🦃 Индюшата — уход", "chicks:turkey_poult"),
            ("🦵 Шпагат у птенцов", "chicks:spraddle"),
            ("🤖 Спросить AI", "ai_mode"),
        ]
    },
    "feeding": {
        "title": "🌾 Кормление",
        "sections": {
            "turkey_adult": (
                "🦃 *Кормление взрослых индюков*\n\n"
                "*Племенное стадо:*\n"
                "• 350–400 г/день, белок 16–18%\n"
                "• Кальций 2.5–3% (ракушняк отдельно)\n\n"
                "*На откорм:*\n"
                "• 0–8 нед: белок 28% (стартер)\n"
                "• 8–16 нед: белок 22% (ростовой)\n"
                "• 16+ нед: белок 16–18% (финишер)\n\n"
                "Вода: 0.5 л/птицу/день минимум"
            ),
        },
        "menu": [
            ("🦃 Взрослые индюки", "feeding:turkey_adult"),
            ("🤖 Спросить AI", "ai_mode"),
        ]
    },
    "diseases": {
        "title": "💊 Болезни",
        "sections": {
            "common": (
                "⚠️ *Частые болезни*\n\n"
                "*Гистомоноз* (только индюки!)\n"
                "Жёлтый понос, почернение головы\n"
                "→ Метронидазол 25 мг/кг, 5 дней\n"
                "⚠️ Никогда не держи с курами!\n\n"
                "*Микоплазмоз*\n"
                "Хрипы, выделения из носа\n"
                "→ Тиамулин / Тилозин / Энрофлоксацин\n\n"
                "*Кокцидиоз*\n"
                "Понос с кровью, вялость\n"
                "→ Байкокс 2.5% (1 мл/л воды)\n\n"
                "*Аспергиллёз*\n"
                "Затруднённое дыхание\n"
                "→ Нистатин + вентиляция"
            ),
        },
        "menu": [
            ("⚠️ Частые болезни", "diseases:common"),
            ("🤖 Спросить AI", "ai_mode"),
        ]
    },
    "lighting": {
        "title": "💡 Освещение",
        "sections": {
            "breeding": (
                "💡 *Световой режим для несушек*\n\n"
                "• Световой день: *14–16 часов*\n"
                "• Интенсивность: *20–40 люкс*\n"
                "• Увеличивать постепенно: 8→16 часов за 4–6 недель\n"
                "• Красный спектр лучше стимулирует яйцекладку\n\n"
                "Начинай за 6–8 недель до нужной даты яйцекладки 📅"
            ),
        },
        "menu": [
            ("💡 Режим для несушек", "lighting:breeding"),
            ("🤖 Спросить AI", "ai_mode"),
        ]
    },
}

# ─── Keyboards ────────────────────────────────────────────────────────────────
def main_menu_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🥚 Инкубация", callback_data="menu:incubation")],
        [InlineKeyboardButton("🐣 Выращивание птенцов", callback_data="menu:chicks")],
        [InlineKeyboardButton("🌾 Кормление", callback_data="menu:feeding")],
        [InlineKeyboardButton("💊 Болезни и лечение", callback_data="menu:diseases")],
        [InlineKeyboardButton("💡 Освещение", callback_data="menu:lighting")],
        [InlineKeyboardButton("🤖 AI-консультант", callback_data="ai_mode")],
    ])

def section_keyboard(topic_key):
    topic = KNOWLEDGE[topic_key]
    buttons = [[InlineKeyboardButton(label, callback_data=data)] for label, data in topic["menu"]]
    buttons.append([InlineKeyboardButton("◀️ Главное меню", callback_data="main_menu")])
    return InlineKeyboardMarkup(buttons)

def back_keyboard(topic_key):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("◀️ Назад", callback_data=f"menu:{topic_key}")],
        [InlineKeyboardButton("🏠 Главное меню", callback_data="main_menu")],
    ])

# ─── Handlers ─────────────────────────────────────────────────────────────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["ai_mode"] = False
    await update.message.reply_text(
        "👋 Привет! Я бот-консультант по птицеводству.\n\n"
        "📚 В меню — готовые шпаргалки\n"
        "🤖 AI-консультант ищет ответы на живых СНГ-сайтах по птицеводству",
        reply_markup=main_menu_keyboard(),
        parse_mode="Markdown"
    )

async def menu_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["ai_mode"] = False
    await update.message.reply_text(
        "🏠 *Главное меню*",
        reply_markup=main_menu_keyboard(),
        parse_mode="Markdown"
    )

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "main_menu":
        context.user_data["ai_mode"] = False
        await query.edit_message_text(
            "🏠 *Главное меню*",
            reply_markup=main_menu_keyboard(),
            parse_mode="Markdown"
        )
    elif data.startswith("menu:"):
        topic_key = data.split(":")[1]
        topic = KNOWLEDGE[topic_key]
        await query.edit_message_text(
            f"*{topic['title']}*\n\nВыбери подраздел:",
            reply_markup=section_keyboard(topic_key),
            parse_mode="Markdown"
        )
    elif ":" in data and not data.startswith("menu:"):
        topic_key, section_key = data.split(":", 1)
        if topic_key in KNOWLEDGE and section_key in KNOWLEDGE[topic_key]["sections"]:
            text = KNOWLEDGE[topic_key]["sections"][section_key]
            await query.edit_message_text(
                text,
                reply_markup=back_keyboard(topic_key),
                parse_mode="Markdown"
            )
    elif data == "ai_mode":
        context.user_data["ai_mode"] = True
        await query.edit_message_text(
            "🤖 *AI-консультант*\n\n"
            "Задавай любой вопрос — я найду ответ на проверенных СНГ-сайтах:\n"
            "fermer.ru, gurukuru.ru, forum.pticevod.com и других.\n\n"
            "/menu — вернуться в меню",
            parse_mode="Markdown"
        )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get("ai_mode"):
        await update.message.reply_text(
            "Выбери раздел или нажми *🤖 AI-консультант*",
            reply_markup=main_menu_keyboard(),
            parse_mode="Markdown"
        )
        return

    user_text = update.message.text.strip()
    await update.message.chat.send_action("typing")

    # Ищем по проверенным сайтам
    context_text = search_poultry_sites(user_text)

    answer = ask_gemini(user_text, context_text)
    footer = "\n\n─────\n🔍 Источники: fermer.ru, gurukuru.ru и др.\n/menu — меню"
    await update.message.reply_text(answer + footer)

# ─── Main ─────────────────────────────────────────────────────────────────────
def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", menu_command))
    app.add_handler(CallbackQueryHandler(handle_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    logger.info("Bot started with live search...")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
