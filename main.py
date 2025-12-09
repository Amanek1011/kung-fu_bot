import asyncio
import os
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from dotenv import load_dotenv

from db import db
from keyboards import inline_menu, athlete_list_menu, back_button, payment_menu

load_dotenv()
TOKEN = os.getenv("TOKEN")
bot = Bot(token=TOKEN)
dp = Dispatcher()


# Состояния для FSM
class AddAthlete(StatesGroup):
    full_name = State()
    birth_date = State()
    last_payment = State()


class DeleteAthlete(StatesGroup):
    athlete_id = State()


class UpdatePayment(StatesGroup):
    athlete_id = State()
    payment_date = State()


class MarkPayment(StatesGroup):
    athlete_id = State()


# ========== ОСНОВНЫЕ КОМАНДЫ ==========
@dp.message(CommandStart())
async def start(message: types.Message):
    await message.answer(
        'Здравствуйте! Это бот для вечерней группы Кунг-Фу. Выберите опции ниже:',
        reply_markup=inline_menu
    )


@dp.message(Command("remind"))
async def send_reminders(message: types.Message):
    """Ручная отправка напоминаний об оплате"""
    await check_payments(message)


@dp.message(Command("payments"))
async def show_payments_menu(message: types.Message):
    """Показать меню управления оплатами"""
    await show_payment_management(message)


@dp.message(Command("reorganize"))
async def reorganize_ids_command(message: types.Message):
    """Ручная реорганизация ID"""
    try:
        await message.answer("🔄 Реорганизация ID...")
        await db.reorganize_ids()
        await message.answer("✅ ID успешно реорганизованы по порядку!",
                             reply_markup=inline_menu)
    except Exception as e:
        await message.answer(f"❌ Ошибка: {str(e)}")


# ========== CALLBACK ОБРАБОТЧИКИ ==========
@dp.callback_query()
async def callback_query_handler(call: types.CallbackQuery, state: FSMContext):
    if call.data == 'payment':
        await check_payments(call.message)

    elif call.data == 'sport_list':
        await show_athletes_list(call.message)

    elif call.data == 'add_athlete':
        await call.message.answer(
            "Введите ФИО спортсмена:",
            reply_markup=back_button
        )
        await state.set_state(AddAthlete.full_name)

    elif call.data == 'delete_athlete':
        await call.message.answer(
            "Введите ID спортсмена для удаления:",
            reply_markup=back_button
        )
        await state.set_state(DeleteAthlete.athlete_id)

    elif call.data == 'update_payment':
        await call.message.answer(
            "Введите ID спортсмена для обновления оплаты:",
            reply_markup=back_button
        )
        await state.set_state(UpdatePayment.athlete_id)

    elif call.data == 'mark_payment_today':
        await call.message.answer(
            "Введите ID спортсмена, который оплатил сегодня:",
            reply_markup=back_button
        )
        await state.set_state(MarkPayment.athlete_id)

    elif call.data == 'mark_payment_custom':
        await call.message.answer(
            "Введите ID спортсмена для отметки оплаты:",
            reply_markup=back_button
        )
        await state.set_state(UpdatePayment.athlete_id)

    elif call.data == 'payment_menu':
        await show_payment_management(call.message)

    elif call.data == 'back':
        await call.message.answer(
            "Главное меню:",
            reply_markup=inline_menu
        )
        await state.clear()
    elif call.data == 'reorganize_ids':
        await reorganize_ids_command(call.message)


# ========== FSM ДЛЯ ДОБАВЛЕНИЯ СПОРТСМЕНА ==========
@dp.message(AddAthlete.full_name)
async def process_full_name(message: types.Message, state: FSMContext):
    await state.update_data(full_name=message.text)
    await message.answer("Введите дату рождения (ДД.ММ.ГГГГ):")
    await state.set_state(AddAthlete.birth_date)


