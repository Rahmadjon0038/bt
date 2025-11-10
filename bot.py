import asyncio
import json
import re
from aiogram import Bot, Dispatcher, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command

# ================= CONFIG =================
API_TOKEN = "7825639123:AAG3N0yJS0SQQYK9K1QTrwQk2_JJ_HeIIdg"
ADMINS = [6267985528,1392321772]
ORDERS_FILE = "orders.json"
# ==========================================

bot = Bot(token=API_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

PRODUCTS = {
    "Бел Алма Отбор(навал)": {"narx": 1250, "qop": 1350, "emoji":"✅"},
    "Бел Алма ✅ АРЕШКА (навал)": {"narx": 1250, "qop": 1350, "emoji":"✅"},
    "Бел Алма ✅ СЕМЕЧКА (навал)": {"narx": 1250, "qop": 1350, "emoji":"✅"},
    "Бел Алма ✅ ХОКА (навал)": {"narx": 1050, "qop": 1150, "emoji":"✅"},
    "Бел Алма МИКС “ШТИП” (навал)": {"narx": 1150, "qop": 1250, "emoji":"✅"},
}

VILOYATLAR = [
    "Andijon", "Buxoro", "Farg'ona", "Jizzax", "Qashqadaryo", "Navoiy",
    "Namangan", "Samarqand", "Sirdaryo", "Surxondaryo", "Toshkent", "Xorazm"
]

user_state = {}
ORDERS = {}
answered_users = set()  # Guruhda bir martalik javob olgan foydalanuvchilar

# ===== JSON =====
def save_orders():
    with open(ORDERS_FILE, "w", encoding="utf-8") as f:
        json.dump(ORDERS, f, ensure_ascii=False, indent=4)

def load_orders():
    global ORDERS
    try:
        with open(ORDERS_FILE, "r", encoding="utf-8") as f:
            ORDERS = json.load(f)
            ORDERS = {int(k): v for k, v in ORDERS.items()}
    except FileNotFoundError:
        ORDERS = {}

# ===== Keyboards =====
def main_menu():
    keyboard = []
    for name, p in PRODUCTS.items():
        keyboard.append([InlineKeyboardButton(text=f"{p['emoji']} {name}", callback_data=f"product_{name}")])

    keyboard.append([
        InlineKeyboardButton(text="📞 Telefon", callback_data="show_phone"),
        InlineKeyboardButton(text="📍 Manzil", callback_data="show_location"),
        InlineKeyboardButton(text="🆘 Yordam", callback_data="help")
    ])

    keyboard.append([
        InlineKeyboardButton(text="📦 Buyurtmalar", callback_data="admin_orders"),
        InlineKeyboardButton(text="📊 Statistika", callback_data="admin_stats"),
        InlineKeyboardButton(text="⚙️ Sozlamalar", callback_data="admin_settings")
    ])

    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def ask_phone():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📞 Telefonni yuborish", request_contact=True)],
            [KeyboardButton(text="🔙 Ortga"), KeyboardButton(text="🏠 Bosh menyu")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )

def ask_location():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📍 GPS manzilni yuborish", request_location=True)],
            [KeyboardButton(text="🔙 Ortga"), KeyboardButton(text="🏠 Bosh menyu")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )

def viloyat_buttons():
    keyboard = []
    row = []
    for i, v in enumerate(VILOYATLAR, start=1):
        row.append(InlineKeyboardButton(text=f"📌 {v}", callback_data=f"viloyat_{v}"))
        if i % 3 == 0:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def ask_ton():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔙 Ortga"), KeyboardButton(text="🏠 Bosh menyu")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )

def admin_back_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔙 Ortga"), KeyboardButton(text="🏠 Bosh menyu")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )

def order_buttons(user_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Qabul qilindi", callback_data=f"order_accept_{user_id}"),
            InlineKeyboardButton(text="❌ Bekor qilindi", callback_data=f"order_reject_{user_id}")
        ]
    ])

