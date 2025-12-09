import os
import asyncpg
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()


class Database:
    def __init__(self, user, password, database, host='localhost', port=5432):
        self.user = user
        self.password = password
        self.database = database
        self.host = host
        self.port = port
        self.pool = None

    async def connect(self):
        self.pool = await asyncpg.create_pool(
            user=self.user,
            password=self.password,
            database=self.database,
            host=self.host,
            port=self.port
        )

    async def disconnect(self):
        await self.pool.close()

    async def create_tables(self):
        """Создание таблиц если они не существуют"""
        async with self.pool.acquire() as conn:
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS athletes (
                    id SERIAL PRIMARY KEY,
                    full_name VARCHAR(100) NOT NULL,
                    birth_date DATE NOT NULL,
                    last_payment DATE NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

    # ========== CRUD методы ==========
    async def get_all_athletes(self):
        async with self.pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT 
                    id, 
                    full_name, 
                    TO_CHAR(birth_date, 'DD.MM.YYYY') as birth_date,
                    TO_CHAR(last_payment, 'DD.MM.YYYY') as last_payment 
                FROM athletes 
                ORDER BY id
            """)
        return [dict(row) for row in rows]

    async def add_athlete(self, full_name: str, birth_date: str, last_payment: str):
        """Добавление спортсмена с конвертацией дат"""
        async with self.pool.acquire() as conn:
            # Конвертируем строки в объекты Date для PostgreSQL
            birth_date_obj = datetime.strptime(birth_date, '%d.%m.%Y').date()
            last_payment_obj = datetime.strptime(last_payment, '%d.%m.%Y').date()

            await conn.execute("""
                INSERT INTO athletes (full_name, birth_date, last_payment)
                VALUES ($1, $2, $3)
            """, full_name, birth_date_obj, last_payment_obj)

    async def delete_athlete(self, athlete_id: int):
        """Удаление спортсмена БЕЗ автоматической реорганизации"""
        async with self.pool.acquire() as conn:
            await conn.execute(
                "DELETE FROM athletes WHERE id=$1",
                athlete_id
            )

    async def update_payment(self, athlete_id: int, new_payment_date: str):
        """Обновление даты оплаты"""
        async with self.pool.acquire() as conn:
            new_payment_obj = datetime.strptime(new_payment_date, '%d.%m.%Y').date()
            await conn.execute(
                "UPDATE athletes SET last_payment=$1 WHERE id=$2",
                new_payment_obj, athlete_id
            )

    async def reorganize_ids(self):
        """Перенумеровать ID по порядку"""
        async with self.pool.acquire() as conn:
            # Получаем всех спортсменов в правильном порядке
            athletes = await conn.fetch("""
                SELECT full_name, birth_date, last_payment, created_at
                FROM athletes 
                ORDER BY id
            """)

            # Очищаем таблицу и сбрасываем последовательность
            await conn.execute("DELETE FROM athletes")
            await conn.execute("ALTER SEQUENCE athletes_id_seq RESTART WITH 1")

            # Вставляем обратно в правильном порядке
            for athlete in athletes:
                await conn.execute("""
                    INSERT INTO athletes (full_name, birth_date, last_payment, created_at)
                    VALUES ($1, $2, $3, $4)
                """, athlete['full_name'], athlete['birth_date'], athlete['last_payment'], athlete['created_at'])

    async def clear_all_athletes(self):
        """Удаление всех спортсменов и сброс ID"""
        async with self.pool.acquire() as conn:
            await conn.execute("DELETE FROM athletes")
            await conn.execute("ALTER SEQUENCE athletes_id_seq RESTART WITH 1")


# Объект базы
db = Database(
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    database=os.getenv("DB_NAME"),
    host=os.getenv("DB_HOST")
)