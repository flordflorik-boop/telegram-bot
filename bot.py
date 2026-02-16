import asyncio
import aiosqlite
import random
import string
from datetime import datetime

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.filters import CommandStart
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext

# ---------------- НАСТРОЙКИ ----------------

TOKEN = "8580154671:AAGydqhSKyi_ywWb7MV2BbY2nTw9DO6EmOQ"
ADMIN_ID = 8007160639  # <-- СВОЙ TELEGRAM ID
ADMIN_PASSWORD = "Flord333"
GIFT_USERNAME = "@Esayezz2"

CHECK_CHANNEL = "@manyallskavll"
CHANNEL_1_LINK = "https://t.me/manyallskavll"
CHANNEL_2_LINK = "https://t.me/+Mh_zXbNziLI3NzMx"

AGREEMENT_LINK = "https://telegra.ph/Polzovatelskoe-soglashenie-manualllllskam-bot-02-16"
MANUAL_RENT_NFT_LINK = "https://telegra.ph/MANUAL-Shema-s-arendoj-NFT-podarka-02-16"

bot = Bot(TOKEN)
dp = Dispatcher()

# ---------------- БАЗА ДАННЫХ ----------------

async def init_db():
    async with aiosqlite.connect("users.db") as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS users(
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            start_date TEXT,
            balance INTEGER DEFAULT 0
        )
        """)
        await db.execute("""
        CREATE TABLE IF NOT EXISTS payments(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            code TEXT,
            amount INTEGER,
            status TEXT
        )
        """)
        await db.commit()

async def add_user(user_id, username):
    async with aiosqlite.connect("users.db") as db:
        cur = await db.execute("SELECT user_id FROM users WHERE user_id=?", (user_id,))
        exists = await cur.fetchone()
        if not exists:
            await db.execute(
                "INSERT INTO users VALUES (?, ?, ?, 0)",
                (user_id, username, datetime.now().strftime("%d.%m.%Y %H:%M"))
            )
            await db.commit()

async def get_user(user_id):
    async with aiosqlite.connect("users.db") as db:
        cur = await db.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
        return await cur.fetchone()

async def add_balance(user_id, amount):
    async with aiosqlite.connect("users.db") as db:
        await db.execute(
            "UPDATE users SET balance = balance + ? WHERE user_id=?",
            (amount, user_id)
        )
        await db.commit()

async def get_balance(user_id):
    async with aiosqlite.connect("users.db") as db:
        cur = await db.execute(
            "SELECT balance FROM users WHERE user_id=?",
            (user_id,)
        )
        result = await cur.fetchone()
        return result[0] if result else 0

# ---------------- ПРОВЕРКА ПОДПИСКИ ----------------

async def is_subscribed(user_id):
    try:
        member = await bot.get_chat_member(CHECK_CHANNEL, user_id)
        return member.status in ["member", "administrator", "creator"]
    except:
        return False

# ---------------- КОД ОПЛАТЫ ----------------

def generate_code():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=7))

# ---------------- КЛАВИАТУРЫ ----------------

def subscribe_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="📢 Канал 1", url=CHANNEL_1_LINK)
    kb.button(text="📢 Канал 2", url=CHANNEL_2_LINK)
    kb.button(text="✅ Проверить", callback_data="check_sub")
    kb.adjust(1)
    return kb.as_markup()

def menu_kb():
    kb = ReplyKeyboardBuilder()
    kb.button(text="👤 Профиль")
    kb.button(text="💰 Купить мануал")
    kb.button(text="⭐ Пополнить баланс")
    kb.button(text="🛠 Тех. поддержка")
    kb.adjust(2)
    return kb.as_markup(resize_keyboard=True)

def profile_kb():
    kb = ReplyKeyboardBuilder()
    kb.button(text="⬅ Назад")
    kb.adjust(1)
    return kb.as_markup(resize_keyboard=True)

# ---------------- /START ----------------

@dp.message(CommandStart())
async def start(message: Message):
    await add_user(message.from_user.id, message.from_user.username)
    if await is_subscribed(message.from_user.id):
        agreement_kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="Пользовательское соглашение", url=AGREEMENT_LINK)]
            ]
        )
        await message.answer(
            "✅ Спасибо за подписку!\n\n"
            "Пользуясь ботом, вы принимаете Пользовательское соглашение бота.",
            reply_markup=agreement_kb
        )
        await message.answer("Главное меню:", reply_markup=menu_kb())
    else:
        await message.answer(
            "Для использования бота подпишись на оба канала и нажми Проверить 👇",
            reply_markup=subscribe_kb()
        )

# ---------------- ПРОВЕРКА ----------------

@dp.callback_query(F.data == "check_sub")
async def check(callback: CallbackQuery):
    if await is_subscribed(callback.from_user.id):
        await callback.message.delete()
        agreement_kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="Пользовательское соглашение", url=AGREEMENT_LINK)]
            ]
        )
        await callback.message.answer(
            "🎉 Спасибо за подписку!\n\n"
            "Пользуясь ботом, вы принимаете Пользовательское соглашение бота.",
            reply_markup=agreement_kb
        )
        await callback.message.answer("Главное меню:", reply_markup=menu_kb())
    else:
        await callback.answer("❌ Вы не подписаны на канал!", show_alert=True)

# ---------------- ПРОФИЛЬ ----------------

@dp.message(F.text == "👤 Профиль")
async def profile(message: Message):
    user = await get_user(message.from_user.id)
    balance = await get_balance(message.from_user.id)
    username = f"@{user[1]}" if user[1] else "Нет ника"
    await message.answer(
        f"👤 Профиль\n\n"
        f"Ник: {username}\n"
        f"ID: {user[0]}\n"
        f"Регистрация: {user[2]}\n"
        f"Баланс: ⭐ {balance}",
        reply_markup=profile_kb()
    )

@dp.message(F.text == "⬅ Назад")
async def back_menu(message: Message):
    await message.answer("Главное меню:", reply_markup=menu_kb())

# ---------------- ТЕХ. ПОДДЕРЖКА ----------------

@dp.message(F.text == "🛠 Тех. поддержка")
async def support(message: Message):
    await message.answer(
        "📌 Нам очень жаль, что у вас возникли трудности с использованием наших мануалов.\n\n"
        "Если вы не получили ⭐ на баланс или столкнулись с любой другой проблемой, "
        f"пожалуйста, свяжитесь с нашей службой поддержки: {GIFT_USERNAME}\n\n"
        "Убедительно просим максимально подробно описать вашу проблему, "
        "чтобы мы могли оперативно помочь вам."
    )

# ---------------- КОМАНДА /OFFER ----------------

@dp.message(F.text == "/offer")
async def offer(message: Message):
    agreement_kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Пользовательское соглашение", url=AGREEMENT_LINK)]
        ]
    )
    await message.answer(
        "📄 Пользовательское соглашение бота.",
        reply_markup=agreement_kb
    )

# ---------------- ПОПОЛНЕНИЕ ----------------

class DepositChoice(StatesGroup):
    waiting_choice = State()
    waiting_nft_code = State()

@dp.message(F.text == "⭐ Пополнить баланс")
async def deposit_start(message: Message, state: FSMContext):
    kb = ReplyKeyboardBuilder()
    kb.button(text="⭐ Пополнить звездами")
    kb.button(text="🎁 Оплата NFT подарком")
    kb.button(text="⬅ Назад")
    kb.adjust(2)
    await message.answer(
        "Выберите способ пополнения баланса:",
        reply_markup=kb.as_markup(resize_keyboard=True)
    )
    await state.set_state(DepositChoice.waiting_choice)

@dp.message(DepositChoice.waiting_choice)
async def deposit_choice(message: Message, state: FSMContext):
    if message.text == "⭐ Пополнить звездами":
        kb = InlineKeyboardBuilder()
        for amount in [15, 25, 50, 100]:
            kb.button(text=f"⭐ {amount}", callback_data=f"star_{amount}")
        kb.adjust(2)
        await message.answer("Выберите сумму для пополнения:", reply_markup=kb.as_markup())
        await state.clear()
    elif message.text == "🎁 Оплата NFT подарком":
        code = generate_code()
        await state.update_data(nft_code=code)
        kb = InlineKeyboardBuilder()
        kb.button(text="✅ Я отправил подарок", callback_data=f"nft_sent_{code}")
        kb.adjust(1)
        await message.answer(
            f"🎁 Вы выбрали оплату NFT подарком.\n\n"
            f"Стоимость NFT будет определена вручную. После отправки подарка пользователю {GIFT_USERNAME} "
            f"и указания уникального кода ниже, администратор начислит вам соответствующее количество ⭐ на баланс.\n\n"
            f"Ваш уникальный код: `{code}`\n\n"
            f"Пожалуйста, отправьте NFT подарок и после этого нажмите кнопку ниже.",
            reply_markup=kb.as_markup()
        )
        await state.set_state(DepositChoice.waiting_nft_code)
    elif message.text == "⬅ Назад":
        await back_menu(message)
        await state.clear()
    else:
        await message.answer("Выберите один из предложенных вариантов.")

# ---------------- ПОПОЛНЕНИЕ ЗВЁЗДАМИ ----------------

@dp.callback_query(F.data.startswith("star_"))
async def star_amount_chosen(callback: CallbackQuery):
    amount = int(callback.data.split("_")[1])
    code = generate_code()
    async with aiosqlite.connect("users.db") as db:
        await db.execute(
            "INSERT INTO payments (user_id, code, amount, status) VALUES (?, ?, ?, ?)",
            (callback.from_user.id, code, amount, "pending")
        )
        await db.commit()
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Я отправил", callback_data=f"sent_{code}")
    kb.adjust(1)
    await callback.message.answer(
        f"🔐 Ваш код оплаты: `{code}`\n\n"
        f"Отправьте {amount} ⭐ подарком пользователю {GIFT_USERNAME}.\n"
        f"В комментарии укажите уникальный код: `{code}`\n\n"
        f"После отправки нажмите кнопку ниже.",
        reply_markup=kb.as_markup()
    )
    await callback.answer()

# ---------------- ОПЛАТА NFT ----------------

@dp.callback_query(F.data.startswith("nft_sent_"))
async def nft_sent(callback: CallbackQuery):
    await callback.message.answer(
        "⏳ Спасибо за отправку NFT подарка.\n"
        "Начисление ⭐ на ваш баланс будет произведено в течение 8 часов.\n"
        "Уникальный код нужен для того, чтобы администратор мог подтвердить ваш платеж и начислить звёзды."
    )
    await callback.answer()

# ---------------- ПОКУПКА МАНУАЛОВ ----------------

@dp.message(F.text == "💰 Купить мануал")
async def buy_manual(message: Message):
    kb = InlineKeyboardBuilder()
    kb.button(text='Схема с "арендой" NFT-подарка', callback_data='manual_rent_nft')
    kb.button(text='NFT за 130000', callback_data='manual_nft_130k')
    kb.adjust(1)
    await message.answer("Выберите мануал для покупки:", reply_markup=kb.as_markup())

@dp.callback_query(F.data == "manual_rent_nft")
async def manual_rent_nft(callback: CallbackQuery):
    price = 50
    kb = InlineKeyboardBuilder()
    kb.button(text="Купить", callback_data=f"buy_manual_rent")
    kb.button(text="Вернуться к мануалам", callback_data="manual_back")
    kb.adjust(1)
    await callback.message.answer(
        f"📘 Вы выбрали мануал: «Схема с арендой NFT-подарка»\n\n"
        f"Описание: В этом мануале вы узнаете, как арендовать NFT за ⭐.\n"
        f"Цена: {price} ⭐.\n\n"
        f"После покупки вы получите полный доступ к мануалу.",
        reply_markup=kb.as_markup()
    )

@dp.callback_query(F.data == "manual_nft_130k")
async def manual_nft_130k(callback: CallbackQuery):
    price = 100
    kb = InlineKeyboardBuilder()
    kb.button(text="Купить", callback_data=f"buy_manual_nft")
    kb.button(text="Вернуться к мануалам", callback_data="manual_back")
    kb.adjust(1)
    await callback.message.answer(
        f"📘 Вы выбрали мануал: «NFT за 130000»\n\n"
        f"Описание: Эта схема работает очень эффективно. Успейте приобрести мануал!\n"
        f"Цена: {price} ⭐.\n\n"
        f"После покупки вы получите доступ к полному мануалу.",
        reply_markup=kb.as_markup()
    )

@dp.callback_query(F.data == "manual_back")
async def manual_back(callback: CallbackQuery):
    await buy_manual(callback.message)

@dp.callback_query(F.data.startswith("buy_manual_rent"))
async def buy_manual_rent(callback: CallbackQuery):
    user_balance = await get_balance(callback.from_user.id)
    price = 50
    if user_balance < price:
        await callback.message.answer("❌ У вас недостаточно ⭐. Пожалуйста, пополните баланс.")
    else:
        await add_balance(callback.from_user.id, -price)
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="Перейти к мануалу", url=MANUAL_RENT_NFT_LINK)]
            ]
        )
        await callback.message.answer(
            f"✅ Спасибо за покупку! ⭐ {price} списано с вашего баланса.\n"
            f"Вы можете ознакомиться с мануалом ниже.",
            reply_markup=kb
        )

@dp.callback_query(F.data.startswith("buy_manual_nft"))
async def buy_manual_nft(callback: CallbackQuery):
    user_balance = await get_balance(callback.from_user.id)
    price = 100
    if user_balance < price:
        await callback.message.answer("❌ У вас недостаточно ⭐. Пожалуйста, пополните баланс.")
    else:
        await add_balance(callback.from_user.id, -price)
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="Перейти к мануалу", url=MANUAL_RENT_NFT_LINK)]
            ]
        )
        await callback.message.answer(
            f"✅ Спасибо за покупку! ⭐ {price} списано с вашего баланса.\n"
            f"Вы можете ознакомиться с мануалом ниже.",
            reply_markup=kb
        )

# ---------------- АДМИН ПАНЕЛЬ ----------------

class AdminLogin(StatesGroup):
    password = State()

@dp.message(F.text == "/adminpanel")
async def admin_panel(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    await message.answer("Введите пароль администратора:")
    await state.set_state(AdminLogin.password)

@dp.message(AdminLogin.password)
async def check_password(message: Message, state: FSMContext):
    if message.text != ADMIN_PASSWORD:
        return await message.answer("❌ Неверный пароль")
    kb = ReplyKeyboardBuilder()
    kb.button(text="Подтвердить оплату")
    kb.adjust(1)
    await message.answer("Админ панель открыта", reply_markup=kb.as_markup(resize_keyboard=True))
    await state.clear()

class ConfirmPayment(StatesGroup):
    code = State()

@dp.message(F.text == "Подтвердить оплату")
async def confirm_start(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    await message.answer("Введите код оплаты:")
    await state.set_state(ConfirmPayment.code)

@dp.message(ConfirmPayment.code)
async def confirm_code(message: Message, state: FSMContext):
    code = message.text.strip()
    async with aiosqlite.connect("users.db") as db:
        cur = await db.execute(
            "SELECT user_id, amount, status FROM payments WHERE code=?",
            (code,)
        )
        payment = await cur.fetchone()
    if not payment:
        return await message.answer("Код не найден.")
    user_id, amount, status = payment
    if status == "confirmed":
        return await message.answer("Уже подтверждено.")
    await add_balance(user_id, amount)
    async with aiosqlite.connect("users.db") as db:
        await db.execute(
            "UPDATE payments SET status='confirmed' WHERE code=?",
            (code,)
        )
        await db.commit()
    await bot.send_message(
        user_id,
        f"✅ Ваш платеж подтвержден!\nНачислено ⭐ {amount}"
    )
    await message.answer("Оплата подтверждена.")
    await state.clear()

# ---------------- ЗАПУСК ----------------

async def main():
    await init_db()
    print("Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