# ===== Progress bar =====
async def delivery_progress(user_id):
    steps = [
        "⬜⬜⬜⬜⬜⬜⬜⬜⬜⬜ 0%",
        "🟩⬜⬜⬜⬜⬜⬜⬜⬜⬜ 10%",
        "🟩🟩⬜⬜⬜⬜⬜⬜⬜⬜ 20%",
        "🟩🟩🟩⬜⬜⬜⬜⬜⬜⬜ 30%",
        "🟩🟩🟩🟩⬜⬜⬜⬜⬜⬜ 40%",
        "🟩🟩🟩🟩🟩⬜⬜⬜⬜⬜ 50%",
        "🟩🟩🟩🟩🟩🟩⬜⬜⬜⬜ 60%",
        "🟩🟩🟩🟩🟩🟩🟩⬜⬜⬜ 70%",
        "🟩🟩🟩🟩🟩🟩🟩🟩⬜⬜ 80%",
        "🟩🟩🟩🟩🟩🟩🟩🟩🟩⬜ 90%",
        "🟩🟩🟩🟩🟩🟩🟩🟩🟩🟩 100% ✅"
    ]
    msg = await bot.send_message(user_id, "🚚 Buyurtma yetkazilmoqda:\n" + steps[0])
    for s in steps[1:]:
        await asyncio.sleep(2)
        await msg.edit_text("🚚 Buyurtma yetkazilmoqda:\n" + s)

# ===== /start handler =====
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    uid = message.from_user.id
    user_state[uid] = {"step": "menu"}
    await message.reply(
        "📦 Xush kelibsiz! Mahsulotlar menyusi:",
        reply_markup=main_menu()
    )

# ===== Guruh → shaxsiy chat yo‘naltirish =====
@dp.message()
async def handle_message(message: types.Message):
    uid = message.from_user.id
    text = (message.text or "").strip()

    # Guruhda yozsa va hali javob bermagan bo‘lsa
    if message.chat.type in ["group", "supergroup"]:
        if uid not in answered_users:
            answered_users.add(uid)
            await message.reply(
                f"👋 Salom, {message.from_user.full_name}! Xush kelibsiz.\n"
                "Bizning mahsulotlar to‘g‘risida to‘liq ma’lumotni shu bot orqali ko‘rishingiz mumkin: ",
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(
                        text="🚀 Botga kirish", 
                        url=f"https://t.me/{(await bot.get_me()).username}?start={uid}"
                    )]
                ])
            )
        return

    if uid not in user_state:
        user_state[uid] = {"step": "menu"}
        await message.reply("📦 Mahsulotlar menyusi:", reply_markup=main_menu())
        return

    step = user_state[uid].get("step", "menu")

    if text == "🏠 Bosh menyu":
        user_state[uid] = {"step": "menu"}
        await message.reply("📦 Mahsulotlar menyusi:", reply_markup=main_menu())
        return
    if text == "🔙 Ortga":
        if step == "address":
            user_state[uid]["step"] = "phone"
            await message.reply("📞 Telefon raqamingizni yuboring:", reply_markup=ask_phone())
        elif step == "ton":
            user_state[uid]["step"] = "address"
            await message.reply("📍 Manzilingizni yuboring yoki viloyatingizni tanlang:", reply_markup=viloyat_buttons())
        return

    if step == "phone":
        phone_number = None
        if message.contact:
            phone_number = message.contact.phone_number
        else:
            digits = re.sub(r'\D', '', text)
            if len(digits) >= 9:
                phone_number = "+" + digits if not text.startswith("+") else text
        if not phone_number:
            await message.reply("❌ Iltimos, to‘g‘ri telefon raqami yuboring.", reply_markup=ask_phone())
            return
        user_state[uid]["phone"] = phone_number
        user_state[uid]["step"] = "address"
        await message.reply("📍 Manzilingizni yuboring yoki viloyatingizni tanlang:", reply_markup=viloyat_buttons())
        return

    if step == "address":
        if message.location:
            user_state[uid]["address"] = f"{message.location.latitude}, {message.location.longitude}"
            user_state[uid]["step"] = "ton"
            await message.reply("⚖️ Nechi tonna olmoqchisiz? Son bilan yozing:", reply_markup=ask_ton())
        else:
            await message.reply("❌ Iltimos viloyat tugmasini bosing yoki GPS manzil yuboring:", reply_markup=viloyat_buttons())
        return

    if step == "ton":
        if text.isdigit() and int(text) > 0:
            user_state[uid]["ton"] = int(text)
        else:
            await message.reply("❌ Iltimos to‘g‘ri son kiriting.", reply_markup=ask_ton())
            return
        order = user_state[uid]
        order['status'] = "new"
        ORDERS[uid] = order
        save_orders()
        del user_state[uid]
        for admin in ADMINS:
            try:
                await bot.send_message(admin,
                    f"🆕 Yangi buyurtma:\n👤 {order.get('product','')}\n💲 Narx: {order.get('narx','')}\n🔥 Qop: {order.get('qop','')}\n⚖️ {order['ton']} tonna\n📞 {order['phone']}\n📍 {order['address']}",
                    reply_markup=order_buttons(uid))
            except: pass
        await message.reply("✅ Buyurtmangiz qabul qilindi! Tez orada adminlar bog‘lanadi.")
        asyncio.create_task(delivery_progress(uid))
        return

