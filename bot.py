import os
import json
import uuid
import logging
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ===================== ДАННЫЕ ИГР (ДЕЛА) =====================
CASES = {
    "case_1": {
        "title": "🎻 Дело №1: Пропавшая скрипка Страдивари",
        "difficulty": "🟢 Лёгкое",
        "reward": 100,
        "intro": (
            "В закрытом зале филармонии перед концертом исчезла старинная скрипка. "
            "Сигнализация не сработала — значит, её забрал кто-то из своих.\n\n"
            "Изучи улики, допроси подозреваемых и назови виновного!"
        ),
        "clues": [
            "🔑 **Ключ от гримёрки:** Вчера вечером дубликат ключа лежал на столе у дирижёра, но утром исчез.",
            "☕ **След от кофе:** Рядом с пустым футляром нашли салфетку со следом редкого эспрессо с кардамоном — такой пьёт только пианист и продюсер.",
            "📹 **Камера в коридоре:** В 21:40 камера зависла ровно на 4 минуты. В это время в здании были все трое.",
            "📱 **Заметка в телефоне уборщицы:** «В 21:35 я видела, как кто-то в светлом пиджаке нёс длинный чёрный чехол к служебному выходу».",
        ],
        "suspects": {
            "conductor": {
                "name": "🎼 Дирижёр (Марк)",
                "alibi": "«Я был у себя в кабинете и проверял партитуру. На мне был тёмно-синий фрак, а кофе я вообще не пью — только чай.»",
            },
            "pianist": {
                "name": "🎹 Пианист (Лео)",
                "alibi": "«Я репетировал до 21:50. Свой светлый пиджак я повесил на стул в зале. Но честно — я видел, как продюсер заходил к дирижёру около 21:30.»",
            },
            "producer": {
                "name": "💼 Продюсер (Виктор)",
                "alibi": "«Я весь вечер говорил по телефону в фойе. В светлом пиджаке был только Лео! Хотя… да, я заказывал эспрессо с кардамоном.»",
            },
        },
        "culprit": "producer",
        "explanation": (
            "Виновник — **Продюсер Виктор**! 🎯\n\n"
            "Он зашёл к дирижёру в 21:30 (забрал дубликат ключа), пил эспрессо с кардамоном "
            "(след на салфетке у футляра) и знал, где находится светлый пиджак Лео, который "
            "тот оставил в зале — Виктор накинул его, чтобы подставить пианиста."
        ),
    },
    "case_2": {
        "title": "💎 Дело №2: Загадка аукционного дома",
        "difficulty": "🟡 Среднее",
        "reward": 150,
        "intro": (
            "На закрытом показе в галерее подменили редкий сапфир на стеклянную копию. "
            "Витрину открывали электронным кодом, который меняли каждое утро."
        ),
        "clues": [
            "🧾 **Чек из мастерской:** Два дня назад кто-то заказал срочную огранку синего кварца. Оплата — наличными, подпись неразборчива.",
            "🧥 **Пыльца на рукаве:** На бархатной подушке осталась пыльца редких жёлтых лилий. Такие цветы стояли только в VIP-ложе.",
            "💻 **Лог сервера:** Код от витрины сработал с первой попытки ровно в 19:12 — во время речи директора.",
            "🕶 **Очки куратора:** На стекле очков нашлась царапина от твёрдого камня, но куратор утверждает, что не подходила к витрине.",
        ],
        "suspects": {
            "director": {
                "name": "🎤 Директор (Артур)",
                "alibi": "«Я стоял на сцене и говорил речь в 19:12. Свидетелей — целый зал. Я точно не мог быть у витрины.»",
            },
            "curator": {
                "name": "🖼 Куратор (Елена)",
                "alibi": "«Я проверяла свет в зале и потом зашла в VIP-ложу поправить букет лилий. Код от витрины я знала, да, но зачем мне его подменять?»",
            },
            "guard": {
                "name": "🛡 Охранник (Денис)",
                "alibi": "«Я дежурил у входа. В 19:10 мне стало душно, я вышел на балкон на 5 минут. Но в VIP-ложу я не заходил.»",
            },
        },
        "culprit": "curator",
        "explanation": (
            "Виновник — **Куратор Елена**! 🎯\n\n"
            "Она сама призналась, что имела доступ к коду и была у букета жёлтых лилий в VIP-ложе "
            "(пыльца попала на подушку). А свежая царапина на её очках выдала контакт с настоящим сапфиром."
        ),
    },
    "case_3": {
        "title": "🚂 Дело №3: Тайна ночного экспресса",
        "difficulty": "🔴 Сложное",
        "reward": 200,
        "intro": (
            "В поезде, идущем без остановок, из купе журналиста пропала флешка с расследованием. "
            "Дверь была заперта изнутри на цепочку, но окно приоткрыто."
        ),
        "clues": [
            "🧣 **Шерстяная нить:** На защёлке окна осталась тёмно-зелёная шерстяная нить.",
            "🕰 **Часы журналиста:** Упали на пол и остановились в 02:15. В 02:10 поезд проходил через тоннель.",
            "🧤 **След на перчатке:** В коридоре нашли забытую кожаную перчатку с запахом машинного масла.",
            "🍵 **Две чашки чая:** В купе стояли две тёплые чашки. Одна — с мятным чаем, другая — с бергамотом.",
        ],
        "suspects": {
            "mechanic": {
                "name": "🔧 Проводник-механик (Игорь)",
                "alibi": "«Я чинил отопление в соседнем вагоне до 02:30. Да, руки в масле, но я в зелёной форме, а не в шерстяном свитере.»",
            },
            "writer": {
                "name": "✍️ Писательница (Нора)",
                "alibi": "«Я не спала и читала у себя. В 02:10 я заходила к журналисту на чай с бергамотом, мы поболтали и я ушла.»",
            },
            "diplomat": {
                "name": "🎩 Дипломат (Олег)",
                "alibi": "«Я весь вечер был в вагоне-ресторане. На мне был тёмно-зелёный кашемировый свитер, но к журналисту я не заходил.»",
            },
        },
        "culprit": "diplomat",
        "explanation": (
            "Виновник — **Дипломат Олег**! 🎯\n\n"
            "На защёлке окна осталась тёмно-зелёная шерстяная нить от его свитера. Пока поезд шёл через тоннель "
            "в 02:10–02:15, он проник в купе с внешней стороны/через соседнее окно, чтобы забрать флешку."
        ),
    },
}

