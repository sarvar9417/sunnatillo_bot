import asyncio
import sqlite3
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

if not TOKEN or not ADMIN_ID:
    raise ValueError("BOT_TOKEN va ADMIN_ID environment variable orqali berilishi kerak")

bot = Bot(token=TOKEN)
dp = Dispatcher(storage=MemoryStorage())

conn = sqlite3.connect("bot.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    name TEXT,
    phone TEXT,
    message TEXT,
    status TEXT DEFAULT 'jarayonda',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")
conn.commit()


class Form(StatesGroup):
    name = State()
    phone = State()
    message = State()


phone_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(
                text="📞 Raqam yuborish",
                request_contact=True
            )
        ]
    ],
    resize_keyboard=True
)


@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await message.answer("👋 Assalomu alaykum!\n\nIsmingizni yuboring:")
    await state.set_state(Form.name)


@dp.message(Form.name)
async def get_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("📞 Telefon raqamingizni yuboring:", reply_markup=phone_keyboard)
    await state.set_state(Form.phone)


@dp.message(Form.phone, F.contact)
async def get_phone(message: Message, state: FSMContext):
    await state.update_data(phone=message.contact.phone_number)
    await message.answer("📝 Murojaatingizni yozing:")
    await state.set_state(Form.message)


@dp.message(Form.message)
async def get_message(message: Message, state: FSMContext):
    await state.update_data(message=message.text)
    data = await state.get_data()
    user = message.from_user

    cursor.execute("""
    INSERT INTO requests (user_id, name, phone, message)
    VALUES (?, ?, ?, ?)
    """, (user.id, data['name'], data['phone'], data['message']))
    conn.commit()

    text = f"""
📥 YANGI MUROJAAT

👤 Ism: {data['name']}
📞 Telefon: {data['phone']}

🆔 Telegram ID: {user.id}
👤 Username: @{user.username if user.username else 'Mavjud emas'}
📛 Telegram ismi: {user.full_name}

💬 Murojaat:
{data['message']}
"""

    await bot.send_message(ADMIN_ID, text)
    await message.answer("✅ Murojaatingiz muvaffaqiyatli qabul qilindi!")
    await state.clear()


@dp.message(Command("status"))
async def set_status(message: Message):
    if message.from_user.id != ADMIN_ID:
        return

    try:
        args = message.text.split(maxsplit=2)
        user_id = int(args[1])
        status = args[2]

        statuses = {
            "jarayonda": "⏳ Murojaatingiz ko'rib chiqilmoqda",
            "hal": "✅ Murojaatingiz hal qilindi",
            "bekor": "❌ Murojaatingiz bekor qilindi"
        }

        if status not in statuses:
            await message.answer(
                "❌ Status noto'g'ri!\n\n"
                "Mavjud statuslar:\n"
                "jarayonda\nhal\nbekor"
            )
            return

        cursor.execute("UPDATE requests SET status = ? WHERE user_id = ?", (status, user_id))
        conn.commit()

        await bot.send_message(chat_id=user_id, text=statuses[status])
        await message.answer("✅ Status yuborildi!")

    except Exception:
        await message.answer("❌ Format noto'g'ri!\n\nMisol:\n/status 123456789 hal")


@dp.message(Command("reply"))
async def reply_user(message: Message):
    if message.from_user.id != ADMIN_ID:
        return

    try:
        args = message.text.split(maxsplit=2)
        user_id = int(args[1])
        reply_text = args[2]

        await bot.send_message(chat_id=user_id, text=f"📩 Admin javobi:\n\n{reply_text}")
        await message.answer("✅ Javob yuborildi!")

    except Exception:
        await message.answer("❌ Format noto'g'ri!\n\nTo'g'ri format:\n/reply USER_ID xabar")


@dp.callback_query(F.data == "last_requests")
async def last_requests(callback):
    cursor.execute("""
    SELECT user_id, message, status
    FROM requests
    ORDER BY id DESC
    LIMIT 5
    """)
    rows = cursor.fetchall()

    if not rows:
        await callback.message.answer("❌ Murojaatlar mavjud emas")
        return

    text = "📜 Oxirgi murojaatlar\n\n"
    for row in rows:
        user_id, msg, status = row
        text += f"👤 {user_id}\n📝 {msg[:30]}\n📌 {status}\n\n"

    await callback.message.answer(text)


@dp.message(Command("admin"))
async def admin_panel(message: Message):
    if message.from_user.id != ADMIN_ID:
        return

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📊 Statistika", callback_data="stats")],
            [InlineKeyboardButton(text="📜 Oxirgi murojaatlar", callback_data="last_requests")]
        ]
    )
    await message.answer("👨‍💼 Admin panel:", reply_markup=keyboard)


@dp.callback_query(F.data == "stats")
async def stats(callback):
    cursor.execute("SELECT COUNT(*), COUNT(CASE WHEN status='hal' THEN 1 END) FROM requests")
    total, resolved = cursor.fetchone()
    await callback.message.answer(f"📊 Statistika\n\nJami: {total}\nHal qilingan: {resolved}\nKutilayotgan: {total - resolved}")


async def main():
    print("Bot ishga tushdi...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
