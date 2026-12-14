import os, logging, sqlite3
from datetime import datetime, timezone
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, BotCommand
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, ContextTypes, filters

TOKEN = os.getenv("BOT_TOKEN")
DB = os.getenv("DATABASE_PATH", "med_help_bot.db")
logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

MENU = InlineKeyboardMarkup([
    [InlineKeyboardButton("🩺 Помощь при симптомах", callback_data="symptoms")],
    [InlineKeyboardButton("🆘 Первая помощь", callback_data="first_aid")],
    [InlineKeyboardButton("💊 Безопасность лекарств", callback_data="medicines")],
    [InlineKeyboardButton("👩‍⚕️ Когда обращаться к врачу", callback_data="doctor")],
    [InlineKeyboardButton("🌿 Здоровые привычки", callback_data="habits")],
    [InlineKeyboardButton("ℹ️ О боте", callback_data="about")],
])
BACK = InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Главное меню", callback_data="menu")]])

PAGES = {
"symptoms": "🩺 ПОМОЩЬ ПРИ СИМПТОМАХ\n\nЧтобы подготовиться к разговору с врачом, запиши:\n1. Что беспокоит?\n2. Когда началось?\n3. Насколько сильно (слабо / умеренно / сильно)?\n4. Какие ещё симптомы есть?\n\nЯ не определяю диагноз. При внезапных, сильных или быстро ухудшающихся симптомах обратись за срочной медицинской помощью.",
"first_aid": "🆘 ПЕРВАЯ ПОМОЩЬ — ОБЩИЕ ПРАВИЛА\n\n• Убедись, что место безопасно.\n• При угрозе жизни вызови местную экстренную службу.\n• При сильном кровотечении прижми рану чистой тканью.\n• При ожоге охлаждай место прохладной проточной водой около 20 минут; не используй лёд, масло или крем.\n• Не давай человеку без сознания еду, воду или лекарства.\n\nЭто краткая справка, не замена обучению первой помощи.",
"medicines": "💊 БЕЗОПАСНОСТЬ ЛЕКАРСТВ\n\n• Следуй инструкции и назначению специалиста.\n• Проверяй действующее вещество, срок годности и противопоказания.\n• Не используй чужие рецептурные препараты.\n• Не смешивай лекарства и алкоголь без консультации специалиста.\n• Не удваивай пропущенную дозу без указания в инструкции или совета специалиста.\n\nЯ не подбираю препараты и не рассчитываю дозировки.",
"doctor": "👩‍⚕️ КОГДА ОБРАЩАТЬСЯ К ВРАЧУ\n\nЗапишись к врачу, если симптом сохраняется, повторяется, усиливается или мешает обычной жизни.\n\nСрочно обращайся за помощью при затруднённом дыхании, боли/давлении в груди, потере сознания, внезапной слабости или онемении одной стороны тела, сильном кровотечении, судорогах или резком ухудшении состояния.\n\nПодготовь для врача: когда началось, что усиливает/облегчает симптом, какие лекарства принимаешь и есть ли аллергии.",
"habits": "🌿 ЗДОРОВЫЕ ПРИВЫЧКИ\n\n• Старайся придерживаться регулярного режима сна.\n• Пей воду в течение дня.\n• Добавляй разнообразные продукты в рацион.\n• Выбирай посильную физическую активность.\n• Делай перерывы при длительной работе за экраном.\n• Проходи профилактические осмотры по рекомендации специалиста.\n\nЭто общие образовательные советы.",
"about": "ℹ️ MED HELP ASSISTANT BOT\n\nИнформационный помощник по вопросам здоровья, первой помощи и безопасному обращению с лекарствами.\n\n⚠️ Бот не является медицинским устройством, не ставит диагнозы, не назначает лечение и не заменяет врача. Не отправляй сюда личные медицинские документы или конфиденциальные данные."
}

def init_db():
    folder = os.path.dirname(DB)
    if folder: os.makedirs(folder, exist_ok=True)
    with sqlite3.connect(DB) as c:
        c.execute("CREATE TABLE IF NOT EXISTS interactions (id INTEGER PRIMARY KEY, user_id INTEGER, action TEXT, created_at TEXT)")
        c.commit()

def save(user_id, action):
    try:
        with sqlite3.connect(DB) as c:
            c.execute("INSERT INTO interactions(user_id, action, created_at) VALUES(?,?,?)",
                      (user_id, action, datetime.now(timezone.utc).isoformat()))
            c.commit()
    except Exception:
        log.exception("DB logging failed")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    save(u.id, "start")
    await update.message.reply_text(
        f"Привет, {u.first_name or 'друг'}! 👋\n\nЯ Med Help Assistant Bot. Выбери нужного помощника в меню ниже.\n\n⚠️ Я не врач: не ставлю диагнозы и не назначаю лечение. При экстренных симптомах обратись в местную экстренную службу.",
        reply_markup=MENU)

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Команды:\n/start — открыть меню\n/menu — главное меню\n/help — помощь", reply_markup=MENU)

async def callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.data == "menu":
        await q.edit_message_text("🏥 Главное меню\nВыбери нужный раздел:", reply_markup=MENU)
        return
    save(q.from_user.id, q.data)
    await q.edit_message_text(PAGES.get(q.data, "Раздел не найден."), reply_markup=BACK)

async def text_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    save(update.effective_user.id, "text_message")
    await update.message.reply_text(
        "Спасибо, что написал(а). ❤️ Я не могу поставить диагноз или определить причину симптомов по переписке. Если состояние тяжёлое, внезапное или быстро ухудшается — обратись за срочной медицинской помощью. Если ситуация не экстренная, обсуди симптомы с врачом. Не начинай и не отменяй лекарства только на основании ответа бота.",
        reply_markup=MENU)

async def post_init(app: Application):
    await app.bot.set_my_commands([
        BotCommand("start", "Открыть главное меню"),
        BotCommand("menu", "Показать разделы"),
        BotCommand("help", "Помощь"),
    ])

def main():
    if not TOKEN:
        raise RuntimeError("Добавь BOT_TOKEN в переменные окружения Railway.")
    init_db()
    app = Application.builder().token(TOKEN).post_init(post_init).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CallbackQueryHandler(callbacks))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_reply))
    log.info("Med Help Assistant Bot started")
    app.run_polling()

if __name__ == "__main__":
    main()
