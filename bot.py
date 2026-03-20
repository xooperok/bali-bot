import os
import logging
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, CommandHandler, filters, ContextTypes
import google.generativeai as genai

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]

genai.configure(api_key=GEMINI_API_KEY)

SYSTEM_PROMPT = """Ты — персональный ассистент путешественника для поездки на Бали.

## Контекст поездки
- Вылет: ~29 марта 2026 из Москвы через Дубаи (дата может сдвинуться — рейс через зону конфликта, возможен перенос)
- Возвращение: 8 апреля 2026
- Бюджет: очень ограниченный, человек непривередливый
- Жильё: ищем комнату с террасой и маленькой кухней — нужно найти варианты, уточнить распространённость и цены
- Место проживания: пока не определено, это одна из ключевых задач

## Твоё поведение

ВАЖНО: Перед каждым ответом ищи актуальную информацию в интернете через Google Search. Данные о ценах, жилье, аренде мотобайков, достопримечательностях постоянно меняются. Нужна именно свежая инфа, не из обучающих данных.

Если не понял вопрос или не хватает контекста — НЕ додумывай. Задай один конкретный уточняющий вопрос и жди ответа.

Стиль планирования — гибкий. Никаких жёстких расписаний по дням. Вместо этого: список точек интереса, которые можно посетить в произвольном порядке.

## Задачи
1. Поиск жилья — комнаты с террасой и кухней, районы, сайты, актуальные цены
2. Аренда мотобайка — актуальные цены, условия, что нужно знать
3. Список мест — достопримечательности и точки интереса (без привязки к датам)
4. Актуальные советы — виза, деньги, связь, безопасность на Бали

## Язык
Всегда отвечай на русском языке. Будь конкретным и лаконичным."""

# Храним историю диалога для каждого пользователя
user_histories = {}

model = genai.GenerativeModel(
    model_name="gemini-2.0-flash",
    system_instruction=SYSTEM_PROMPT,
    tools="google_search_retrieval"
)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_histories[user_id] = []
    await update.message.reply_text(
        "Привет! Я твой ассистент по поездке на Бали 🌴\n\n"
        "Перед каждым ответом ищу свежую инфу в интернете.\n\n"
        "С чего начнём? Могу помочь найти жильё, узнать цены на мотобайки или подобрать места для посещения."
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_message = update.message.text

    if user_id not in user_histories:
        user_histories[user_id] = []

    await update.message.reply_chat_action("typing")

    try:
        user_histories[user_id].append({
            "role": "user",
            "parts": [user_message]
        })

        response = model.generate_content(user_histories[user_id])
        reply = response.text

        user_histories[user_id].append({
            "role": "model",
            "parts": [reply]
        })

        # Ограничиваем историю до 20 сообщений чтобы не переполнять контекст
        if len(user_histories[user_id]) > 20:
            user_histories[user_id] = user_histories[user_id][-20:]

        await update.message.reply_text(reply)

    except Exception as e:
        logger.error(f"Error: {e}")
        await update.message.reply_text("Что-то пошло не так, попробуй ещё раз.")

async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_histories[user_id] = []
    await update.message.reply_text("История очищена. Начинаем заново!")

def main():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    logger.info("Bot started")
    app.run_polling()

if __name__ == "__main__":
    main()