# ===================== ХРАНИЛИЩЕ ДАННЫХ =====================
DATA_FILE = "bot_data.json"

def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"users": {}, "rooms": {}}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

DB = load_data()

def get_user(user_id, name="Детектив"):
    uid = str(user_id)
    if uid not in DB["users"]:
        DB["users"][uid] = {
            "name": name,
            "score": 0,
            "solved": [],
            "streak": 0,
            "joined": datetime.now().strftime("%d.%m.%Y"),
        }
        save_data(DB)
    else:
        DB["users"][uid]["name"] = name
    return DB["users"][uid]

# ===================== КЛАВИАТУРЫ =====================
def main_menu_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🕵️ Начать дело (Соло)", callback_data="menu_cases")],
        [InlineKeyboardButton("👥 Играть с друзьями (Лобби)", callback_data="menu_coop")],
        [
            InlineKeyboardButton("👤 Мой профиль", callback_data="menu_profile"),
            InlineKeyboardButton("🏆 Рейтинг", callback_data="menu_top"),
        ],
        [InlineKeyboardButton("ℹ️ Правила игры", callback_data="menu_help")],
    ])

def back_to_menu_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⬅️ В главное меню", callback_data="menu_main")]
    ])

# ===================== КОМАНДЫ =====================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    get_user(user.id, user.first_name)

    # Проверка приглашения в комнату по ссылке /start room_XXXX
    if context.args and context.args[0].startswith("room_"):
        room_id = context.args[0].replace("room_", "")
        room = DB["rooms"].get(room_id)
        if not room:
            await update.message.reply_text(
                "⚠️ Эта комната уже закрыта или не существует.",
                reply_markup=main_menu_kb(),
            )
            return

        uid = str(user.id)
        if uid not in room["players"]:
            room["players"][uid] = user.first_name
            save_data(DB)

        await show_room(update.message, room_id, context.bot.username)
        return

    text = (
        f"🔍 **Добро пожаловать в Mystery Case, {user.first_name}!**\n\n"
        "Ты — детектив, которому предстоит раскрывать запутанные дела, "
        "собирать улики и выводить преступников на чистую воду.\n\n"
        "Можешь расследовать **в одиночку** или **пригласить друзей** в одно лобби!\n"
        "Выбирай действие ниже:"
    )
    await update.message.reply_text(text, parse_mode="Markdown", reply_markup=main_menu_kb())

