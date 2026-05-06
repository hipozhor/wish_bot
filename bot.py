import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters
from config import TOKEN
from database import init_db, add_user, add_goal, add_step, get_steps, mark_step_done, get_goal_progress, get_active_goals
from templates import TEMPLATES

logging.basicConfig(level=logging.INFO)

# ========== ГЛАВНОЕ МЕНЮ ==========
def main_keyboard():
    keyboard = [
        [KeyboardButton("🎯 Новая цель"), KeyboardButton("📊 Мой прогресс")],
        [KeyboardButton("📋 Мои цели"), KeyboardButton("❓ Помощь")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

# ========== КНОПКИ ВЫБОРА ЦЕЛИ ==========
def goal_templates_keyboard():
    keyboard = []
    for title in TEMPLATES.keys():
        keyboard.append([InlineKeyboardButton(title.capitalize(), callback_data=f"template_{title}")])
    keyboard.append([InlineKeyboardButton("➕ Пропустить (ввести позже)", callback_data="skip_goal")])
    return InlineKeyboardMarkup(keyboard)

# ========== BACKEND ==========
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    add_user(user.id, user.username, user.full_name)
    await update.message.reply_text(
        "🎯 Привет! Я — твой тренер по целям!\n\n"
        "Выбери действие в меню:",
        reply_markup=main_keyboard()
    )

async def new_goal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎯 Выбери цель из списка:",
        reply_markup=goal_templates_keyboard()
    )

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data.startswith("template_"):
        title = data.replace("template_", "")
        steps = TEMPLATES.get(title, [])
        goal_id = add_goal(update.effective_user.id, title)
        for step in steps:
            add_step(goal_id, step)
        await query.message.reply_text(
            f"✅ Цель '{title}' создана!\nШаги добавлены.\n\nСледи за прогрессом в «Мой прогресс»",
            reply_markup=main_keyboard()
        )

    elif data.startswith("goal_"):
        goal_id = int(data.split("_")[1])
        steps = get_steps(goal_id)
        if not steps:
            await query.edit_message_text("У этой цели нет шагов.")
            return
        text = ""
        buttons = []
        for step_id, step_text, done in steps:
            mark = "✅" if done else "❌"
            text += f"{mark} {step_text}\n"
            if not done:
                buttons.append([InlineKeyboardButton(f"✅ {step_text[:30]}", callback_data=f"step_{step_id}")])
        buttons.append([InlineKeyboardButton("🔙 Назад", callback_data="back_to_goals")])
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(buttons))

    elif data.startswith("step_"):
        step_id = int(data.split("_")[1])
        mark_step_done(step_id)
        await query.edit_message_text("✅ Шаг выполнен! Отличная работа!")
        await query.message.reply_text("Главное меню:", reply_markup=main_keyboard())

    elif data == "back_to_goals":
        await list_goals(update, context, edit=True, query=query)

    elif data == "back_to_menu":
        await query.message.reply_text("Главное меню:", reply_markup=main_keyboard())

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    goals = get_active_goals(update.effective_user.id)
    if not goals:
        await update.message.reply_text("Нет активных целей. Нажми «Новая цель»", reply_markup=main_keyboard())
        return
    text = "📊 Твои цели:\n\n"
    for goal_id, title, status in goals:
        progress = get_goal_progress(goal_id)
        text += f"🎯 {title} — {progress}%\n"
    await update.message.reply_text(text, reply_markup=main_keyboard())

async def list_goals(update: Update, context: ContextTypes.DEFAULT_TYPE, edit=False, query=None):
    goals = get_active_goals(update.effective_user.id)
    if not goals:
        msg = "Нет активных целей. Нажми «Новая цель» и выбери шаблон!"
        if edit and query:
            await query.edit_message_text(msg)
        else:
            await update.message.reply_text(msg, reply_markup=main_keyboard())
        return
    keyboard = []
    for goal_id, title, status in goals:
        keyboard.append([InlineKeyboardButton(title, callback_data=f"goal_{goal_id}")])
    keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data="back_to_menu")])
    if edit and query:
        await query.edit_message_text("📋 Твои цели:", reply_markup=InlineKeyboardMarkup(keyboard))
    else:
        await update.message.reply_text("📋 Твои цели:", reply_markup=InlineKeyboardMarkup(keyboard))

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎯 Как пользоваться ботом:\n\n"
        "1. Нажми «Новая цель» и выбери из списка\n"
        "2. Бот сам добавит шаги\n"
        "3. «Мои цели» → выбери цель → нажимай на шаги\n\n"
        "✅ Когда цель выполнена на 100% — она исчезает из списка!\n\n"
        "Прогресс считается автоматически!",
        reply_markup=main_keyboard()
    )

async def handle_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text == "🎯 Новая цель":
        await new_goal(update, context)
    elif text == "📊 Мой прогресс":
        await status(update, context)
    elif text == "📋 Мои цели":
        await list_goals(update, context)
    elif text == "❓ Помощь":
        await help_command(update, context)

def main():
    init_db()
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("my_goals", list_goals))
    app.add_handler(CallbackQueryHandler(handle_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_menu))

    print("Бот запущен...")
    app.run_polling()

if __name__ == "__main__":
    main()