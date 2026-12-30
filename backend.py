from postgres_driver import PostgresDriver
from models.user import User, UserRepository
from models.tables import Table, TableRepository
from models.booking import Booking, BookingRepository


def create_tables():
    # PostgresDriver как контекст-менеджер: соединение откроется само,
    # а при выходе из блока закроется.
    with PostgresDriver() as db:
        # Порядок важен: сначала таблицы, на которые ссылаются внешние ключи,
        # то есть users и tables, и только потом bookings.
        db.create_table_from_model(User)
        db.create_table_from_model(Table)
        db.create_table_from_model(Booking)


# ------------------------------------------------------------------
# CRUD для пользователей (users)
# ------------------------------------------------------------------

def create_user(full_name: str, email: str, phone: str, password_hash: str):
    """Создаёт (добавляет) пользователя. Возвращает объект User."""
    with PostgresDriver() as db:
        return UserRepository(db).create(full_name, email, phone, password_hash)


def get_user(user_id: int):
    """Читает одного пользователя по id. Возвращает User или None."""
    with PostgresDriver() as db:
        return UserRepository(db).get_by_id(user_id)


def get_all_users(limit: int = 100):
    """Читает список всех пользователей."""
    with PostgresDriver() as db:
        return UserRepository(db).get_all(limit)


def update_user(user_id: int, **fields) -> int:
    """Обновляет данные пользователя (например, update_user(1, phone="...")).
    Возвращает число обновлённых строк."""
    with PostgresDriver() as db:
        return UserRepository(db).update(user_id, **fields)


def delete_user(user_id: int) -> int:
    """Удаляет пользователя по id. Возвращает число удалённых строк."""
    with PostgresDriver() as db:
        return UserRepository(db).delete(user_id)


# ------------------------------------------------------------------
# CRUD для столов (tables)
# ------------------------------------------------------------------

def create_table_row(table_number: int, capacity: int, zone: str,
                     status: str = "free"):
    """Создаёт (добавляет) стол. Возвращает объект Table.

    status: "free" (свободен), "reserved" (зарезервирован), "busy" (занят).
    """
    with PostgresDriver() as db:
        repo = TableRepository(db)
        table = repo.create(table_number, capacity, zone)
        if status != "free":
            repo.update(table.id, status=status)
            table = repo.get_by_id(table.id)
        return table


def get_table(table_id: int):
    """Читает один стол по id. Возвращает Table или None."""
    with PostgresDriver() as db:
        return TableRepository(db).get_by_id(table_id)


def get_all_tables(limit: int = 100):
    """Читает список всех столов."""
    with PostgresDriver() as db:
        return TableRepository(db).get_all(limit)


def update_table(table_id: int, **fields) -> int:
    """Обновляет данные стола (например, update_table(1, capacity=6)).
    Возвращает число обновлённых строк."""
    with PostgresDriver() as db:
        return TableRepository(db).update(table_id, **fields)


def delete_table(table_id: int) -> int:
    """Удаляет стол по id. Возвращает число удалённых строк."""
    with PostgresDriver() as db:
        return TableRepository(db).delete(table_id)


# ------------------------------------------------------------------
# CRUD для бронирований (bookings)
# ------------------------------------------------------------------

def get_booking(booking_id: int):
    """Читает одно бронирование по id. Возвращает Booking или None."""
    with PostgresDriver() as db:
        return BookingRepository(db).get_by_id(booking_id)


def get_all_bookings(limit: int = 100):
    """Читает список всех бронирований."""
    with PostgresDriver() as db:
        return BookingRepository(db).get_active(limit)


def update_booking(booking_id: int, **fields) -> int:
    """Обновляет бронирование (например, update_booking(1, status="completed")).
    Возвращает число обновлённых строк."""
    with PostgresDriver() as db:
        return BookingRepository(db).update(booking_id, **fields)


def delete_booking(booking_id: int) -> int:
    """Удаляет бронирование по id. Возвращает число удалённых строк."""
    with PostgresDriver() as db:
        return BookingRepository(db).delete(booking_id)


def check_table_availability(table_id: int, booking_date, time_from, time_to) -> bool:
    """Проверяет, свободен ли стол на выбранное время.

    Считает стол занятым, если на него уже есть активная бронь
    (status = 'active'), время которой пересекается с выбранным интервалом.
    Пересечение: существующая бронь началась раньше конца новой
    и ещё не закончилась к началу новой (классическая проверка интервалов).

    Возвращает True — стол свободен, False — уже занят.
    """
    with PostgresDriver() as db:
        query = """
            SELECT COUNT(*) FROM bookings
            WHERE table_id = %(table_id)s
              AND booking_date = %(booking_date)s
              AND status = 'active'
              AND time_from < %(time_to)s
              AND time_to > %(time_from)s
        """
        rows = db.execute(query, {
            "table_id": table_id,
            "booking_date": booking_date,
            "time_from": time_from,
            "time_to": time_to,
        }, commit=False)
        # Запрос всегда возвращает одну строку с числом пересечений.
        return rows[0][0] == 0


# Короткое псевдоним-имя для обратной совместимости
is_table_available = check_table_availability


def create_booking(user_id: int, table_id: int, booking_date, time_from, time_to,
                   comment: str = ""):
    """Создаёт бронирование с запретом пересекающихся броней.

    Перед записью проверяет, свободен ли стол на это время
    (check_table_availability). Если стол занят — бронирование
    НЕ создаётся, выбрасывается исключение ValueError.
    """
    if not check_table_availability(table_id, booking_date, time_from, time_to):
        raise ValueError(
            f"Стол id={table_id} уже забронирован на {booking_date} "
            f"с {time_from} до {time_to} — пересекается с существующей бронью."
        )
    with PostgresDriver() as db:
        return BookingRepository(db).create(user_id, table_id, booking_date,
                                            time_from, time_to, comment)

    







if __name__ == "__main__":
    create_tables()



