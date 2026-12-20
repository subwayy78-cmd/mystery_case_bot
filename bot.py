import os
import json
import uuid
import logging
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, BotCommand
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

# ===================== ДАННЫЕ ДЕЛ =====================
CASES = {
    "case_1": {
        "title": "🎻 Дело №1: Пропавшая скрипка Страдивари",
        "difficulty": "🟢 Лёгкое",
        "reward_xp": 120,
        "entry_hint": "💡 Подсказка на входе: сверь напиток на салфетке с тем, кто реально был в здании и имел доступ к дубликату ключа.",
        "intro": (
            "В закрытом зале филармонии перед концертом исчезла старинная скрипка. "
            "Сигнализация не сработала — значит, её забрал кто-то из своих."
        ),
        "clues": [
            {"id": "c1", "loc": "Гримёрка", "text": "🔑 **Ключ от гримёрки:** Дубликат лежал у дирижёра, но утром исчез."},
            {"id": "c2", "loc": "Сцена", "text": "☕ **След от кофе:** У футляра найдена салфетка с редким эспрессо с кардамоном — его пьют только пианист и продюсер."},
            {"id": "c3", "loc": "Коридор", "text": "📹 **Камера:** В 21:40 камера зависла ровно на 4 минуты."},
            {"id": "c4", "loc": "Служебный выход", "text": "📱 **Заметка:** «В 21:35 кто-то в светлом пиджаке нёс длинный чёрный чехол»."},
        ],
        "hints": [
            "🔎 Подсказка I: Светлый пиджак Лео висел в зале — им мог воспользоваться другой человек, чтобы отвести подозрения.",
            "🧠 Подсказка II: Проверь, кто заходил к дирижёру в 21:30 и пьёт эспрессо с кардамоном.",
        ],
        "suspects": {
            "conductor": {
                "name": "🎼 Дирижёр (Марк)",
                "alibi": "«Я проверял партитуру в кабинете. Кофе не пью — только чай.»",
            },
            "pianist": {
                "name": "🎹 Пианист (Лео)",
                "alibi": "«Репетировал до 21:50, светлый пиджак оставил в зале. Видел, как продюсер заходил к дирижёру в 21:30.»",
            },
            "producer": {
                "name": "💼 Продюсер (Виктор)",
                "alibi": "«Говорил по телефону в фойе. В светлом пиджаке был Лео… хотя да, эспрессо с кардамоном я заказывал.»",
            },
        },
        "culprit": "producer",
        "explanation": (
            "Виновник — **Продюсер Виктор**! 🎯\n\n"
            "Он зашёл к дирижёру за ключом, оставил след эспрессо с кардамоном "
            "и накинул пиджак Лео, чтобы подставить пианиста."
        ),
    },
    "case_2": {
        "title": "💎 Дело №2: Загадка аукционного дома",
        "difficulty": "🟡 Среднее",
        "reward_xp": 180,
        "entry_hint": "💡 Подсказка на входе: обрати внимание на физический след камня и то, кто признал доступ к коду.",
        "intro": (
            "На закрытом показе в галерее подменили редкий сапфир на стеклянную копию. "
            "Витрина открывалась кодом, который меняли каждое утро."
        ),
        "clues": [
            {"id": "c1", "loc": "Мастерская", "text": "🧾 **Чек:** Срочная огранка синего кварца за наличные."},
            {"id": "c2", "loc": "Витрина", "text": "🧥 **Пыльца:** На бархате осталась пыльца редких жёлтых лилий из VIP-ложи."},
            {"id": "c3", "loc": "Серверная", "text": "💻 **Лог:** Код сработал с первой попытки в 19:12 во время речи директора."},
            {"id": "c4", "loc": "Кабинет", "text": "🕶 **Очки:** На стекле очков куратора свежая царапина от твёрдого камня."},
        ],
        "hints": [
            "🔎 Подсказка I: Директор в 19:12 был на сцене перед всем залом.",
            "🧠 Подсказка II: Сопоставь пыльцу из VIP-ложи и царапину на очках.",
        ],
        "suspects": {
            "director": {
                "name": "🎤 Директор (Артур)",
                "alibi": "«В 19:12 я говорил речь на сцене при свидетелях.»",
            },
            "curator": {
                "name": "🖼 Куратор (Елена)",
                "alibi": "«Заходила в VIP-ложу поправить лилии. Код знала, но к витрине не подходила.»",
            },
            "guard": {
                "name": "🛡 Охранник (Денис)",
                "alibi": "«Дежурил у входа, в 19:10 вышел на балкон подышать. В VIP-ложе не был.»",
            },
        },
        "culprit": "curator",
        "explanation": (
            "Виновник — **Куратор Елена**! 🎯\n\n"
            "Она знала код, была у лилий в VIP-ложе, а царапина на очках выдала контакт с камнем."
        ),
    },
    "case_3": {
        "title": "🚂 Дело №3: Тайна ночного экспресса",
        "difficulty": "🔴 Сложное",
        "reward_xp": 240,
        "entry_hint": "💡 Подсказка на входе: сопоставь материал нити на окне с одеждой подозреваемых.",
        "intro": (
            "В безостановочном поезде из купе журналиста пропала флешка. "
            "Дверь закрыта изнутри на цепочку, но окно приоткрыто."
        ),
        "clues": [
            {"id": "c1", "loc": "Окно", "text": "🧣 **Нить:** На защёлке осталась тёмно-зелёная шерстяная нить."},
            {"id": "c2", "loc": "Пол", "text": "🕰 **Часы:** Остановились в 02:15. В 02:10 поезд вошёл в тоннель."},
            {"id": "c3", "loc": "Коридор", "text": "🧤 **Перчатка:** Кожаная перчатка с запахом машинного масла."},
            {"id": "c4", "loc": "Столик", "text": "🍵 **Чашки:** Две тёплые чашки — с мятой и бергамотом."},
        ],
        "hints": [
            "🔎 Подсказка I: Масло на перчатке — отвлекающий след от работы механика.",
            "🧠 Подсказка II: У кого из подозреваемых был именно шерстяной свитер нужного цвета?",
        ],
        "suspects": {
            "mechanic": {
                "name": "🔧 Проводник (Игорь)",
                "alibi": "«Чинил отопление до 02:30. Ношу форму, не шерстяной свитер.»",
            },
            "writer": {
                "name": "✍️ Писательница (Нора)",
                "alibi": "«Заходила к журналисту на чай с бергамотом в 02:10.»",
            },
            "diplomat": {
                "name": "🎩 Дипломат (Олег)",
                "alibi": "«Был в вагоне-ресторане в тёмно-зелёном кашемировом свитере.»",
            },
        },
        "culprit": "diplomat",
        "explanation": (
            "Виновник — **Дипломат Олег**! 🎯\n\n"
            "Тёмно-зелёная шерстяная нить на окне совпала с его свитером."
        ),
    },
}

