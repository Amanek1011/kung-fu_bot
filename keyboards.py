from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

# Главное меню
inline_menu = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="💳 Проверить оплаты", callback_data="payment"),
        InlineKeyboardButton(text="👥 Список спортсменов", callback_data="sport_list")
    ],
    [
        InlineKeyboardButton(text="➕ Добавить спортсмена", callback_data="add_athlete"),
        InlineKeyboardButton(text="🗑️ Удалить спортсмена", callback_data="delete_athlete")
    ],
    [
        InlineKeyboardButton(text="💰 Управление оплатами", callback_data="payment_menu"),
        InlineKeyboardButton(text="🔄 Упорядочить ID", callback_data="reorganize_ids")
    ]
])

# Меню для списка спортсменов
athlete_list_menu = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="➕ Добавить", callback_data="add_athlete"),
        InlineKeyboardButton(text="🗑️ Удалить", callback_data="delete_athlete")
    ],
    [
        InlineKeyboardButton(text="💰 Управление оплатами", callback_data="payment_menu"),
        InlineKeyboardButton(text="🔄 Упорядочить ID", callback_data="reorganize_ids")
    ],
    [
        InlineKeyboardButton(text="🔙 Назад", callback_data="back")
    ]
])

# Меню управления оплатами
payment_menu = InlineKeyboardMarkup(inline_keyboard=[
    [
        InlineKeyboardButton(text="✅ Отметить оплату сегодня", callback_data="mark_payment_today"),
        InlineKeyboardButton(text="📅 Обновить дату оплаты", callback_data="mark_payment_custom")
    ],
    [
        InlineKeyboardButton(text="👥 Список спортсменов", callback_data="sport_list"),
        InlineKeyboardButton(text="🔄 Упорядочить ID", callback_data="reorganize_ids")
    ],
    [
        InlineKeyboardButton(text="🔙 Назад", callback_data="back")
    ]
])

# Кнопка назад
back_button = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="🔙 Назад", callback_data="back")]
])