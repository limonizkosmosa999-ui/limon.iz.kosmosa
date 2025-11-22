import asyncio
import os
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from random import randint
from aiogram.fsm.context import FSMContext
from states import Questionnaire, OrderState
from aiogram.types import (
    Message, 
    BotCommand, 
    ReplyKeyboardMarkup, 
    KeyboardButton,
    InlineKeyboardMarkup, 
    InlineKeyboardButton,
)
import httpx
from database import save_users, init_db, get_users

from dotenv import load_dotenv
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

setting = {'attempts': 0 }


@dp.message(Command("play"))
async def play(message:Message):
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text = 'Start', callback_data='start_playing'),
            ],
        ]
    )
    await message.answer ("Загадайте число от 0 до 10", reply_markup=keyboard)

@dp.callback_query(F.data == 'start_playing')
async def start_playing(callback):
    setting["attempts"] += 1
    number = randint(0, 10)

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text = 'Угадал', callback_data="Угадал"),
                InlineKeyboardButton(text = 'Не угадал', callback_data="Не угадал")
            ],
        ]
    )
    await callback.message.edit_text(
        f"Попытка номер {setting['attempts']}: {number}", reply_markup=keyboard
    ) 

@dp.callback_query(F.data == 'Угадал')
async def guessed(callback):
    await callback.message.answer(f"Ура! Я угадал число с {setting['attempts']} попытки")
    setting['attempts'] = 0
    await callback.answer()

@dp.callback_query(F.data == 'Не угадал')
async def not_guessed(callback):
    await callback.message.answer("Попробуем еще раз!")
    setting["attempts"] += 1
    number = randint(0, 10)

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text = 'Угадал', callback_data="Угадал"),
                InlineKeyboardButton(text = 'Не угадал', callback_data="Не угадал")
            ],
        ]
    )
    await callback.message.edit_text(
        "Попробуем еще раз!\n"
        f"Попытка номер {setting['attempts']}: {number}", reply_markup=keyboard
    ) 

    await callback.answer()


@dp.message(Command("ask"))
async def ask(message: Message):
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text = 'Python', callback_data='python'),
                InlineKeyboardButton(text = 'Java', callback_data='java')
            ],
        ]
    )
    await message.answer ("Выберите язык программирования:", reply_markup=keyboard)

@dp.callback_query(F.data == 'python')
async def python_choice(callback):
    await callback.message.answer("Вы выбрали Python!")
    await callback.answer()

@dp.callback_query(F.data == 'java')
async def javascript_choice(callback):
    await callback.message.answer("Вы выбрали Java!")
    await callback.answer()



@dp.message(Command('menu'))
async def menu_command(message: Message):
    keyboard = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text='Photo'), KeyboardButton(text='Message'), KeyboardButton(text='Order'),KeyboardButton(text='info')]],
        resize_keyboard=True,
    )

    await message.answer("Выберите опцию:", reply_markup=keyboard)



@dp.message(Command('info'))
async def name_command(message: Message, state: FSMContext):
    await state.set_state(Questionnaire.full_name)
    await message.answer("Введите ваше полное имя:")

@dp.message(Questionnaire.full_name)
async def age_command(message: Message, state: FSMContext):
    await state.update_data(full_name=message.text)
    await state.set_state(Questionnaire.age)
    await message.answer("Введите пароль:")

@dp.message(Questionnaire.age)
async def gender_command(message: Message, state: FSMContext):
    if message.text.isdigit():
        await state.update_data(age=message.text)
        await state.set_state(Questionnaire.gender)
        await message.answer("Введите ваш пол:")   
    else:   
        await message.answer('Пожалуйста, введите корректный возраст (число)')
    
@dp.message(Questionnaire.gender)
async def profession_command(message: Message, state: FSMContext):
    await state.update_data(gender=message.text)
    await state.set_state(Questionnaire.profession)     
    await message.answer("Введите вашу профессию:")

@dp.message(Questionnaire.profession)
async def profession_finish(message: Message, state: FSMContext):
    data = await state.get_data()
    await message.answer(
        f"Ваше полное имя: {data.get('full_name')}\n"
        f'Юзер: {message.from_user.username}\n'
        f"Ваш возраст: {data.get('age')}\n"
        f"Ваш пол: {data.get('gender')}\n"
        f"Ваша профессия: {message.text}\n"
    )
    username=data.get('full_name')
    password=data.get('age')
    save_users(username, password)

    await state.clear()


@dp.message(Command("get"))
async def get_users_command(message:Message):
    users = get_users()
    await message.answer(users)



@dp.message(F.text=='Order')
async def order_command(message: Message, state: FSMContext):
    await state.set_state(OrderState.product)
    await message.answer("Введите название продукта:")

@dp.message(OrderState.product)
async def order_color(message: Message, state: FSMContext):
    await state.update_data(product=message.text)
    await state.set_state(OrderState.color)
    await message.answer("Введите цвет продукта:")

@dp.message(OrderState.color)
async def order_quantity(message: Message, state: FSMContext):
    await state.update_data(color=message.text)
    await state.set_state(OrderState.quantity)
    await message.answer("Введите количество продукта:")