ACHIEVEMENTS = {
    "first_clue": ("🔎 Первый след", "Найди первую улику"),
    "first_case": ("🕵️ Дело закрыто", "Раскрой первое дело"),
    "no_hints": ("🧠 Чистая дедукция", "Раскрой дело без подсказок"),
    "coop_player": ("👥 Командный ум", "Вступи в командное лобби или создай его"),
    "xp_300": ("⭐ Мастер XP", "Набери 300+ XP"),
    "all_cases": ("🏆 Легенда архива", "Раскрой все дела"),
}

# ===================== ХРАНИЛИЩЕ =====================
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
            "xp": 0,
            "solved": [],
            "streak": 0,
            "achievements": [],
            "joined": datetime.now().strftime("%d.%m.%Y"),
            "active_cases": {},      # cid: {"found_clues": [], "hints_used": 0, "started": True}
            "settings": {
                "auto_hints": True,
                "compact_mode": False,
                "notify_badges": True,
            },
        }
        save_data(DB)
    else:
        u = DB["users"][uid]
        u["name"] = name
        u.setdefault("xp", 0)
        u.setdefault("solved", [])
        u.setdefault("streak", 0)
        u.setdefault("achievements", [])
        u.setdefault("active_cases", {})
        u.setdefault("settings", {"auto_hints": True, "compact_mode": False, "notify_badges": True})
    return DB["users"][uid]

