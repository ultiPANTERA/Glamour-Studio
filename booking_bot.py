import logging
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes, ConversationHandler
)

# ─────────────────────────────────────────────
#  НАСТРОЙКИ
# ─────────────────────────────────────────────
BOT_TOKEN = "8653968032:AAEyTHI_8BUVfVSDf9Dy2f0zxC-DjY_gdWI"          # Вставьте токен от @BotFather
ADMIN_CHAT_ID = 5434324361               # Вставьте ваш Telegram ID (@userinfobot)

BUSINESS_NAME = "Glamour Studio"
BUSINESS_PHONE = "+996 700 123 456"

SERVICES = {
    "💇 Стрижка и укладка": "600 сом",
    "💅 Маникюр классический": "700 сом",
    "💅 Маникюр с покрытием": "1 100 сом",
    "🎨 Окрашивание волос": "2 800 сом",
    "💆 Массаж лица": "1 300 сом",
    "✨ Чистка кожи лица": "1 600 сом",
    "👁 Оформление бровей": "500 сом",
}

TIME_SLOTS = [
    "09:00", "10:00", "11:00", "12:00",
    "13:00", "14:00", "15:00", "16:00",
    "17:00", "18:00", "19:00",
]

CHOOSE_SERVICE, CHOOSE_DATE, CHOOSE_TIME, ENTER_NAME, ENTER_PHONE, CONFIRM = range(6)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def get_next_days(n=7):
    days = []
    d = datetime.now()
    while len(days) < n:
        d += timedelta(days=1)
        if d.weekday() < 6:
            days.append(d)
    return days

def format_date(dt: datetime) -> str:
    months = ["янв","фев","мар","апр","май","июн","июл","авг","сен","окт","ноя","дек"]
    days   = ["Пн","Вт","Ср","Чт","Пт","Сб","Вс"]
    return f"{days[dt.weekday()]} {dt.day} {months[dt.month-1]}"


async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📅 Записаться", callback_data="book")],
        [InlineKeyboardButton("📋 Мои записи", callback_data="my_bookings")],
        [InlineKeyboardButton("📞 Контакты",   callback_data="contacts")],
        [InlineKeyboardButton("❓ Помощь",      callback_data="help")],
    ]
    await update.message.reply_text(
        f"👋 Добро пожаловать в *{BUSINESS_NAME}*!\n\n"
        "Мы — студия красоты в самом сердце Бишкека.\n"
        "Запишитесь онлайн за 1 минуту 👇",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )


async def book_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    buttons = [[InlineKeyboardButton(f"{s}  —  {p}", callback_data=f"svc_{s}")]
               for s, p in SERVICES.items()]
    buttons.append([InlineKeyboardButton("🔙 Назад", callback_data="back_main")])
    await query.edit_message_text(
        "🛎 *Выберите услугу:*",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )
    return CHOOSE_SERVICE


