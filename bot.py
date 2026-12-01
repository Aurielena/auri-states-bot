import os
import random
import logging
from threading import Thread
from flask import Flask
from telegram import BotCommand, InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes, MessageHandler, filters

logging.basicConfig(level=logging.INFO)
# Hide Telegram API request URLs: they contain the bot token.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

TOKEN = os.environ.get("BOT_TOKEN")
if not TOKEN:
    raise RuntimeError("Не задана переменная окружения BOT_TOKEN")

app_web = Flask(__name__)

@app_web.get("/")
def health():
    return "Auri States Bot is running", 200

@app_web.get("/health")
def health_check():
    return {"status": "ok"}, 200

QUESTIONS = [
    {
        "title": "**Вопрос 1. Свободный вечер**\n\nНеожиданно освободился целый вечер. Никаких обязательств, срочных дел и необходимости кому-то помогать. Что ты чувствуешь?",
        "answers": [
            ("energy", "Отлично! Можно заняться своими делишками."),
            ("desire", "Столько свободного времени, а я даже не знаю, чего хочу."),
            ("action", "Знаю, чем хочу заняться, но, наверное, опять отложу."),
            ("well", "О, сколько возможностей! Уже знаю, чем себя порадовать."),
        ],
    },
    {
        "title": "**Вопрос 2. Приглашение**\n\nПодруга предлагает встретиться вечером. Вы давно не виделись. Твоя первая реакция?",
        "answers": [
            ("energy", "Хорошая идея, но мысль о том, что нужно куда-то собираться, утомляет."),
            ("desire", "Вроде бы надо порадоваться, а я не понимаю, хочется мне или нет."),
            ("action", "Я бы с удовольствием, но сегодня не получается. Может, в следующий раз."),
            ("well", "С удовольствием! Люблю такие спонтанные встречи. Надо только решить, куда пойдём."),
        ],
    },
    {
        "title": "**Вопрос 3. Маленькая мечта**\n\nПредставь, что у тебя появилась возможность исполнить небольшое желание. Что происходит?",
        "answers": [
            ("energy", "Даже приятная затея сейчас кажется дополнительной нагрузкой."),
            ("desire", "Я перебираю варианты, но ни один не вызывает настоящего интереса."),
            ("action", "Я уже представляю, как это будет, но пока не решаюсь начать."),
            ("well", "Выбираю то, что хочется, и начинаю придумывать, как это устроить."),
        ],
    },
    {
        "title": "**Вопрос 4. Последнее удовольствие**\n\nВспомни, когда ты в последний раз делала что-то исключительно для себя. Что ближе к твоим ощущениям?",
        "answers": [
            ("energy", "Сейчас даже любимые занятия иногда кажутся слишком энергозатратными."),
            ("desire", "Сложно вспомнить, что меня по-настоящему увлекает."),
            ("action", "Вспоминаю несколько вещей, которые давно хотела повторить, но всё не складывается."),
            ("well", "Недавно! И уже присматриваю, чем порадовать себя в следующий раз."),
        ],
    },
    {
        "title": "**Вопрос 5. Маленькое изменение**\n\nЕсли завтра можно было бы изменить одну небольшую вещь в своей жизни, что бы ты выбрала?",
        "answers": [
            ("energy", "Устроить себе день, в котором от меня ничего не требуется."),
            ("desire", "Найти что-то, от чего у меня снова загорятся глаза."),
            ("action", "Наконец сделать то, что давно собираюсь, но постоянно откладываю."),
            ("well", "Ничего срочно менять не хочется. Мне сейчас нравится то, как складывается моя жизнь."),
        ],
    },
]

CATEGORY_NAMES = {
    "energy": "Энергия на исходе",
    "desire": "Потерянный компас желаний",
    "action": "Желание ждёт движения",
    "well": "Всё хорошо",
}