def total_clues_found(profile) -> int:
    found = set()
    for cid, state in profile["active_cases"].items():
        for clue_id in state.get("found_clues", []):
            found.add(f"{cid}:{clue_id}")
    return len(found)

def unlock_achievement(profile, key: str) -> list:
    unlocked = []
    if key in ACHIEVEMENTS and key not in profile["achievements"]:
        profile["achievements"].append(key)
        unlocked.append(ACHIEVEMENTS[key][0])
    if profile["xp"] >= 300 and "xp_300" not in profile["achievements"]:
        profile["achievements"].append("xp_300")
        unlocked.append(ACHIEVEMENTS["xp_300"][0])
    if len(profile["solved"]) >= len(CASES) and "all_cases" not in profile["achievements"]:
        profile["achievements"].append("all_cases")
        unlocked.append(ACHIEVEMENTS["all_cases"][0])
    return unlocked

def ensure_case_state(profile, cid: str):
    if cid not in profile["active_cases"]:
        profile["active_cases"][cid] = {"found_clues": [], "hints_used": 0, "started": True}
    return profile["active_cases"][cid]

# ===================== КЛАВИАТУРЫ =====================
def dashboard_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🆕 NEW CASE — Начать расследование", callback_data="menu_cases")],
        [
            InlineKeyboardButton("📂 Мои дела", callback_data="menu_my_cases"),
            InlineKeyboardButton("🏅 Достижения", callback_data="menu_ach"),
        ],
        [
            InlineKeyboardButton("👤 Профиль", callback_data="menu_profile"),
            InlineKeyboardButton("⚙️ Настройки", callback_data="menu_settings"),
        ],
        [
            InlineKeyboardButton("👥 Лобби с друзьями", callback_data="menu_coop"),
            InlineKeyboardButton("🏆 Топ", callback_data="menu_top"),
        ],
    ])

def back_dash_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⬅️ На дашборд", callback_data="menu_main")]
    ])

# ===================== ЭКРАНЫ =====================
def render_dashboard(user_name: str, profile: dict) -> str:
    clues_cnt = total_clues_found(profile)
    xp = profile["xp"]
    rank = "Новичок"
    if xp >= 500:
        rank = "Шерлок 🎩"
    elif xp >= 250:
        rank = "Инспектор 🕵️"
    elif xp >= 120:
        rank = "Аналитик 📋"

    auto_tip = ""
    if profile["settings"].get("auto_hints", True):
        unsolved = [c for cid, c in CASES.items() if cid not in profile["solved"]]
        if unsolved:
            auto_tip = f"\n💡 *Подсказка дня:* начни с дела «{unsolved[0]['title']}» — там {unsolved[0]['reward_xp']} XP."

    return (
        f"🔍 **MYSTERY CASE** — {user_name}\n"
        f"Звание: **{rank}** | Серия: **{profile['streak']}** 🔥\n\n"
        f"🧩 **Найдено улик:** `{clues_cnt}`\n"
        f"⭐ **Очки детектива:** `{xp} XP`\n"
        f"{auto_tip}\n\n"
        "Выбирай раздел ниже:"
    )

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    profile = get_user(user.id, user.first_name)

    if context.args and context.args[0].startswith("room_"):
        room_id = context.args[0].replace("room_", "")
        room = DB["rooms"].get(room_id)
        if not room:
            await update.message.reply_text("⚠️ Комната не найдена.", reply_markup=dashboard_kb())
            return
        uid = str(user.id)
        if uid not in room["players"]:
            room["players"][uid] = user.first_name
            unlock_achievement(profile, "coop_player")
            save_data(DB)
        await show_room(update.message, room_id, context.bot.username)
        return

    await update.message.reply_text(
        render_dashboard(user.first_name, profile),
        parse_mode="Markdown",
        reply_markup=dashboard_kb(),
    )

