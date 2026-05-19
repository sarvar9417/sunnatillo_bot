import asyncio
from aiogram.filters import Command
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import CommandStart
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.filters import Command
from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton
)

from aiogram.filters import Command

TOKEN = "8656904667:AAH3y8DMpYfy0HEXhsHs5vBACy-nziInu9c"
ADMIN_ID = 7282970321

bot = Bot(token=TOKEN)
dp = Dispatcher(storage=MemoryStorage())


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

@dp.message(Command("status"))
async def set_status(message: Message):

    # faqat admin ishlatadi
    if message.from_user.id != ADMIN_ID:
        return

    try:
        # /status user_id holat
        args = message.text.split(maxsplit=2)

        user_id = int(args[1])
        status = args[2]

        # statuslarni tekshirish
        statuses = {
            "jarayonda": "⏳ Murojaatingiz ko‘rib chiqilmoqda",
            "hal": "✅ Murojaatingiz hal qilindi",
            "bekor": "❌ Murojaatingiz bekor qilindi"
        }

        if status not in statuses:
            await message.answer(
                "❌ Status noto‘g‘ri!\n\n"
                "Mavjud statuslar:\n"
                "jarayonda\n"
                "hal\n"
                "bekor"
            )
            return

        await bot.send_message(
            chat_id=user_id,
            text=statuses[status]
        )

        await message.answer("✅ Status yuborildi!")

    except:
        await message.answer(
            "❌ Format noto‘g‘ri!\n\n"
            "Misol:\n"
            "/status 123456789 hal"
        )



@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await message.answer(
        "👋 Assalomu alaykum!\n\nIsmingizni yuboring:"
    )
    await state.set_state(Form.name)


@dp.message(Form.name)
async def get_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)

    await message.answer(
        "📞 Telefon raqamingizni yuboring:",
        reply_markup=phone_keyboard

    )
    admin_panel = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📊 Statistika",
                    callback_data="stats"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📜 Oxirgi murojaatlar",
                    callback_data="last_requests"
                )
            ]
        ]
    )

    await state.set_state(Form.phone)


@dp.message(Form.phone, F.contact)
async def get_phone(message: Message, state: FSMContext):
    await state.update_data(phone=message.contact.phone_number)

    await message.answer(
        "📝 Murojaatingizni yozing:"
    )

    await state.set_state(Form.message)

@dp.message(Command("reply"))
async def reply_user(message: Message):

    # Faqat admin ishlata oladi
    if message.from_user.id != ADMIN_ID:
        return

    try:
        # /reply ID xabar
        args = message.text.split(maxsplit=2)

        user_id = int(args[1])
        reply_text = args[2]

        await bot.send_message(
            chat_id=user_id,
            text=f"📩 Admin javobi:\n\n{reply_text}"
        )

        await message.answer("✅ Javob yuborildi!")

    except:
        await message.answer(
            "❌ Format noto‘g‘ri!\n\n"
            "To‘g‘ri format:\n"
            "/reply USER_ID xabar"
        )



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
        await callback.message.answer(
            "❌ Murojaatlar mavjud emas"
        )
        return

    text = "📜 Oxirgi murojaatlar\n\n"

    for row in rows:

        user_id, msg, status = row

        text += (
            f"👤 {user_id}\n"
            f"📝 {msg[:30]}\n"
            f"📌 {status}\n\n"
        )

    await callback.message.answer(text)


@dp.message(Form.message)
async def get_message(message: Message, state: FSMContext):
    await state.update_data(message=message.text)

    data = await state.get_data()

    user = message.from_user

    text = f"""
📥 YANGI MUROJAAT

👤 Ism: {data['name']}
📞 Telefon: {data['phone']}

🆔 Telegram ID: {user.id}

👤 Username: @{user.username if user.username else 'Mavjud emas'}

📛 Telegram ismi:
{user.full_name}

💬 Murojaat:
{data['message']}
"""

    await bot.send_message(ADMIN_ID, text)

    await message.answer(
        "✅ Murojaatingiz muvaffaqiyatli qabul qilindi!"
    )

    await state.clear()


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