async def show_room(target_msg, room_id: str, bot_username: str, edit: bool = False):
    room = DB["rooms"].get(room_id)
    if not room:
        return
    case = CASES[room["case_id"]]
    players_list = "\n".join([f"• 🕵️ {name}" for name in room["players"].values()])
    invite_link = f"https://t.me/{bot_username}?start=room_{room_id}"

    votes_text = ""
    if room.get("votes"):
        v_lines = []
        for uid, s_key in room["votes"].items():
            p_name = room["players"].get(uid, "Игрок")
            s_name = case["suspects"][s_key]["name"]
            v_lines.append(f"• {p_name} → {s_name}")
        votes_text = "\n\n🗳 **Голоса команды:**\n" + "\n".join(v_lines)

    text = (
        f"👥 **Командное лобби #{room_id}**\n"
        f"📂 Дело: **{case['title']}**\n"
        f"🎯 Сложность: {case['difficulty']} | Награда: +{case['reward']} очков\n\n"
        f"👮 **Команда детективов ({len(room['players'])}):**\n{players_list}"
        f"{votes_text}\n\n"
        f"🔗 **Ссылка для приглашения друзей:**\n`{invite_link}`"
    )

    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔎 Изучить улики", callback_data=f"room_clues_{room_id}")],
        [InlineKeyboardButton("🗣 Допросить подозреваемых", callback_data=f"room_suspects_{room_id}")],
        [InlineKeyboardButton("⚖️ Голосовать за виновного", callback_data=f"room_vote_menu_{room_id}")],
        [InlineKeyboardButton("🔄 Обновить лобби", callback_data=f"room_refresh_{room_id}")],
        [InlineKeyboardButton("⬅️ В главное меню", callback_data="menu_main")],
    ])

    if edit:
        await target_msg.edit_text(text, parse_mode="Markdown", reply_markup=kb)
    else:
        await target_msg.reply_text(text, parse_mode="Markdown", reply_markup=kb)