async def show_case(query, cid: str, profile: dict):
    case = CASES[cid]
    state = ensure_case_state(profile, cid)
    found = len(state["found_clues"])
    total = len(case["clues"])
    done_badge = "✅ РАСКРЫТО\n" if cid in profile["solved"] else ""
    hint_block = f"\n{case['entry_hint']}\n" if profile["settings"].get("auto_hints", True) else "\n"

    text = (
        f"{done_badge}**{case['title']}**\n"
        f"{case['difficulty']} • Награда: **+{case['reward_xp']} XP**\n"
        f"🧩 Улики: **{found}/{total}** • 💡 Подсказок взято: **{state['hints_used']}/{len(case['hints'])}**\n"
        f"{hint_block}\n"
        f"{case['intro']}"
    )
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton(f"🔎 Осмотреть локации ({found}/{total})", callback_data=f"case_clues_{cid}")],
        [
            InlineKeyboardButton("🗣 Допросы", callback_data=f"case_suspects_{cid}"),
            InlineKeyboardButton(f"💡 Подсказка ({state['hints_used']}/{len(case['hints'])})", callback_data=f"case_hint_{cid}"),
        ],
        [InlineKeyboardButton("⚖️ Вынести обвинение", callback_data=f"case_accuse_{cid}")],
        [InlineKeyboardButton("⬅️ К списку дел", callback_data="menu_cases")],
    ])
    await query.edit_message_text(text, parse_mode="Markdown", reply_markup=kb)

async def show_room(target_msg, room_id: str, bot_username: str, edit: bool = False):
    room = DB["rooms"].get(room_id)
    if not room:
        return
    case = CASES[room["case_id"]]
    players = "\n".join([f"• 🕵️ {n}" for n in room["players"].values()])
    link = f"https://t.me/{bot_username}?start=room_{room_id}"
    text = (
        f"👥 **Лобби #{room_id}**\n"
        f"📂 {case['title']}\n"
        f"👮 Игроки ({len(room['players'])}):\n{players}\n\n"
        f"🔗 Приглашение: `{link}`"
    )
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("⚖️ Голосовать", callback_data=f"room_vote_{room_id}")],
        [InlineKeyboardButton("🔄 Обновить", callback_data=f"room_ref_{room_id}")],
        [InlineKeyboardButton("⬅️ На дашборд", callback_data="menu_main")],
    ])
    if edit:
        await target_msg.edit_text(text, parse_mode="Markdown", reply_markup=kb)
    else:
        await target_msg.reply_text(text, parse_mode="Markdown", reply_markup=kb)