@dp.message(AddAthlete.birth_date)
async def process_birth_date(message: types.Message, state: FSMContext):
    if await validate_date_format(message.text):
        await state.update_data(birth_date=message.text)
        await message.answer("Введите дату последней оплаты (ДД.ММ.ГГГГ):")
        await state.set_state(AddAthlete.last_payment)
    else:
        await message.answer("❌ Неверный формат даты! Введите в формате ДД.ММ.ГГГГ:")


@dp.message(AddAthlete.last_payment)
async def process_last_payment(message: types.Message, state: FSMContext):
    if await validate_date_format(message.text):
        data = await state.get_data()

        try:
            await db.add_athlete(
                data['full_name'],
                data['birth_date'],
                message.text
            )

            await message.answer(
                f"✅ Спортсмен {data['full_name']} успешно добавлен!",
                reply_markup=inline_menu
            )
            await state.clear()
        except Exception as e:
            await message.answer(
                f"❌ Ошибка при добавлении: {str(e)}",
                reply_markup=inline_menu
            )
            await state.clear()
    else:
        await message.answer("❌ Неверный формат даты! Введите в формате ДД.ММ.ГГГГ:")


# ========== FSM ДЛЯ УДАЛЕНИЯ СПОРТСМЕНА ==========
@dp.message(DeleteAthlete.athlete_id)
async def process_delete_id(message: types.Message, state: FSMContext):
    try:
        athlete_id = int(message.text)
        # Проверяем существование спортсмена и получаем его данные
        athletes = await db.get_all_athletes()
        athlete = next((a for a in athletes if a['id'] == athlete_id), None)

        if not athlete:
            await message.answer("❌ Спортсмен с таким ID не найден!")
            return

        # Сохраняем данные спортсмена перед удалением
        athlete_name = athlete['full_name']

        await db.delete_athlete(athlete_id)
        await message.answer(
            f"✅ Спортсмен удален!\n"
            f"🆔 ID: {athlete_id}\n"
            f"👤 ФИО: {athlete_name}",
            reply_markup=inline_menu
        )
        await state.clear()
    except ValueError:
        await message.answer("❌ Неверный ID! Введите число:")


# ========== FSM ДЛЯ ОБНОВЛЕНИЯ ОПЛАТЫ ==========
@dp.message(UpdatePayment.athlete_id)
async def process_update_payment_id(message: types.Message, state: FSMContext):
    try:
        athlete_id = int(message.text)
        # Проверяем существование спортсмена
        athletes = await db.get_all_athletes()
        athlete_exists = any(a['id'] == athlete_id for a in athletes)

        if not athlete_exists:
            await message.answer("❌ Спортсмен с таким ID не найден!")
            return

        await state.update_data(athlete_id=athlete_id)
        await message.answer("Введите новую дату оплаты (ДД.ММ.ГГГГ):")
        await state.set_state(UpdatePayment.payment_date)
    except ValueError:
        await message.answer("❌ Неверный ID! Введите число:")


@dp.message(UpdatePayment.payment_date)
async def process_update_payment_date(message: types.Message, state: FSMContext):
    if await validate_date_format(message.text):
        data = await state.get_data()
        try:
            await db.update_payment(data['athlete_id'], message.text)

            # Получаем имя спортсмена для подтверждения
            athletes = await db.get_all_athletes()
            athlete_name = next((a['full_name'] for a in athletes if a['id'] == data['athlete_id']), "Неизвестно")

            await message.answer(
                f"✅ Оплата для спортсмена {athlete_name} (ID: {data['athlete_id']}) обновлена на {message.text}!",
                reply_markup=inline_menu
            )
            await state.clear()
        except Exception as e:
            await message.answer(
                f"❌ Ошибка при обновлении: {str(e)}",
                reply_markup=inline_menu
            )
            await state.clear()
    else:
        await message.answer("❌ Неверный формат даты! Введите в формате ДД.ММ.ГГГГ:")


