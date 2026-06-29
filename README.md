# 🦃 Poultry Bot — Бот по птицеводству

Telegram-бот с меню по птицеводству + AI-консультант на базе **Google Gemini (бесплатно, без карты)**.

## Что умеет бот

- 🥚 Инкубация (индюки, куры)
- 🐣 Выращивание птенцов
- 🌾 Кормление взрослой птицы
- 💊 Болезни и лечение
- 💡 Световые режимы для несушек
- 🤖 AI-консультант — отвечает на любой вопрос по птицеводству

---

## Деплой на Railway (бесплатно, без карты)

### Шаг 1 — Создать Telegram бота
1. Открой @BotFather в Telegram
2. Напиши `/newbot` и следуй инструкциям
3. Скопируй токен (формат: `123456789:AAF...`)

### Шаг 2 — Получить Gemini API ключ (бесплатно, без карты!)
1. Зайди на https://aistudio.google.com/apikey
2. Войди через Google аккаунт
3. Нажми "Create API key" → скопируй ключ

### Шаг 3 — Загрузить на GitHub
1. Создай новый репозиторий на github.com
2. Загрузи файлы: `bot.py`, `requirements.txt`, `Procfile`

### Шаг 4 — Деплой на Railway
1. Зайди на railway.app (можно войти через GitHub)
2. New Project → Deploy from GitHub repo → выбери репозиторий
3. Settings → Variables → добавь:
   - `TELEGRAM_TOKEN` = токен от BotFather
   - `GEMINI_API_KEY` = ключ от Google AI Studio
4. Deploy! Бот запустится автоматически.

---

## Локальный запуск (для теста)

```bash
pip install -r requirements.txt
export TELEGRAM_TOKEN="твой_токен"
export GEMINI_API_KEY="твой_ключ"
python bot.py
```