# ===================== ОБРАБОТЧИК КНОПОК =====================
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user = query.from_user
    profile = get_user(user.id, user.first_name)

    # Главное меню
    if data == "menu_main":
        text = (
            f"🔍 **Главное меню Mystery Case**\n\n"
            f"Привет, {user.first_name}! Твои очки дедукции: **{profile['score']}** 🧠\n"
            "Выбери режим игры:"
        )
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=main_menu_kb())

    # Выбор дела (Соло)
    elif data == "menu_cases":
        buttons = []
        for cid, case in CASES.items():
            done = "✅ " if cid in profile["solved"] else ""
            buttons.append([InlineKeyboardButton(
                f"{done}{case['title']} ({case['difficulty']})",
                callback_data=f"solo_open_{cid}"
            )])
        buttons.append([InlineKeyboardButton("⬅️ Назад", callback_data="menu_main")])
        await query.edit_message_text(
            "📂 **Архив дел:**\nВыбери дело для расследования:",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(buttons),
        )

    # Открыть дело (Соло)
    elif data.startswith("solo_open_"):
        cid = data.replace("solo_open_", "")
        case = CASES[cid]
        text = (
            f"**{case['title']}**\n"
            f"Сложность: {case['difficulty']} | Награда: +{case['reward']} очков\n\n"
            f"{case['intro']}"
        )
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔎 Изучить улики", callback_data=f"solo_clues_{cid}")],
            [InlineKeyboardButton("🗣 Допросить подозреваемых", callback_data=f"solo_suspects_{cid}")],
            [InlineKeyboardButton("⚖️ Вынести обвинение", callback_data=f"solo_accuse_{cid}")],
            [InlineKeyboardButton("⬅️ К списку дел", callback_data="menu_cases")],
        ])
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=kb)

    # Улики (Соло)
    elif data.startswith("solo_clues_"):
        cid = data.replace("solo_clues_", "")
        case = CASES[cid]
        clues_text = "\n\n".join(case["clues"])
        text = f"🔎 **Улики по делу:**\n{case['title']}\n\n{clues_text}"
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🗣 К допросам", callback_data=f"solo_suspects_{cid}")],
            [InlineKeyboardButton("⚖️ Вынести обвинение", callback_data=f"solo_accuse_{cid}")],
            [InlineKeyboardButton("⬅️ Назад к делу", callback_data=f"solo_open_{cid}")],
        ])
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=kb)

    # Подозреваемые (Соло)
    elif data.startswith("solo_suspects_"):
        cid = data.replace("solo_suspects_", "")
        case = CASES[cid]
        lines = [f"**{s['name']}**\n{s['alibi']}" for s in case["suspects"].values()]
        text = f"🗣 **Показания подозреваемых:**\n\n" + "\n\n".join(lines)
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔎 К уликам", callback_data=f"solo_clues_{cid}")],
            [InlineKeyboardButton("⚖️ Вынести обвинение", callback_data=f"solo_accuse_{cid}")],
            [InlineKeyboardButton("⬅️ Назад к делу", callback_data=f"solo_open_{cid}")],
        ])
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=kb)

    # Меню обвинения (Соло)
    elif data.startswith("solo_accuse_"):
        cid = data.replace("solo_accuse_", "")
        case = CASES[cid]
        buttons = [
            [InlineKeyboardButton(s["name"], callback_data=f"solo_verdict_{cid}_{sk}")]
            for sk, s in case["suspects"].items()
        ]
        buttons.append([InlineKeyboardButton("⬅️ Назад к делу", callback_data=f"solo_open_{cid}")])
        await query.edit_message_text(
            "⚖️ **Кто, по-твоему, преступник?**\nВыбери внимательно — от этого зависит исход дела!",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(buttons),
        )

    # Вердикт (Соло)
    elif data.startswith("solo_verdict_"):
        _, _, cid, chosen = data.split("_", 3)
        # Безопасный разбор cid вроде case_1
        parts = data.replace("solo_verdict_", "").rsplit("_", 1)
        cid, chosen = parts[0], parts[1]
        case = CASES[cid]

        if chosen == case["culprit"]:
            reward_text = ""
            if cid not in profile["solved"]:
                profile["solved"].append(cid)
                profile["score"] += case["reward"]
                profile["streak"] += 1
                save_data(DB)
                reward_text = f"\n\n✨ **+{case['reward']} очков дедукции!**"
            else:
                reward_text = "\n\n_(Дело уже было раскрыто ранее, очки не дублируются.)_"

            text = f"🎉 **Блестяще, детектив!**\n\n{case['explanation']}{reward_text}"
        else:
            profile["streak"] = 0
            save_data(DB)
            text = (
                "❌ **Мимо!**\n\n"
                "Этот подозреваемый невиновен — преступник ушёл! "
                "Перечитай улики и сопоставь детали алиби."
            )
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("📂 Другие дела", callback_data="menu_cases")],
            [InlineKeyboardButton("⬅️ В главное меню", callback_data="menu_main")],
        ])
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=kb)

    # ===================== КОМАНДНЫЙ РЕЖИМ (ЛОББИ) =====================
    elif data == "menu_coop":
        buttons = [
            [InlineKeyboardButton(f"➕ Создать лобби: {case['title']}", callback_data=f"coop_create_{cid}")]
            for cid, case in CASES.items()
        ]
        buttons.append([InlineKeyboardButton("⬅️ Назад", callback_data="menu_main")])
        await query.edit_message_text(
            "👥 **Командная игра**\n\n"
            "Выбери дело — бот создаст комнату и даст ссылку. "
            "Отправь её друзьям, и вы сможете расследовать и голосовать вместе!",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(buttons),
        )

    elif data.startswith("coop_create_"):
        cid = data.replace("coop_create_", "")
        room_id = uuid.uuid4().hex[:6].upper()
        DB["rooms"][room_id] = {
            "case_id": cid,
            "host": str(user.id),
            "players": {str(user.id): user.first_name},
            "votes": {},
        }
        save_data(DB)
        await show_room(query.message, room_id, context.bot.username, edit=True)

    elif data.startswith("room_refresh_"):
        room_id = data.replace("room_refresh_", "")
        await show_room(query.message, room_id, context.bot.username, edit=True)

    elif data.startswith("room_clues_"):
        room_id = data.replace("room_clues_", "")
        room = DB["rooms"].get(room_id)
        if not room:
            return
        case = CASES[room["case_id"]]
        text = f"🔎 **Общая доска улик (Лобби #{room_id}):**\n\n" + "\n\n".join(case["clues"])
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("⬅️ Вернуться в лобби", callback_data=f"room_refresh_{room_id}")]
        ])
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=kb)

    elif data.startswith("room_suspects_"):
        room_id = data.replace("room_suspects_", "")
        room = DB["rooms"].get(room_id)
        if not room:
            return
        case = CASES[room["case_id"]]
        lines = [f"**{s['name']}**\n{s['alibi']}" for s in case["suspects"].values()]
        text = f"🗣 **Допрос подозреваемых (Лобби #{room_id}):**\n\n" + "\n\n".join(lines)
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("⬅️ Вернуться в лобби", callback_data=f"room_refresh_{room_id}")]
        ])
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=kb)

    elif data.startswith("room_vote_menu_"):
        room_id = data.replace("room_vote_menu_", "")
        room = DB["rooms"].get(room_id)
        if not room:
            return
        case = CASES[room["case_id"]]
        buttons = [
            [InlineKeyboardButton(s["name"], callback_data=f"room_cast_{room_id}_{sk}")]
            for sk, s in case["suspects"].items()
        ]
        buttons.append([InlineKeyboardButton("⬅️ Вернуться в лобби", callback_data=f"room_refresh_{room_id}")])
        await query.edit_message_text(
            f"⚖️ **Голосование (Лобби #{room_id}):**\nКого вы обвиняете?",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(buttons),
        )

    elif data.startswith("room_cast_"):
        rest = data.replace("room_cast_", "")
        room_id, s_key = rest.split("_", 1)
        room = DB["rooms"].get(room_id)
        if not room:
            return
        room["votes"][str(user.id)] = s_key
        save_data(DB)
        case = CASES[room["case_id"]]
        if s_key == case["culprit"]:
            profile["score"] += case["reward"] // 2
            save_data(DB)
            res = f"✅ Твой голос за **{case['suspects'][s_key]['name']}** — **ВЕРНЫЙ!**\n+{case['reward'] // 2} командных очков!\n\n{case['explanation']}"
        else:
            res = f"❌ Твой голос за **{case['suspects'][s_key]['name']}** — неверный. Обсуди улики с командой!"
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("⬅️ Вернуться в лобби", callback_data=f"room_refresh_{room_id}")]
        ])
        await query.edit_message_text(res, parse_mode="Markdown", reply_markup=kb)

    # ===================== ПРОФИЛЬ / РЕЙТИНГ / ПРАВИЛА =====================
    elif data == "menu_profile":
        solved_count = len(profile["solved"])
        total_cases = len(CASES)
        rank = "Новичок 🔎"
        if profile["score"] >= 300:
            rank = "Шерлок 🎩"
        elif profile["score"] >= 150:
            rank = "Старший инспектор 🕵️"
        elif profile["score"] >= 100:
            rank = "Детектив 📋"

        text = (
            f"👤 **Профиль детектива**\n\n"
            f"• Имя: **{profile['name']}**\n"
            f"• Звание: **{rank}**\n"
            f"• Очки дедукции: **{profile['score']}** 🧠\n"
            f"• Раскрыто дел: **{solved_count} / {total_cases}**\n"
            f"• Серия побед: **{profile['streak']}** 🔥\n"
            f"• В деле с: {profile['joined']}"
        )
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=back_to_menu_kb())

    elif data == "menu_top":
        users_sorted = sorted(DB["users"].values(), key=lambda x: x["score"], reverse=True)[:10]
        if not users_sorted:
            text = "🏆 Рейтинг пока пуст."
        else:
            medals = ["🥇", "🥈", "🥉"]
            lines = []
            for i, u in enumerate(users_sorted):
                icon = medals[i] if i < 3 else f"{i+1}."
                lines.append(f"{icon} **{u['name']}** — {u['score']} очков (дел: {len(u['solved'])})")
            text = "🏆 **Топ-10 детективов:**\n\n" + "\n".join(lines)
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=back_to_menu_kb())

    elif data == "menu_help":
        text = (
            "ℹ️ **Как играть в Mystery Case:**\n\n"
            "1️⃣ Выбери дело в **Соло-режиме** или создай **Командное лобби**.\n"
            "2️⃣ В командном режиме просто перешли друзьям ссылку-приглашение из лобби.\n"
            "3️⃣ Внимательно читай **улики** и **показания** — в них всегда есть нестыковка.\n"
            "4️⃣ Выноси обвинение, получай **очки дедукции** и поднимайся в **рейтинге**!"
        )
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=back_to_menu_kb())

def main():
    token = os.environ.get("BOT_TOKEN")
    if not token:
        raise ValueError("Не найдена переменная окружения BOT_TOKEN!")

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler))

    print("Mystery Case Bot запущен!")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
