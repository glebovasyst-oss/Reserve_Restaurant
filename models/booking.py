# Модель бронирования в ресторане.
# Каждый объект Booking описывает одну бронь конкретного стола
# конкретным пользователем на конкретное время.
#
#     from models.booking import Booking, BookingRepository
#
#     with PostgresDriver() as db:
#         repo = BookingRepository(db)
#         repo.create_table()                       # создать таблицу, если её нет
#         repo.create(user_id=1, table_id=5,
#                     booking_date="2026-12-31", time_from="18:00", time_to="20:00")
#         bookings = repo.get_by_user(1)

# dataclass позволяет описать модель как простой класс с полями
from dataclasses import dataclass
from datetime import date, datetime, time
from typing import Optional


@dataclass
class Booking:
    """Одно бронирование: пользователь бронирует стол на время."""

    id: Optional[int] = None            # идентификатор (генерируется базой)
    user_id: Optional[int] = None       # внешний ключ: кто бронирует (users.id)
    table_id: Optional[int] = None      # внешний ключ: какой стол (tables.id)
    booking_date: Optional[date] = None      # дата бронирования
    time_from: Optional[time] = None         # время начала
    time_to: Optional[time] = None            # время окончания
    status: str = "active"              # статус: "active", "cancelled", "completed"
    comment: str = ""                   # пожелания (детский стул, повод и т.п.)
    created_at: Optional[datetime] = None  # дата и время создания брони

    TABLE_NAME = "bookings"

    # Описание колонок для CREATE TABLE (в формате create_table из драйвера).
    # FOREIGN KEY связывает бронь с пользователями и столами:
    # при удалении пользователя/стола его брони удаляются автоматически.
    COLUMNS_SQL = (
        "id SERIAL PRIMARY KEY, "
        "user_id INT NOT NULL REFERENCES users(id) ON DELETE CASCADE, "
        "table_id INT NOT NULL REFERENCES tables(id) ON DELETE CASCADE, "
        "booking_date DATE NOT NULL, "
        "time_from TIME NOT NULL, "
        "time_to TIME NOT NULL, "
        "status VARCHAR(20) NOT NULL DEFAULT 'active', "
        "comment VARCHAR(500) NOT NULL DEFAULT '', "
        "created_at TIMESTAMP NOT NULL DEFAULT NOW()"
    )

    @classmethod
    def from_row(cls, row: dict) -> "Booking":
        """Превращает запись из базы (словарь) в объект Booking."""
        return cls(
            id=row.get("id"),
            user_id=row.get("user_id"),
            table_id=row.get("table_id"),
            booking_date=row.get("booking_date"),
            time_from=row.get("time_from"),
            time_to=row.get("time_to"),
            status=row.get("status", "active"),
            comment=row.get("comment", ""),
            created_at=row.get("created_at"),
        )

    def to_dict(self) -> dict:
        """Превращает объект Booking в словарь (без id — его ставит база)."""
        return {
            "user_id": self.user_id,
            "table_id": self.table_id,
            "booking_date": self.booking_date,
            "time_from": self.time_from,
            "time_to": self.time_to,
            "status": self.status,
            "comment": self.comment,
        }


class BookingRepository:
    """Репозиторий бронирований: CRUD-операции над таблицей bookings."""

    def __init__(self, db):
        # db — экземпляр PostgresDriver (с открытым соединением)
        self.db = db

    def create_table(self):
        """Создаёт таблицу bookings, если она ещё не существует.

        ВАЖНО: таблицы users и tables должны быть созданы раньше —
        на них ссылаются внешние ключи.
        """
        self.db.create_table(Booking.TABLE_NAME, Booking.COLUMNS_SQL)

    def drop_table(self):
        """Удаляет таблицу bookings вместе со всеми данными."""
        self.db.drop_table(Booking.TABLE_NAME)

    def create(self, user_id: int, table_id: int, booking_date, time_from, time_to,
               comment: str = "") -> Booking:
        """Создаёт бронирование и возвращает его с id."""
        row = self.db.insert(Booking.TABLE_NAME, {
            "user_id": user_id,
            "table_id": table_id,
            "booking_date": booking_date,
            "time_from": time_from,
            "time_to": time_to,
            "comment": comment,
        })
        return Booking.from_row(row)

    def get_by_id(self, booking_id: int) -> Optional[Booking]:
        """Ищет бронирование по id (или None, если не найдено)."""
        row = self.db.select_one(Booking.TABLE_NAME, where={"id": booking_id})
        return Booking.from_row(row) if row else None

    def get_by_user(self, user_id: int, limit: int = 100):
        """Возвращает все бронирования пользователя."""
        rows = self.db.select(Booking.TABLE_NAME, where={"user_id": user_id},
                              order_by="booking_date", limit=limit)
        return [Booking.from_row(row) for row in rows]

    def get_by_table(self, table_id: int, limit: int = 100):
        """Возвращает все бронирования конкретного стола."""
        rows = self.db.select(Booking.TABLE_NAME, where={"table_id": table_id},
                              order_by="booking_date", limit=limit)
        return [Booking.from_row(row) for row in rows]

    def get_active(self, limit: int = 100):
        """Возвращает список активных бронирований."""
        rows = self.db.select(Booking.TABLE_NAME, where={"status": "active"},
                              order_by="booking_date", limit=limit)
        return [Booking.from_row(row) for row in rows]

    def update(self, booking_id: int, **fields) -> int:
        """Обновляет поля бронирования; возвращает число обновлённых строк."""
        allowed = {"user_id", "table_id", "booking_date", "time_from",
                   "time_to", "status", "comment"}
        data = {k: v for k, v in fields.items() if k in allowed}
        if not data:
            return 0
        return self.db.update(Booking.TABLE_NAME, data, where={"id": booking_id})

    def cancel(self, booking_id: int) -> int:
        """Отменяет бронирование (status -> cancelled); возвращает число строк."""
        return self.db.update(Booking.TABLE_NAME, {"status": "cancelled"},
                              where={"id": booking_id})

    def delete(self, booking_id: int) -> int:
        """Удаляет бронирование по id; возвращает число удалённых строк."""
        return self.db.delete(Booking.TABLE_NAME, where={"id": booking_id})