RESULTS = {
    "energy": "**Энергия на исходе**\n\nКажется, нашлась первая зацепка.\n\nВозможно, дело не в том, что тебе ничего не хочется. Просто на многие вещи сейчас не хватает сил.\n\nДаже приятные занятия могут восприниматься как ещё один пункт в длинном списке дел. А свободное время вместо радости иногда вызывает только одну мысль: «Дайте мне полежать».\n\nИ знаешь что? Необязательно немедленно искать в себе мотивацию, ставить новые цели и начинать новую жизнь с понедельника.\n\nИногда сначала нужно просто немного восстановиться.\n\n**Твоё маленькое задание**\n\nНайди сегодня 15 минут, когда от тебя ничего не требуется.\n\nНе надо:\n• решать чужие проблемы;\n• отвечать на сообщения;\n• заниматься полезными делами;\n• превращать отдых в очередную задачу.\n\nПросто побудь это время без обязательств.\n\nА потом обрати внимание: что ты почувствовала?\n\nИ помни: это не диагноз. Мы нашли только одну зацепку для дальнейшего расследования.",
    "desire": "**Потерянный компас желаний**\n\nКажется, мы нашли ещё одну зацепку.\n\nВозможно, ты так давно ориентируешься на то, что нужно другим, что собственные желания стали звучать очень тихо.\n\nЧто приготовить, кому позвонить, что купить, куда успеть, что от тебя ждут… В этом расписании для собственных «хочу» иногда просто не остаётся места.\n\nА когда кто-нибудь спрашивает: «Чего ты сама хочешь?» — в голове вдруг становится подозрительно тихо.\n\nНо желания не обязательно должны быть большими. Не нужно срочно искать предназначение или придумывать новую жизнь.\n\nИногда всё начинается с чашки любимого кофе, прогулки, музыки или желания побыть одной.\n\n**Твоё маленькое задание**\n\nТрижды в течение дня остановись и спроси себя:\n\n«Чего мне сейчас хочется?»\n\nНе оценивай желание. Не объясняй, почему оно глупое, несвоевременное или невозможное.\n\nИ не обязательно сразу его исполнять.\n\nПросто замечай.\n\nИ помни: мы не потеряли тебя. Мы только ищем дорогу к твоим собственным желаниям.",
    "action": "**Желание ждёт движения**\n\nКажется, мы нашли ещё одну зацепку.\n\nТы знаешь, чего хочешь. Иногда даже очень хорошо представляешь, как это будет.\n\nНо между желанием и действием словно стоит невидимый шлагбаум.\n\n«Начну со следующей недели».\n\n«Сейчас не самое подходящее время».\n\n«Надо сначала разобраться с другими делами».\n\nИ так одна хорошая идея может месяцами лежать в голове, пока жизнь идёт своим чередом.\n\nНо, возможно, тебе сейчас не нужен грандиозный план. И не нужно заставлять себя совершать подвиги.\n\nИногда движение начинается с одного маленького шага.\n\n**Твоё маленькое задание**\n\nВспомни одно желание, которое ты давно откладываешь.\n\nИ ответь себе на три вопроса:\n\n1. Что именно мешает мне начать?\n2. Какой самый маленький шаг я могу сделать?\n3. Могу ли я выделить на него 10–15 минут сегодня?\n\nПопробуй сделать этот шаг.\n\nА потом обрати внимание, что ты чувствуешь до и после.",
}

MEDITATION_POINT_ZERO_FILE_ID = "CQACAgIAAxkBAAMeaw3Z3tunk3jyTtgoTuecWrHCpuUAAjuzAAJjxnBIqmI_J8ncSJw9BA"

WELCOME = (
    "Добро пожаловать в **Магазин состояний | Аури**!\n\n"
    "Предлагаю начать с небольшого расследования.\n\n"
    "**Детектив состояний. Дело № 001. Куда пропало желание?**\n\n"
    "Пять вопросов, несколько неожиданных наблюдений и маленькое задание в конце. "
    "Это займёт примерно 5–7 минут."
)

TARO_TEXT = (
    "**Похоже, у тебя всё довольно бодро!** 😊\n\n"
    "Есть энергия, желания и интерес к жизни. И это прекрасный повод не искать проблемы там, где их нет.\n\n"
    "Но раз уж ты заглянула в «Магазин состояний», предлагаю познакомиться с другой моей авторской игрой.\n\n"
    "**TARO QUEST**\n\n"
    "Это игра-путешествие по Старшим Арканам Таро. Ты приходишь со своим запросом, проходишь игровой маршрут и можешь увидеть привычные сценарии, роли и ситуации с неожиданной стороны.\n\n"
    "Иногда один игровой ход заставляет посмотреть на знакомую историю совершенно иначе.\n\n"
    "**Как можно играть:**\n\n"
    "🎲 **Самостоятельная игра**\nИграешь сама, исследуешь свой запрос и знакомишься с игровым маршрутом.\n\n"
    "🌿 **Игра с Аури**\nИндивидуальная игра с моим сопровождением. Вместе разбираем твой запрос и то, что проявляется в процессе игры."
)

# In-memory sessions are intentional for MVP: a fresh /start always begins from question 1.
SESSIONS = {}


def new_session():
    categories = ["energy", "desire", "action", "well"]
    letters = ["А", "Б", "В", "Г"]
    random.shuffle(letters)
    return {
        "index": 0,
        "mapping": dict(zip(categories, letters)),
        "scores": {"energy": 0, "desire": 0, "action": 0},
        "history": [],
        "well_count": 0,
    }


def start_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Начать расследование", callback_data="start_game")],
    ])


def question_keyboard(session, question_index):
    question = QUESTIONS[question_index]
    buttons = []
    for category, _answer in question["answers"]:
        letter = session["mapping"][category]
        buttons.append([InlineKeyboardButton(letter, callback_data=f"answer:{question_index}:{category}")])
    return InlineKeyboardMarkup(buttons)


def question_text(session, question_index):
    question = QUESTIONS[question_index]
    answer_lines = []
    for category, answer in question["answers"]:
        letter = session["mapping"][category]
        answer_lines.append(f"{letter}. {answer}")
    return question["title"] + "\n\n" + "\n\n".join(answer_lines)