# ===== Callback handler =====
@dp.callback_query()
async def callback_handler(query: types.CallbackQuery):
    uid = query.from_user.id
    data = query.data

    if data.startswith("product_"):
        name = data.replace("product_", "")
        p = PRODUCTS[name]
        user_state[uid] = {"step":"phone", "product":name, "narx":p['narx'], "qop":p['qop']}
        await query.message.answer(
            f"{p['emoji']} <b>{name}</b>\n💲 Narx: {p['narx']}\n🔥 Qop: {p['qop']}\n📞 Telefon raqamingizni yuboring:",
            reply_markup=ask_phone()
        )
        return

    if data.startswith("viloyat_"):
        vil = data.replace("viloyat_", "")
        user_state[uid]["address"] = vil
        user_state[uid]["step"] = "ton"
        await query.message.answer("⚖️ Nechi tonna olmoqchisiz? Son bilan yozing:", reply_markup=ask_ton())
        return

    if data == "show_phone":
        await query.message.answer("📞 Telefon raqamingizni yozing yoki tugmani bosing:", reply_markup=ask_phone())
        return
    if data == "show_location":
        await query.message.answer("📍 Manzilingizni yozing yoki tugmani bosing:", reply_markup=ask_location())
        return
    if data == "help":
        await query.message.answer(
            "🆘 <b>Yordam:</b>\n"
            "1️⃣ Mahsulot tanlang.\n"
            "2️⃣ Telefon raqamingizni yuboring (tugma yoki yozib).\n"
            "3️⃣ Manzilingizni yuboring (GPS yoki viloyat tanlab).\n"
            "4️⃣ Nechi tonna olmoqchi ekaningizni yozing.\n"
            "Buyurtma admin tomonidan tasdiqlanadi."
        )
        return

    # Admin buyurtma tugmalari
    if data.startswith("order_accept_") or data.startswith("order_reject_"):
        if uid not in ADMINS:
            await query.answer("❌ Siz admin emassiz!", show_alert=True)
            return
        user_id = int(data.split("_")[-1])
        if data.startswith("order_accept_"):
            ORDERS[user_id]['status'] = "accepted"
            await bot.send_message(user_id, "✅ Sizning buyurtmangiz qabul qilindi!")
        else:
            ORDERS[user_id]['status'] = "rejected"
            await bot.send_message(user_id, "❌ Sizning buyurtmangiz bekor qilindi.")
        save_orders()
        await query.message.edit_reply_markup(reply_markup=None)
        await query.answer()
        return

    # Admin panel tugmalari
    if data.startswith("admin_"):
        if uid not in ADMINS:
            await query.answer("❌ Siz admin emassiz!", show_alert=True)
            return
        if data == "admin_orders":
            if not ORDERS:
                await query.message.answer("📦 Hozircha buyurtma mavjud emas.")
                await query.answer()
                return
            for user_id, order in ORDERS.items():
                keyboard = order_buttons(user_id)
                await query.message.answer(
                    f"👤 {order.get('product','')}\n⚖️ {order['ton']} tonna\n📞 {order.get('phone','')}\n📍 {order.get('address','')}\nStatus: {order['status']}",
                    reply_markup=keyboard
                )
            await query.answer()
        elif data == "admin_stats":
            new_orders = sum(1 for o in ORDERS.values() if o.get("status") == "new")
            accepted_orders = sum(1 for o in ORDERS.values() if o.get("status") == "accepted")
            rejected_orders = sum(1 for o in ORDERS.values() if o.get("status") == "rejected")
            await query.message.answer(
                f"📊 Statistika:\n🆕 Yangi buyurtmalar: {new_orders}\n✅ Qabul qilinganlar: {accepted_orders}\n❌ Bekor qilinganlar: {rejected_orders}",
                reply_markup=admin_back_menu()
            )
            await query.answer()
        elif data == "admin_settings":
            await query.message.answer("⚙️ Sozlamalar bo‘limi", reply_markup=admin_back_menu())
            await query.answer()

# ===== MAIN =====
async def main():
    load_orders()
    print("🤖 Komir bot ishga tushdi...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