# ========== FSM ДЛЯ ОТМЕТКИ ОПЛАТЫ СЕГОДНЯ ==========
@dp.message(MarkPayment.athlete_id)
async def process_mark_payment(message: types.Message, state: FSMContext):
    try:
        athlete_id = int(message.text)
        # Проверяем существование спортсмена
        athletes = await db.get_all_athletes()
        athlete = next((a for a in athletes if a['id'] == athlete_id), None)

        if not athlete:
            await message.answer("❌ Спортсмен с таким ID не найден!")
            return

        # Устанавливаем сегодняшнюю дату как дату оплаты
        today = datetime.now().strftime('%d.%m.%Y')
        await db.update_payment(athlete_id, today)

        await message.answer(
            f"✅ Оплата для спортсмена {athlete['full_name']} (ID: {athlete_id}) отмечена на сегодня ({today})!",
            reply_markup=inline_menu
        )
        await state.clear()
    except ValueError:
        await message.answer("❌ Неверный ID! Введите число:")


# ========== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ==========
async def validate_date_format(date_str: str) -> bool:
    """Проверка корректности формата даты"""
    try:
        datetime.strptime(date_str, '%d.%m.%Y')
        return True
    except ValueError:
        return False


async def show_athletes_list(message: types.Message):
    """Показать список всех спортсменов с разбивкой на части"""
    athletes = await db.get_all_athletes()

    if not athletes:
        await message.answer("📝 Список спортсменов пуст.", reply_markup=athlete_list_menu)
        return

    # Разбиваем список на части по 10 спортсменов
    chunk_size = 10
    chunks = [athletes[i:i + chunk_size] for i in range(0, len(athletes), chunk_size)]

    for chunk_index, chunk in enumerate(chunks):
        text = f"🏋️ Список спортсменов (часть {chunk_index + 1}/{len(chunks)}):\n\n"

        for a in chunk:
            text += (
                f"🆔 ID: {a['id']}\n"
                f"👤 ФИО: {a['full_name']}\n"
                f"🎂 Дата рождения: {a['birth_date']}\n"
                f"💰 Оплата до: {a['last_payment']}\n"
                f"📊 Статус: {await get_payment_status(a['last_payment'])}\n\n"
            )

        # Для последнего сообщения добавляем клавиатуру
        if chunk_index == len(chunks) - 1:
            await message.answer(text, reply_markup=athlete_list_menu)
        else:
            await message.answer(text)


async def show_payment_management(message: types.Message):
    """Показать меню управления оплатами с компактным списком"""
    athletes = await db.get_all_athletes()

    if not athletes:
        await message.answer("📝 Список спортсменов пуст.")
        return

    # Компактный список только ID, ФИО и статус
    text = "💳 Управление оплатами:\n\n"

    # Разбиваем на части по 15 спортсменов
    chunk_size = 15
    chunks = [athletes[i:i + chunk_size] for i in range(0, len(athletes), chunk_size)]

    for chunk_index, chunk in enumerate(chunks):
        if chunk_index > 0:
            text += f"\n--- Часть {chunk_index + 1} ---\n\n"

        for a in chunk:
            status = await get_payment_status(a['last_payment'])
            # Компактный формат
            text += f"🆔{a['id']} | {a['full_name']} | {status}\n"

    text += "\n💡 Используйте /reorganize чтобы упорядочить ID"
    text += "\n\nВыберите действие:"
    await message.answer(text, reply_markup=payment_menu)