# ===================== КНОПКИ =====================
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user = query.from_user
    profile = get_user(user.id, user.first_name)

    if data == "menu_main":
        await query.edit_message_text(
            render_dashboard(user.first_name, profile),
            parse_mode="Markdown",
            reply_markup=dashboard_kb(),
        )

    elif data == "menu_cases":
        rows = []
        for cid, case in CASES.items():
            mark = "✅ " if cid in profile["solved"] else ("🟡 " if cid in profile["active_cases"] else "🆕 ")
            rows.append([InlineKeyboardButton(f"{mark}{case['title']} • {case['difficulty']}", callback_data=f"case_open_{cid}")])
        rows.append([InlineKeyboardButton("⬅️ На дашборд", callback_data="menu_main")])
        await query.edit_message_text("📂 **Выбор дела:**", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(rows))

    elif data == "menu_my_cases":
        active = profile["active_cases"]
        solved = profile["solved"]
        lines = []
        if active:
            lines.append("🟡 **В работе:**")
            for cid, st in active.items():
                if cid not in solved:
                    c = CASES[cid]
                    lines.append(f"• {c['title']} — улик {len(st['found_clues'])}/{len(c['clues'])}")
        if solved:
            lines.append("\n✅ **Раскрытые дела:**")
            for cid in solved:
                lines.append(f"• {CASES[cid]['title']}")
        if not lines:
            lines = ["Пока нет начатых дел. Нажми **NEW CASE**, чтобы начать!"]
        rows = [[InlineKeyboardButton(f"Открыть {CASES[cid]['title'][:24]}…", callback_data=f"case_open_{cid}")] for cid in list(active.keys())[:3]]
        rows.append([InlineKeyboardButton("⬅️ На дашборд", callback_data="menu_main")])
        await query.edit_message_text("🗂 **Мои дела**\n\n" + "\n".join(lines), parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(rows))

    elif data == "menu_ach":
        lines = []
        for k, (title, desc) in ACHIEVEMENTS.items():
            got = "🏅" if k in profile["achievements"] else "🔒"
            lines.append(f"{got} **{title}** — _{desc}_")
        await query.edit_message_text("🏅 **Достижения**\n\n" + "\n".join(lines), parse_mode="Markdown", reply_markup=back_dash_kb())

    elif data == "menu_profile":
        text = (
            f"👤 **Профиль детектива**\n\n"
            f"• Имя: **{profile['name']}**\n"
            f"• Очки: **{profile['xp']} XP**\n"
            f"• Улик найдено: **{total_clues_found(profile)}**\n"
            f"• Раскрыто дел: **{len(profile['solved'])}/{len(CASES)}**\n"
            f"• Ачивок: **{len(profile['achievements'])}/{len(ACHIEVEMENTS)}**\n"
            f"• В игре с: {profile['joined']}"
        )
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=back_dash_kb())

    elif data == "menu_settings":
        s = profile["settings"]
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton(f"💡 Авто-подсказки при входе: {'ВКЛ' if s['auto_hints'] else 'ВЫКЛ'}", callback_data="set_toggle_hints")],
            [InlineKeyboardButton(f"🏅 Уведомления об ачивках: {'ВКЛ' if s['notify_badges'] else 'ВЫКЛ'}", callback_data="set_toggle_badges")],
            [InlineKeyboardButton("🗑 Сбросить прогресс", callback_data="set_reset_ask")],
            [InlineKeyboardButton("⬅️ На дашборд", callback_data="menu_main")],
        ])
        await query.edit_message_text("⚙️ **Настройки**", parse_mode="Markdown", reply_markup=kb)

    elif data == "set_toggle_hints":
        profile["settings"]["auto_hints"] = not profile["settings"].get("auto_hints", True)
        save_data(DB)
        await query.edit_message_text("✅ Настройка авто-подсказок обновлена.", reply_markup=back_dash_kb())

    elif data == "set_toggle_badges":
        profile["settings"]["notify_badges"] = not profile["settings"].get("notify_badges", True)
        save_data(DB)
        await query.edit_message_text("✅ Настройка уведомлений обновлена.", reply_markup=back_dash_kb())

    elif data == "set_reset_ask":
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("⚠️ Да, обнулить всё", callback_data="set_reset_yes")],
            [InlineKeyboardButton("Отмена", callback_data="menu_settings")],
        ])
        await query.edit_message_text("Сбросить XP, улики и достижения?", reply_markup=kb)

    elif data == "set_reset_yes":
        DB["users"].pop(str(user.id), None)
        save_data(DB)
        fresh = get_user(user.id, user.first_name)
        await query.edit_message_text(render_dashboard(user.first_name, fresh), parse_mode="Markdown", reply_markup=dashboard_kb())

    elif data == "menu_top":
        top = sorted(DB["users"].values(), key=lambda x: x["xp"], reverse=True)[:10]
        medals = ["🥇", "🥈", "🥉"]
        lines = [f"{medals[i] if i < 3 else f'{i+1}.'} **{u['name']}** — {u['xp']} XP" for i, u in enumerate(top)]
        await query.edit_message_text("🏆 **Рейтинг детективов**\n\n" + "\n".join(lines or ["Пока пусто"]), parse_mode="Markdown", reply_markup=back_dash_kb())

    elif data == "case_open_":
        pass

    elif data.startswith("case_open_"):
        cid = data.replace("case_open_", "")
        ensure_case_state(profile, cid)
        save_data(DB)
        await show_case(query, cid, profile)

    elif data.startswith("case_clues_"):
        cid = data.replace("case_clues_", "")
        case = CASES[cid]
        state = ensure_case_state(profile, cid)
        rows = []
        opened_texts = []
        for cl in case["clues"]:
            if cl["id"] in state["found_clues"]:
                opened_texts.append(f"📍 *{cl['loc']}*: {cl['text']}")
            else:
                rows.append([InlineKeyboardButton(f"🔍 Осмотреть: {cl['loc']}", callback_data=f"clue_take_{cid}_{cl['id']}")])
        rows.append([InlineKeyboardButton("⬅️ К делу", callback_data=f"case_open_{cid}")])
        body = "\n\n".join(opened_texts) if opened_texts else "_Пока улик нет — нажми на локацию ниже._"
        await query.edit_message_text(f"🧩 **Улики ({len(state['found_clues'])}/{len(case['clues'])})**\n\n{body}", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(rows))

    elif data.startswith("clue_take_"):
        _, _, cid, cl_id = data.split("_", 3)
        parts = data.replace("clue_take_", "").rsplit("_", 1)
        cid, cl_id = parts[0], parts[1]
        state = ensure_case_state(profile, cid)
        badges = []
        if cl_id not in state["found_clues"]:
            state["found_clues"].append(cl_id)
            profile["xp"] += 15
            badges = unlock_achievement(profile, "first_clue")
            save_data(DB)
        extra = f"\n🏅 Новое достижение: {', '.join(badges)}" if (badges and profile["settings"].get("notify_badges", True)) else ""
        await query.answer(f"+15 XP! Улика найдена.{extra}", show_alert=bool(extra))
        # Перерисовать улики
        case = CASES[cid]
        rows = []
        opened_texts = []
        for cl in case["clues"]:
            if cl["id"] in state["found_clues"]:
                opened_texts.append(f"📍 *{cl['loc']}*: {cl['text']}")
            else:
                rows.append([InlineKeyboardButton(f"🔍 Осмотреть: {cl['loc']}", callback_data=f"clue_take_{cid}_{cl['id']}")])
        rows.append([InlineKeyboardButton("⬅️ К делу", callback_data=f"case_open_{cid}")])
        body = "\n\n".join(opened_texts)
        await query.edit_message_text(f"🧩 **Улики ({len(state['found_clues'])}/{len(case['clues'])})**\n\n{body}", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(rows))

    elif data.startswith("case_hint_"):
        cid = data.replace("case_hint_", "")
        case = CASES[cid]
        state = ensure_case_state(profile, cid)
        idx = state["hints_used"]
        if idx < len(case["hints"]):
            hint = case["hints"][idx]
            state["hints_used"] += 1
            profile["xp"] = max(0, profile["xp"] - 10)
            save_data(DB)
            msg = f"💡 **Подсказка #{idx+1}** (-10 XP):\n\n{hint}"
        else:
            msg = "💡 Все подсказки по этому делу уже открыты."
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ К делу", callback_data=f"case_open_{cid}")]])
        await query.edit_message_text(msg, parse_mode="Markdown", reply_markup=kb)

    elif data.startswith("case_suspects_"):
        cid = data.replace("case_suspects_", "")
        case = CASES[cid]
        lines = [f"**{s['name']}**\n{s['alibi']}" for s in case["suspects"].values()]
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ К делу", callback_data=f"case_open_{cid}")]])
        await query.edit_message_text("🗣 **Допросы**\n\n" + "\n\n".join(lines), parse_mode="Markdown", reply_markup=kb)

    elif data.startswith("case_accuse_"):
        cid = data.replace("case_accuse_", "")
        case = CASES[cid]
        rows = [[InlineKeyboardButton(s["name"], callback_data=f"verdict_{cid}_{sk}")] for sk, s in case["suspects"].items()]
        rows.append([InlineKeyboardButton("⬅️ К делу", callback_data=f"case_open_{cid}")])
        await query.edit_message_text("⚖️ **Кто виновен?**", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(rows))

    elif data.startswith("verdict_"):
        parts = data.replace("verdict_", "").rsplit("_", 1)
        cid, chosen = parts[0], parts[1]
        case = CASES[cid]
        state = ensure_case_state(profile, cid)
        if chosen == case["culprit"]:
            badges = []
            reward_msg = ""
            if cid not in profile["solved"]:
                profile["solved"].append(cid)
                profile["xp"] += case["reward_xp"]
                profile["streak"] += 1
                badges.extend(unlock_achievement(profile, "first_case"))
                if state["hints_used"] == 0:
                    badges.extend(unlock_achievement(profile, "no_hints"))
                badges.extend(unlock_achievement(profile, "xp_300"))
                badges.extend(unlock_achievement(profile, "all_cases"))
                save_data(DB)
                reward_msg = f"\n\n✨ **+{case['reward_xp']} XP!**"
            if badges and profile["settings"].get("notify_badges", True):
                reward_msg += "\n🏅 Получено: " + ", ".join(badges)
            text = f"🎉 **Дело раскрыто!**\n\n{case['explanation']}{reward_msg}"
        else:
            profile["streak"] = 0
            save_data(DB)
            text = "❌ **Неверно.** Сверь улики и подсказки и попробуй ещё раз."
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ На дашборд", callback_data="menu_main")]])
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=kb)

    elif data == "menu_coop":
        rows = [[InlineKeyboardButton(f"➕ {c['title']}", callback_data=f"coop_new_{cid}")] for cid, c in CASES.items()]
        rows.append([InlineKeyboardButton("⬅️ На дашборд", callback_data="menu_main")])
        await query.edit_message_text("👥 **Создать командное лобби:**", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(rows))

    elif data.startswith("coop_new_"):
        cid = data.replace("coop_new_", "")
        room_id = uuid.uuid4().hex[:6].upper()
        DB["rooms"][room_id] = {"case_id": cid, "host": str(user.id), "players": {str(user.id): user.first_name}, "votes": {}}
        unlock_achievement(profile, "coop_player")
        save_data(DB)
        await show_room(query.message, room_id, context.bot.username, edit=True)

    elif data.startswith("room_ref_"):
        await show_room(query.message, data.replace("room_ref_", ""), context.bot.username, edit=True)

    elif data.startswith("room_vote_"):
        rid = data.replace("room_vote_", "")
        room = DB["rooms"].get(rid)
        if not room:
            return
        case = CASES[room["case_id"]]
        rows = [[InlineKeyboardButton(s["name"], callback_data=f"room_cast_{rid}_{sk}")] for sk, s in case["suspects"].items()]
        rows.append([InlineKeyboardButton("⬅️ Назад", callback_data=f"room_ref_{rid}")])
        await query.edit_message_text("⚖️ **Голос команды:**", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(rows))

    elif data.startswith("room_cast_"):
        rid, sk = data.replace("room_cast_", "").split("_", 1)
        room = DB["rooms"].get(rid)
        if not room:
            return
        room["votes"][str(user.id)] = sk
        case = CASES[room["case_id"]]
        ok = sk == case["culprit"]
        if ok:
            profile["xp"] += case["reward_xp"] // 2
        save_data(DB)
        msg = f"✅ Верно! +{case['reward_xp']//2} XP" if ok else "❌ Мимо, обсудите улики в чате."
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ В лобби", callback_data=f"room_ref_{rid}")]])
        await query.edit_message_text(msg, parse_mode="Markdown", reply_markup=kb)