@dp.message(OrderState.quantity)
async def order_address(message: Message, state: FSMContext):
    if message.text.isdigit():
        await state.update_data(quantity=message.text)
        await state.set_state(OrderState.address)
        await message.answer("Введите адрес доставки:")
    else:   
        await message.answer('Введите число!')

    
@dp.message(OrderState.address)
async def order_payment_method(message: Message, state: FSMContext):
    await state.update_data(address=message.text)
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text = 'Наличными', callback_data='Наличными'),
                InlineKeyboardButton(text = 'Картой', callback_data='Картой')
            ],
        ]
    )
    await state.set_state(OrderState.payment_method)
    await message.answer ("Способ оплаты:", reply_markup=keyboard)

@dp.callback_query(F.data.in_({'Наличными', 'Картой'}))
async def payment_choice(callback, state: FSMContext):
    await state.update_data(payment_method=callback.data)
    data =await state.get_data()
    await callback.message.answer(
        f"Ваш заказ:\n"
        f"Продукт: {data.get('product')}\n"
        f"Цвет: {data.get('color')}\n"
        f"Количество: {data.get('quantity')}\n"
        f"Адрес доставки: {data.get('address')}\n"
        f"Способ оплаты: {data.get('payment_method')}\n"
        "Ваш заказ в пути!")
    await state.clear()
    await callback.answer()





async def set_commands():
     await bot.set_my_commands(
        [
        BotCommand(command="/start", description="Начать общение с ботом"),
        BotCommand(command="/help", description="Показать сообщение помощи"),
        BotCommand(command="/text", description="Обработчик текста"),
        BotCommand(command="/menu", description="Меню"),
        BotCommand(command="/photo", description="Отправить фото и получить ответ"),
        BotCommand(command="/info", description="Заполнить анкету"),
        BotCommand(command="/play", description="Игра угадай число"),
        BotCommand(command="/currency", description="Курс валют"),
    ],
    language_code="ru"
)



@dp.message(CommandStart())
async def start_command(message: Message):
    keyboard = ReplyKeyboardMarkup(
        keyboard = [[KeyboardButton(text = 'Факт о кошках')]], resize_keyboard=True)
    await message.answer("Привет!", reply_markup=keyboard)


@dp.message(F.text=='Факт о кошках')
async def facts(message):
    async with httpx.AsyncClient() as client:
        response = await client.get("https://catfact.ninja/fact")
        fact = response.json()['fact']

    await message.answer(fact)


@dp.message(Command('currency'))
async def currency_command(message: Message):
    keyboard = ReplyKeyboardMarkup(
        keyboard = [[KeyboardButton(text = 'KGS'),KeyboardButton(text = 'EUR'), KeyboardButton(text = 'ZAR')]], resize_keyboard=True)
    await message.answer("Выбери валюту", reply_markup=keyboard)

@dp.message(F.text=='KGS')
async def currency_kgc(message: Message):
    async with httpx.AsyncClient() as client:
        response = await client.get("https://api.exchangerate-api.com/v4/latest/USD")
        rates = response.json()['rates']['KGS']
    await message.answer(f"Текущий курс KGS к USD: {rates}")

@dp.message(F.text=='EUR')
async def currency_eur(message: Message):
    async with httpx.AsyncClient() as client:
        response = await client.get("https://api.exchangerate-api.com/v4/latest/USD")
        rates = response.json()['rates']['EUR']
    await message.answer(f"Текущий курс EUR к USD: {rates}")

@dp.message(F.text=='ZAR')
async def currency_zar(message: Message):
    async with httpx.AsyncClient() as client:
        response = await client.get("https://api.exchangerate-api.com/v4/latest/USD")
        rates = response.json()['rates']['ZAR']
    await message.answer(f"Текущий курс ZAR к USD: {rates}")



@dp.message(F.photo)
async def photo_message(message: Message):
    await message.answer("Спасибо за фото! Оно классное")

@dp.message(F.text=='Photo')
async def text_command(message: Message):
    await message.answer('Отправь мне фото!')

@dp.message(F.text=='Message')
async def text_command(message: Message):
    await message.answer('Напиши мне что-нибудь!')

@dp.message(F.text, ~Command('help'), ~Command('info'), ~Command('menu'), ~Command('currency'), ~Command('play'), ~Command('get'))
async def text_command(message: Message):
    await message.answer(f"Ты написал: {message.text}")


@dp.message(Command('help'))
async def help_command(message: Message):
    help_text = (
        "Доступные команды:\n"
        "/start - Начать общение с ботом\n"
        "/help - Показать сообщение помощи\n"
        "/photo - Отправить фото и получить ответ\n"
        "/text - Обработчик текста\n"
        "/menu - Показать меню\n"
        "/info - Заполнить анкету\n"
        "/order - Сделать заказ\n"
        "/play - Игра угадай число\n"
        "/currency - Показать курс валют\n"
    )
    await message.answer(help_text)



async def main():
    await set_commands()
    await dp.start_polling(bot)

init_db()

if __name__ == "__main__":
   asyncio.run(main())