async def choose_service(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    service = query.data.replace("svc_", "")
    ctx.user_data["service"] = service
    days = get_next_days(7)
    buttons = [[InlineKeyboardButton(format_date(d), callback_data=f"date_{d.strftime('%Y-%m-%d')}")]
               for d in days]
    buttons.append([InlineKeyboardButton("🔙 Назад", callback_data="book")])
    await query.edit_message_text(
        f"✅ Услуга: *{service}*\n\n📆 *Выберите дату:*",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )
    return CHOOSE_DATE


async def choose_date(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    date_str = query.data.replace("date_", "")
    ctx.user_data["date"] = date_str
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    times = TIME_SLOTS
    rows = [times[i:i+3] for i in range(0, len(times), 3)]
    buttons = [[InlineKeyboardButton(t, callback_data=f"time_{t}") for t in row] for row in rows]
    buttons.append([InlineKeyboardButton("🔙 Назад", callback_data=f"svc_{ctx.user_data['service']}")])
    await query.edit_message_text(
        f"✅ Услуга: *{ctx.user_data['service']}*\n"
        f"✅ Дата: *{format_date(dt)}*\n\n"
        "🕐 *Выберите время:*",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )
    return CHOOSE_TIME


async def choose_time(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    ctx.user_data["time"] = query.data.replace("time_", "")
    await query.edit_message_text(
        f"✅ Услуга: *{ctx.user_data['service']}*\n"
        f"✅ Дата: *{ctx.user_data['date']}*\n"
        f"✅ Время: *{ctx.user_data['time']}*\n\n"
        "👤 *Введите ваше имя:*",
        parse_mode="Markdown"
    )
    return ENTER_NAME


async def enter_name(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data["name"] = update.message.text.strip()
    keyboard = [[KeyboardButton("📱 Отправить номер", request_contact=True)]]
    await update.message.reply_text(
        "📞 *Введите номер телефона* или нажмите кнопку ниже:",
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True),
        parse_mode="Markdown"
    )
    return ENTER_PHONE


async def enter_phone(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.message.contact:
        phone = update.message.contact.phone_number
    else:
        phone = update.message.text.strip()
    ctx.user_data["phone"] = phone
    d = ctx.user_data
    dt = datetime.strptime(d["date"], "%Y-%m-%d")
    price = SERVICES.get(d["service"], "—")
    buttons = [
        [InlineKeyboardButton("✅ Подтвердить запись", callback_data="confirm_yes")],
        [InlineKeyboardButton("❌ Отменить",            callback_data="confirm_no")],
    ]
    await update.message.reply_text(
        "📋 *Проверьте данные вашей записи:*\n\n"
        f"🛎 Услуга:  *{d['service']}*\n"
        f"💰 Цена:    *{price}*\n"
        f"📆 Дата:    *{format_date(dt)}*\n"
        f"🕐 Время:   *{d['time']}*\n"
        f"👤 Имя:     *{d['name']}*\n"
        f"📞 Телефон: *{phone}*",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )
    return CONFIRM


async def confirm_booking(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data == "confirm_no":
        await query.edit_message_text("❌ Запись отменена. Нажмите /start чтобы начать заново.")
        return ConversationHandler.END
    d = ctx.user_data
    dt = datetime.strptime(d["date"], "%Y-%m-%d")
    price = SERVICES.get(d["service"], "—")
    try:
        await ctx.bot.send_message(
            chat_id=ADMIN_CHAT_ID,
            text=f"🔔 *Новая запись!*\n\n"
                 f"🛎 Услуга:  {d['service']}\n"
                 f"💰 Цена:    {price}\n"
                 f"📆 Дата:    {format_date(dt)}\n"
                 f"🕐 Время:   {d['time']}\n"
                 f"👤 Клиент:  {d['name']}\n"
                 f"📞 Телефон: {d['phone']}",
            parse_mode="Markdown"
        )
    except Exception as e:
        logger.warning(f"Не удалось уведомить администратора: {e}")
    await query.edit_message_text(
        f"🎉 *Вы записаны!*\n\n"
        f"🛎 {d['service']}  —  {price}\n"
        f"📆 {format_date(dt)} в {d['time']}\n\n"
        f"Ждём вас! По вопросам: {BUSINESS_PHONE}\n\n"
        "Нажмите /start чтобы вернуться в меню.",
        parse_mode="Markdown"
    )
    ctx.user_data.clear()
    return ConversationHandler.END


async def contacts(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = [[InlineKeyboardButton("🔙 В меню", callback_data="back_main")]]
    await query.edit_message_text(
        f"📞 *{BUSINESS_NAME}*\n\n"
        f"📱 Телефон: {BUSINESS_PHONE}\n"
        "📍 Адрес: ул. Чуй 123, Бишкек\n"
        "🕐 Режим работы: Пн–Сб 09:00–20:00\n"
        "📸 Instagram: @glamour.bishkek",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def help_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = [[InlineKeyboardButton("🔙 В меню", callback_data="back_main")]]
    await query.edit_message_text(
        "❓ *Как записаться:*\n\n"
        "1. Нажмите «Записаться»\n"
        "2. Выберите услугу\n"
        "3. Выберите дату и время\n"
        "4. Введите имя и телефон\n"
        "5. Подтвердите запись\n\n"
        "Мы пришлём напоминание за день до визита.\n"
        f"Вопросы: {BUSINESS_PHONE}",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def my_bookings(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = [[InlineKeyboardButton("🔙 В меню", callback_data="back_main")]]
    await query.edit_message_text(
        "📋 *Мои записи*\n\n"
        "У вас пока нет активных записей.\n"
        "Нажмите «Записаться» чтобы выбрать удобное время!",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def back_main(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = [
        [InlineKeyboardButton("📅 Записаться", callback_data="book")],
        [InlineKeyboardButton("📋 Мои записи", callback_data="my_bookings")],
        [InlineKeyboardButton("📞 Контакты",   callback_data="contacts")],
        [InlineKeyboardButton("❓ Помощь",      callback_data="help")],
    ]
    await query.edit_message_text(
        f"👋 Добро пожаловать в *{BUSINESS_NAME}*!\n\n"
        "Мы — студия красоты в самом сердце Бишкека.\n"
        "Запишитесь онлайн за 1 минуту 👇",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

async def cancel(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ Отменено. Нажмите /start чтобы начать заново.")
    ctx.user_data.clear()
    return ConversationHandler.END


def main():
    app = Application.builder().token(BOT_TOKEN).build()
    conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(book_start, pattern="^book$")],
        states={
            CHOOSE_SERVICE: [CallbackQueryHandler(choose_service, pattern="^svc_")],
            CHOOSE_DATE:    [CallbackQueryHandler(choose_date,    pattern="^date_")],
            CHOOSE_TIME:    [CallbackQueryHandler(choose_time,    pattern="^time_")],
            ENTER_NAME:     [MessageHandler(filters.TEXT & ~filters.COMMAND, enter_name)],
            ENTER_PHONE:    [
                MessageHandler(filters.TEXT & ~filters.COMMAND, enter_phone),
                MessageHandler(filters.CONTACT, enter_phone),
            ],
            CONFIRM:        [CallbackQueryHandler(confirm_booking, pattern="^confirm_")],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True,
    )
    app.add_handler(CommandHandler("start", start))
    app.add_handler(conv)
    app.add_handler(CallbackQueryHandler(contacts,     pattern="^contacts$"))
    app.add_handler(CallbackQueryHandler(help_handler, pattern="^help$"))
    app.add_handler(CallbackQueryHandler(my_bookings,  pattern="^my_bookings$"))
    app.add_handler(CallbackQueryHandler(back_main,    pattern="^back_main$"))
    print(f"✅ Бот {BUSINESS_NAME} запущен!")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
