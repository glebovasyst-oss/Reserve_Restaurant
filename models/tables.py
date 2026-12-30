# Модель стола для бронирования в ресторане.
# Каждый объект Table описывает один конкретный стол в ресторане.
#
#     from models.tables import Table, TableRepository
#
#     with PostgresDriver() as db:
#         repo = TableRepository(db)
#         repo.create_table()                       # создать таблицу, если её нет
#         repo.create(5, 4, "Основной зал")          # новый стол
#         table = repo.get_by_number(5)

# dataclass позволяет описать модель как простой класс с полями
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Table:
    """Один конкретный стол в ресторане."""

    id: Optional[int] = None            # идентификатор (генерируется базой)
    table_number: int = 0               # номер стола (уникальный)
    capacity: int = 4                   # количество посадочных мест
    zone: str = ""                      # зона/зал ("Основной зал", "Терраса" и т.п.)
    status: str = "free"                # статус: "free" (свободен),
                                        # "reserved" (зарезервирован), "busy" (занят)
    created_at: Optional[datetime] = None  # дата и время добавления

    TABLE_NAME = "tables"

    # Описание колонок для CREATE TABLE (в формате create_table из драйвера)
    COLUMNS_SQL = (
        "id SERIAL PRIMARY KEY, "
        "table_number INT UNIQUE NOT NULL, "
        "capacity INT NOT NULL DEFAULT 4, "
        "zone VARCHAR(100) NOT NULL DEFAULT '', "
        "status VARCHAR(20) NOT NULL DEFAULT 'free', "
        "created_at TIMESTAMP NOT NULL DEFAULT NOW()"
    )

    @classmethod
    def from_row(cls, row: dict) -> "Table":
        """Превращает запись из базы (словарь) в объект Table."""
        return cls(
            id=row.get("id"),
            table_number=row.get("table_number", 0),
            capacity=row.get("capacity", 4),
            zone=row.get("zone", ""),
            status=row.get("status", "free"),
            created_at=row.get("created_at"),
        )

    def to_dict(self) -> dict:
        """Превращает объект Table в словарь (без id — его ставит база)."""
        return {
            "table_number": self.table_number,
            "capacity": self.capacity,
            "zone": self.zone,
            "status": self.status,
        }


class TableRepository:
    """Репозиторий столов: CRUD-операции над таблицей tables."""

    def __init__(self, db):
        # db — экземпляр PostgresDriver (с открытым соединением)
        self.db = db

    def create_table(self):
        """Создаёт таблицу tables, если она ещё не существует."""
        self.db.create_table(Table.TABLE_NAME, Table.COLUMNS_SQL)

    def drop_table(self):
        """Удаляет таблицу tables вместе со всеми данными."""
        self.db.drop_table(Table.TABLE_NAME)

    def create(self, table_number: int, capacity: int, zone: str) -> Table:
        """Добавляет новый стол и возвращает его с id."""
        row = self.db.insert(Table.TABLE_NAME, {
            "table_number": table_number,
            "capacity": capacity,
            "zone": zone,
        })
        return Table.from_row(row)

    def get_by_id(self, table_id: int) -> Optional[Table]:
        """Ищет стол по id (или None, если не найден)."""
        row = self.db.select_one(Table.TABLE_NAME, where={"id": table_id})
        return Table.from_row(row) if row else None

    def get_by_number(self, table_number: int) -> Optional[Table]:
        """Ищет стол по номеру."""
        row = self.db.select_one(Table.TABLE_NAME, where={"table_number": table_number})
        return Table.from_row(row) if row else None

    def get_all(self, limit: int = 100):
        """Возвращает список всех столов (по умолчанию до 100)."""
        rows = self.db.select(Table.TABLE_NAME, order_by="table_number", limit=limit)
        return [Table.from_row(row) for row in rows]

    def get_available(self):
        """Возвращает список свободных столов (status = 'free')."""
        rows = self.db.select(Table.TABLE_NAME, where={"status": "free"},
                              order_by="table_number")
        return [Table.from_row(row) for row in rows]

    def update(self, table_id: int, **fields) -> int:
        """Обновляет поля стола; возвращает число обновлённых строк."""
        allowed = {"table_number", "capacity", "zone", "status"}
        data = {k: v for k, v in fields.items() if k in allowed}
        if not data:
            return 0
        return self.db.update(Table.TABLE_NAME, data, where={"id": table_id})

    def delete(self, table_id: int) -> int:
        """Удаляет стол по id; возвращает число удалённых строк."""
        return self.db.delete(Table.TABLE_NAME, where={"id": table_id})