async def send_question(chat_id, context, session):
    idx = session["index"]
    await context.bot.send_message(
        chat_id=chat_id,
        text=question_text(session, idx),
        parse_mode="Markdown",
        reply_markup=question_keyboard(session, idx),
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    SESSIONS.pop(user_id, None)
    await update.message.reply_text(WELCOME, parse_mode="Markdown", reply_markup=start_keyboard())


async def practices_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🌌 Точка, из которой рождается новое", callback_data="practice:point_zero")]
    ])
    await update.message.reply_text(
        "**Мои практики**\n\nВыбери медитацию, которую хочешь послушать.",
        parse_mode="Markdown",
        reply_markup=keyboard,
    )


async def callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    data = query.data
    logger.info("Callback received: user_id=%s data=%s", user_id, data)

    if data == "practices":
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🌌 Точка, из которой рождается новое", callback_data="practice:point_zero")]
        ])
        await context.bot.send_message(
            query.message.chat_id,
            "**Мои практики**\n\nВыбери медитацию, которую хочешь послушать.",
            parse_mode="Markdown",
            reply_markup=keyboard,
        )
        return

    if data == "practice:point_zero":
        await context.bot.send_audio(
            chat_id=query.message.chat_id,
            audio=MEDITATION_POINT_ZERO_FILE_ID,
            title="Точка, из которой рождается новое",
            performer="Аури | Магазин состояний",
            caption="Медитация-путешествие",
        )
        return

    if data == "start_game":
        session = new_session()
        SESSIONS[user_id] = session
        await query.edit_message_reply_markup(reply_markup=None)
        await send_question(query.message.chat_id, context, session)
        return

    if data == "restart":
        session = new_session()
        SESSIONS[user_id] = session
        await context.bot.send_message(
            chat_id=query.message.chat_id,
            text="Начинаем новое расследование! На этот раз буквы распределились иначе."
        )
        await send_question(query.message.chat_id, context, session)
        return

    if data.startswith("answer:"):
        session = SESSIONS.get(user_id)
        if not session:
            await query.edit_message_text("Похоже, игра началась заново. Нажми кнопку ниже.", reply_markup=start_keyboard())
            return
        _, question_number, category = data.split(":", 2)
        if category not in ("energy", "desire", "action", "well"):
            return
        # Ignore old or repeated taps: only accept an answer for the current question.
        if int(question_number) != session["index"]:
            return
        session["history"].append(category)
        if category == "well":
            session["well_count"] += 1
        else:
            session["scores"][category] += 1
        session["index"] += 1
        await query.edit_message_reply_markup(reply_markup=None)

        if session["index"] < len(QUESTIONS):
            session["awaiting"] = session["index"]
            await send_question(query.message.chat_id, context, session)
            return

        if session["well_count"] >= 3:
            keyboard = InlineKeyboardMarkup([
                [InlineKeyboardButton("🎲 Играть самостоятельно", callback_data="taro:self")],
                [InlineKeyboardButton("🌿 Играть с Аури", callback_data="taro:auri")],
                [InlineKeyboardButton("↩️ Вернуться в начало", callback_data="restart")],
            ])
            await context.bot.send_message(query.message.chat_id, TARO_TEXT, parse_mode="Markdown", reply_markup=keyboard)
            return

        # Tie-break: among tied top categories, the one appearing earliest in the answer history wins.
        max_score = max(session["scores"].values())
        tied = {key for key, value in session["scores"].items() if value == max_score}
        winner = next(category for category in session["history"] if category in tied)
        keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("↩️ Начать сначала", callback_data="restart")]])
        await context.bot.send_message(query.message.chat_id, RESULTS[winner], parse_mode="Markdown", reply_markup=keyboard)
        return

    if data.startswith("taro:"):
        choice = data.split(":", 1)[1]
        if choice == "self":
            message = "Ты выбрала самостоятельную игру TARO QUEST. Условия и ссылка для самостоятельного прохождения будут добавлены сюда после подключения страницы заказа."
        else:
            message = "Ты выбрала игру с Аури. Условия индивидуального проведения будут добавлены сюда после согласования способа записи."
        keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("↩️ Вернуться в начало", callback_data="restart")]])
        await context.bot.send_message(query.message.chat_id, message, reply_markup=keyboard)


async def receive_audio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    audio = message.audio or message.document
    if not audio:
        return
    file_id = audio.file_id
    await message.reply_text(
        "Запись получена. Вот её Telegram ID для подключения в библиотеку:\n"
        + file_id
    )


async def post_init(application: Application):
    await application.bot.set_my_commands([
        BotCommand("start", "Начать или перезапустить игру"),
        BotCommand("practices", "Мои практики"),
    ])


def run_web():
    port = int(os.environ.get("PORT", "10000"))
    app_web.run(host="0.0.0.0", port=port)


def main():
    application = Application.builder().token(TOKEN).post_init(post_init).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("practices", practices_command))
    application.add_handler(MessageHandler(filters.AUDIO | filters.Document.ALL, receive_audio))
    application.add_handler(CallbackQueryHandler(callbacks))
    Thread(target=run_web, daemon=True).start()
    logger.info("Auri States Bot started")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
