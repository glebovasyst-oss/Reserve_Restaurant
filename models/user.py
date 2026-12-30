# Модель пользователя для мини-системы бронирования.
#
#     from models.user import User, UserRepository
#
#     with PostgresDriver() as db:
#         repo = UserRepository(db)
#         repo.create_table()                       # создать таблицу, если её нет
#         user = repo.create("Иван", "ivan@mail.ru", "+79001234567", "хэш_пароля")
#         user = repo.get_by_email("ivan@mail.ru")

# dataclass позволяет описать модель как простой класс с полями
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class User:
    """Пользователь мини-системы бронирования."""

    id: Optional[int] = None            # идентификатор (генерируется базой)
    full_name: str = ""                 # ФИО пользователя
    email: str = ""                     # электронная почта (уникальная)
    phone: str = ""                     # номер телефона
    password_hash: str = ""             # хэш пароля (сам пароль не храним!)
    role: str = "client"                # роль: "client" или "admin"
    is_active: bool = True              # активен ли аккаунт
    created_at: Optional[datetime] = None  # дата и время регистрации

    TABLE_NAME = "users"

    # Описание колонок для CREATE TABLE (в формате create_table из драйвера)
    COLUMNS_SQL = (
        "id SERIAL PRIMARY KEY, "
        "full_name VARCHAR(200) NOT NULL, "
        "email VARCHAR(200) UNIQUE NOT NULL, "
        "phone VARCHAR(20), "
        "password_hash VARCHAR(255) NOT NULL, "
        "role VARCHAR(20) NOT NULL DEFAULT 'client', "
        "is_active BOOLEAN NOT NULL DEFAULT TRUE, "
        "created_at TIMESTAMP NOT NULL DEFAULT NOW()"
    )

    @classmethod
    def from_row(cls, row: dict) -> "User":
        """Превращает запись из базы (словарь) в объект User."""
        return cls(
            id=row.get("id"),
            full_name=row.get("full_name", ""),
            email=row.get("email", ""),
            phone=row.get("phone", ""),
            password_hash=row.get("password_hash", ""),
            role=row.get("role", "client"),
            is_active=row.get("is_active", True),
            created_at=row.get("created_at"),
        )

    def to_dict(self) -> dict:
        """Превращает объект User в словарь (без id — его ставит база)."""
        return {
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "password_hash": self.password_hash,
            "role": self.role,
            "is_active": self.is_active,
        }


class UserRepository:
    """Репозиторий пользователей: CRUD-операции над таблицей users."""

    def __init__(self, db):
        # db — экземпляр PostgresDriver (с открытым соединением)
        self.db = db

    def create_table(self):
        """Создаёт таблицу users, если она ещё не существует."""
        self.db.create_table(User.TABLE_NAME, User.COLUMNS_SQL)

    def drop_table(self):
        """Удаляет таблицу users вместе со всеми данными."""
        self.db.drop_table(User.TABLE_NAME)

    def create(self, full_name: str, email: str, phone: str, password_hash: str) -> User:
        """Регистрирует нового пользователя и возвращает его с id."""
        row = self.db.insert(User.TABLE_NAME, {
            "full_name": full_name,
            "email": email,
            "phone": phone,
            "password_hash": password_hash,
        })
        return User.from_row(row)

    def get_by_id(self, user_id: int) -> Optional[User]:
        """Ищет пользователя по id (или None, если не найден)."""
        row = self.db.select_one(User.TABLE_NAME, where={"id": user_id})
        return User.from_row(row) if row else None

    def get_by_email(self, email: str) -> Optional[User]:
        """Ищет пользователя по email (используется при входе в систему)."""
        row = self.db.select_one(User.TABLE_NAME, where={"email": email})
        return User.from_row(row) if row else None

    def get_all(self, limit: int = 100):
        """Возвращает список пользователей (по умолчанию до 100)."""
        rows = self.db.select(User.TABLE_NAME, order_by="id", limit=limit)
        return [User.from_row(row) for row in rows]

    def update(self, user_id: int, **fields) -> int:
        """Обновляет поля пользователя; возвращает число обновлённых строк."""
        allowed = {"full_name", "email", "phone", "password_hash", "role", "is_active"}
        data = {k: v for k, v in fields.items() if k in allowed}
        if not data:
            return 0
        return self.db.update(User.TABLE_NAME, data, where={"id": user_id})

    def delete(self, user_id: int) -> int:
        """Удаляет пользователя по id; возвращает число удалённых строк."""
        return self.db.delete(User.TABLE_NAME, where={"id": user_id})