async def cmd_cases(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    profile = get_user(user.id, user.first_name)
    rows = [
        [InlineKeyboardButton(f"{c['title']} • {c['difficulty']}", callback_data=f"case_open_{cid}")]
        for cid, c in CASES.items()
    ]
    rows.append([InlineKeyboardButton("⬅️ На дашборд", callback_data="menu_main")])
    await update.message.reply_text("📂 **Выбор дела:**", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(rows))

async def cmd_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    profile = get_user(user.id, user.first_name)
    text = (
        f"👤 **Профиль детектива**\n\n"
        f"• Имя: **{profile['name']}**\n"
        f"• Очки: **{profile['xp']} XP**\n"
        f"• Улик найдено: **{total_clues_found(profile)}**"
    )
    await update.message.reply_text(text, parse_mode="Markdown", reply_markup=back_dash_kb())

async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "ℹ️ Команды: /start — дашборд, /cases — дела, /profile — профиль, /help — справка.",
        reply_markup=back_dash_kb(),
    )

async def post_init(app: Application):
    await app.bot.set_my_commands([
        BotCommand("start", "Главный экран и статистика"),
        BotCommand("cases", "Список расследований"),
        BotCommand("profile", "Профиль и XP"),
        BotCommand("help", "Справка по игре"),
    ])

def main():
    token = os.environ.get("BOT_TOKEN")
    if not token:
        raise ValueError("Не задана переменная окружения BOT_TOKEN!")
    app = Application.builder().token(token).post_init(post_init).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cases", cmd_cases))
    app.add_handler(CommandHandler("profile", cmd_profile))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CallbackQueryHandler(button_handler))
    print("Mystery Case v2 запущен!")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