async def check_payments(message: types.Message):
    """Проверить и показать просроченные оплаты"""
    athletes = await db.get_all_athletes()

    if not athletes:
        await message.answer("📝 Список спортсменов пуст.")
        return

    today = datetime.now().date()
    overdue = []
    warning = []
    paid_today = []

    for athlete in athletes:
        payment_date = datetime.strptime(athlete['last_payment'], '%d.%m.%Y').date()
        days_passed = (today - payment_date).days

        if days_passed > 30:
            overdue.append(athlete)
        elif days_passed > 25:  # Предупреждение за 5 дней до просрочки
            warning.append(athlete)
        elif days_passed == 0:  # Оплатил сегодня
            paid_today.append(athlete)

    if not overdue and not warning:
        text = "✅ Все оплаты в порядке!\n\n"
        if paid_today:
            text += "🎉 Сегодня оплатили:\n"
            for athlete in paid_today:
                text += f"• {athlete['full_name']} (ID: {athlete['id']})\n"
        await message.answer(text)
        return

    text = ""
    if overdue:
        text += "🔴 ПРОСРОЧЕННЫЕ ОПЛАТЫ:\n\n"
        for athlete in overdue:
            payment_date = datetime.strptime(athlete['last_payment'], '%d.%m.%Y').date()
            days_overdue = (today - payment_date).days - 30
            text += f"• {athlete['full_name']} (ID: {athlete['id']}) - просрочено {days_overdue} дн.\n"
        text += "\n"

    if warning:
        text += "🟡 СКОРО ПРОСРОЧКА:\n\n"
        for athlete in warning:
            payment_date = datetime.strptime(athlete['last_payment'], '%d.%m.%Y').date()
            days_until_overdue = 30 - (today - payment_date).days
            text += f"• {athlete['full_name']} (ID: {athlete['id']}) - осталось {days_until_overdue} дн.\n"

    if paid_today:
        text += "\n🎉 СЕГОДНЯ ОПЛАТИЛИ:\n\n"
        for athlete in paid_today:
            text += f"• {athlete['full_name']} (ID: {athlete['id']})\n"

    await message.answer(text)


async def get_payment_status(payment_date_str: str) -> str:
    """Получить статус оплаты"""
    payment_date = datetime.strptime(payment_date_str, '%d.%m.%Y').date()
    today = datetime.now().date()
    days_passed = (today - payment_date).days

    if days_passed > 30:
        return f"🔴 Просрочено ({days_passed - 30} дн.)"
    elif days_passed > 25:
        return f"🟡 Скоро просрочка ({30 - days_passed} дн.)"
    elif days_passed == 0:
        return "🎉 Оплатил сегодня"
    else:
        return f"✅ Активно ({30 - days_passed} дн. осталось)"


# ========== АВТОМАТИЧЕСКИЕ НАПОМИНАНИЯ ==========
async def scheduled_reminders():
    """Фоновая задача для автоматических напоминаний"""
    while True:
        now = datetime.now()

        # Проверяем в понедельник, среду и пятницу в 10:00
        if now.weekday() in [0, 2, 4] and now.hour == 10 and now.minute == 0:
            athletes = await db.get_all_athletes()
            today = now.date()

            overdue_count = 0
            warning_count = 0
            message_text = "🔔 Ежедневная проверка оплат:\n\n"

            for athlete in athletes:
                payment_date = datetime.strptime(athlete['last_payment'], '%d.%m.%Y').date()
                days_passed = (today - payment_date).days

                if days_passed > 30:
                    overdue_count += 1
                elif days_passed > 25:
                    warning_count += 1

            if overdue_count > 0 or warning_count > 0:
                admin_id = os.getenv("ADMIN_ID")
                if admin_id:
                    if overdue_count > 0:
                        message_text += f"🔴 Просрочено: {overdue_count} спортсменов\n"
                    if warning_count > 0:
                        message_text += f"🟡 Скоро просрочка: {warning_count} спортсменов\n"

                    message_text += "\nИспользуйте /payments для управления оплатами"

                    await bot.send_message(admin_id, message_text)

            # Ждем 1 час перед следующей проверкой в этот день
            await asyncio.sleep(3600)
        else:
            # Проверяем каждую минуту
            await asyncio.sleep(60)


async def main():
    print("🔌 Подключаю базу...")
    await db.connect()

    # Создаем таблицу если её нет
    await db.create_tables()

    # Запускаем фоновую задачу напоминаний
    asyncio.create_task(scheduled_reminders())

    print("🤖 Бот запущен...")
    try:
        await dp.start_polling(bot)
    except Exception as e:
        print("Ошибка:", e)
    finally:
        print("❌ Отключаюсь от базы...")
        await db.disconnect()


if __name__ == '__main__':
    asyncio.run(main())