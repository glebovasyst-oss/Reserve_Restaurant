# Модуль-драйвер для работы с базой данных PostgreSQL.
# Предназначен для использования во внешних проектах:
#
#     from postgres_driver import PostgresDriver
#
#     db = PostgresDriver()          # читает настройки из .env
#     db.connect()                   # открывает соединение
#     db.insert("users", {"name": "Иван", "age": 30})
#     rows = db.select("users", where={"id": 1})
#     db.update("users", {"age": 31}, where={"id": 1})
#     db.delete("users", where={"id": 1})
#     db.close()
#
# Либо как контекст-менеджер:
#
#     with PostgresDriver() as db:
#         rows = db.select("users")

# Модуль os нужен, чтобы читать переменные окружения (DB_HOST, DB_PORT и т.д.)
import os
# psycopg — драйвер PostgreSQL: он позволяет Python общаться с сервером PostgreSQL
import psycopg

# python-dotenv читает файл .env и подставляет его содержимое
# в переменные окружения, чтобы os.getenv(...) их увидел
from dotenv import load_dotenv


class PostgresDriver:
    """Простой драйвер (обёртка) для PostgreSQL с CRUD-методами.

    Настройки подключения берутся из переменных окружения
    (или из файла .env, если он лежит рядом со скриптом):
    DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD.
    """

    def __init__(self, **overrides):
        # load_dotenv() находит файл .env рядом со скриптом и загружает
        # из него переменные в окружение процесса.
        load_dotenv()

        # Собираем словарь с параметрами подключения.
        # os.getenv("ИМЯ", "значение_по_умолчанию") возвращает значение переменной
        # окружения ИМЯ или "значение_по_умолчанию", если переменная не задана.
        # Аргументы overrides позволяют переопределить параметры вручную.
        self.params = {
            "host": overrides.get("host", os.getenv("DB_HOST", "localhost")),
            "port": int(overrides.get("port", os.getenv("DB_PORT", "5432"))),
            "dbname": overrides.get("dbname", os.getenv("DB_NAME", "test")),
            "user": overrides.get("user", os.getenv("DB_USER", "user")),
            "password": overrides.get("password", os.getenv("DB_PASSWORD", "")),
            "connect_timeout": int(overrides.get("connect_timeout", 5)),
        }

        # Соединение создано не будет, пока не вызван connect().
        self.conn = None

    # ------------------------------------------------------------------
    # Управление соединением
    # ------------------------------------------------------------------

    def connect(self):
        """Открывает соединение с базой данных.

        Возвращает себя (self), чтобы можно было использовать цепочки вызовов.
        """
        self.conn = psycopg.connect(**self.params)
        return self

    def close(self):
        """Закрывает соединение, если оно открыто."""
        if self.conn is not None:
            self.conn.close()
            self.conn = None

    # Контекст-менеджер: "with PostgresDriver() as db:"
    def __enter__(self):
        return self.connect()

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False

    # ------------------------------------------------------------------
    # Вспомогательные методы
    # ------------------------------------------------------------------

    def _require_connection(self):
        """Проверяет, что соединение открыто; иначе вызывает исключение."""
        if self.conn is None:
            raise RuntimeError(
                "Соединение не открыто. Сначала вызовите connect() "
                "или используйте PostgresDriver как контекст-менеджер."
            )

    def _build_where(self, where):
        """Превращает словарь условий в часть SQL WHERE.

        Пример: {"id": 1, "age": 30} -> (" WHERE id = %(w_id)s AND age = %(w_age)s",
                                             {"w_id": 1, "w_age": 30})

        Возвращает строку " WHERE ..." (или пустую строку) и словарь параметров.
        """
        if not where:
            return "", {}

        conditions = []
        conditions_params = {}
        # Параметры называем с префиксом "w_", чтобы они не конфликтовали
        # с параметрами данных (у которых префикс "d_").
        for i, (column, value) in enumerate(where.items()):
            key = f"w_{i}_{column}"
            conditions.append(f"{column} = %({key})s")
            conditions_params[key] = value

        return " WHERE " + " AND ".join(conditions), conditions_params

    def execute(self, query, params=None, commit=True):
        """Выполняет произвольный SQL-запрос и возвращает список строк.

        query — текст SQL, params — словарь параметров (опционально).
        commit=True — зафиксировать изменения (для INSERT/UPDATE/DELETE).
        """
        self._require_connection()
        with self.conn.cursor() as cur:
            cur.execute(query, params or {})
            # fetchall() возвращает все строки результата (для SELECT).
            rows = cur.fetchall() if cur.description else []
            if commit:
                self.conn.commit()
            return rows

    # ------------------------------------------------------------------
    # C — CREATE (создание записей и таблиц)
    # ------------------------------------------------------------------

    def insert(self, table, data):
        """Добавляет одну запись в таблицу.

        Пример: db.insert("users", {"name": "Иван", "age": 30})
        Возвращает словарь добавленной записи (с подставленными id и т.п.),
        если таблица имеет первичный ключ; иначе возвращает True.
        """
        columns = ", ".join(data.keys())
        # Параметры передаются через именованные плейсхолдеры %(имя)s —
        # это защищает от SQL-инъекций.
        values = ", ".join(f"%(d_{key})s" for key in data.keys())
        params = {f"d_{key}": value for key, value in data.items()}

        query = f"INSERT INTO {table} ({columns}) VALUES ({values})"
        # Если у таблицы есть PRIMARY KEY / RETURNING — вернём вставленную строку.
        # Для этого пробуем добавить RETURNING *; если таблицы нет таких полей,
        # PostgreSQL просто вернёт все колонки.
        self._require_connection()
        with self.conn.cursor() as cur:
            cur.execute(f"{query} RETURNING *", params)
            row = cur.fetchone()
            self.conn.commit()
            if row and cur.description:
                # Превращаем кортеж строки в словарь {имя_колонки: значение}.
                return dict(zip([col.name for col in cur.description], row))
            return True

    def insert_many(self, table, rows):
        """Добавляет несколько записей одной командой (быстрее, чем по одной).

        Пример: db.insert_many("users", [{"name": "A"}, {"name": "B"}])
        """
        if not rows:
            return 0

        columns = list(rows[0].keys())
        columns_sql = ", ".join(columns)
        # Собираем плейсхолдеры для каждой строки: (%(d_0_name)s, %(d_0_age)s), ...
        row_placeholders = ", ".join(
            "(" + ", ".join(f"%(d_{i}_{col})s" for col in columns) + ")"
            for i in range(len(rows))
        )
        params = {}
        for i, row in enumerate(rows):
            for col in columns:
                params[f"d_{i}_{col}"] = row[col]

        query = f"INSERT INTO {table} ({columns_sql}) VALUES {row_placeholders}"
        self._require_connection()
        with self.conn.cursor() as cur:
            cur.execute(query, params)
            inserted = cur.rowcount
            self.conn.commit()
            return inserted

    def create_table(self, table, columns_sql):
        """Создаёт таблицу.

        Пример: db.create_table("users", "id SERIAL PRIMARY KEY, name VARCHAR(100)")
        columns_sql — текст описания колонок так, как в CREATE TABLE.
        """
        self.execute(f"CREATE TABLE IF NOT EXISTS {table} ({columns_sql});", commit=True)

    def create_table_from_model(self, model):
        """Создаёт таблицу из модели, если она ещё не существует.

        На вход принимается класс-модель (например, User из models/user.py),
        у которого есть атрибуты:
            TABLE_NAME  — имя таблицы ("users");
            COLUMNS_SQL — описание колонок в формате CREATE TABLE.

        Пример:
            from models.user import User
            db.create_table_from_model(User)
        """
        table_name = getattr(model, "TABLE_NAME", None)
        columns_sql = getattr(model, "COLUMNS_SQL", None)
        if not table_name or not columns_sql:
            raise ValueError(
                f"Модель {model.__name__} должна содержать атрибуты "
                "TABLE_NAME и COLUMNS_SQL."
            )
        self.create_table(table_name, columns_sql)

    def drop_table(self, table, if_exists=True):
        """Удаляет таблицу вместе со всеми данными."""
        exists_clause = "IF EXISTS" if if_exists else ""
        self.execute(f"DROP TABLE {exists_clause} {table};", commit=True)

    # ------------------------------------------------------------------
    # R — READ (чтение записей)
    # ------------------------------------------------------------------

    def select(self, table, where=None, columns=None, order_by=None, limit=None):
        """Читает записи из таблицы.

        Пример: db.select("users", where={"age": 30}, limit=10)
        where — словарь условий "колонка = значение" (все через AND),
        columns — список колонок (по умолчанию все, "*"),
        order_by — имя колонки для сортировки,
        limit — максимальное количество строк.
        Возвращает список словарей {колонка: значение}.
        """
        columns_sql = ", ".join(columns) if columns else "*"
        where_sql, where_params = self._build_where(where)
        order_sql = f" ORDER BY {order_by}" if order_by else ""
        limit_sql = f" LIMIT {int(limit)}" if limit else ""

        query = f"SELECT {columns_sql} FROM {table}{where_sql}{order_sql}{limit_sql}"
        rows = self.execute(query, where_params, commit=False)
        # Превращаем список кортежей в список словарей — так удобнее работать.
        with self.conn.cursor() as cur:
            cur.execute(query, where_params)
            if cur.description:
                names = [col.name for col in cur.description]
                return [dict(zip(names, row)) for row in cur.fetchall()]
            return []

    def select_one(self, table, where=None):
        """Читает одну первую подходящую запись (или None, если не найдено)."""
        rows = self.select(table, where=where, limit=1)
        return rows[0] if rows else None

    def count(self, table, where=None):
        """Возвращает количество строк, подходящих под условия."""
        where_sql, where_params = self._build_where(where)
        rows = self.execute(
            f"SELECT COUNT(*) FROM {table}{where_sql}", where_params, commit=False
        )
        # Запрос всегда возвращает ровно одну строку с одним числом.
        return rows[0][0] if rows else 0

    # ------------------------------------------------------------------
    # U — UPDATE (обновление записей)
    # ------------------------------------------------------------------

    def update(self, table, data, where):
        """Обновляет записи, подходящие под условия.

        Пример: db.update("users", {"age": 31}, where={"id": 1})
        data — словарь "колонка = новое значение",
        where — словарь условий (обязателен, чтобы не обновить всю таблицу).
        Возвращает количество обновлённых строк.
        """
        if not where:
            raise ValueError("Для update() обязателен параметр where — "
                             "иначе будет обновлена вся таблица.")

        # SET-часть: "col1 = %(d_col1)s, col2 = %(d_col2)s"
        set_parts = ", ".join(f"{col} = %(d_{col})s" for col in data.keys())
        params = {f"d_{col}": value for col, value in data.items()}
        where_sql, where_params = self._build_where(where)
        params.update(where_params)

        query = f"UPDATE {table} SET {set_parts}{where_sql}"
        self._require_connection()
        with self.conn.cursor() as cur:
            cur.execute(query, params)
            updated = cur.rowcount
            self.conn.commit()
            return updated

    # ------------------------------------------------------------------
    # D — DELETE (удаление записей)
    # ------------------------------------------------------------------

    def delete(self, table, where):
        """Удаляет записи, подходящие под условия.

        Пример: db.delete("users", where={"id": 1})
        where — словарь условий (обязателен, чтобы не удалить всю таблицу).
        Возвращает количество удалённых строк.
        """
        if not where:
            raise ValueError("Для delete() обязателен параметр where — "
                             "иначе будет удалено всё из таблицы.")

        where_sql, where_params = self._build_where(where)
        query = f"DELETE FROM {table}{where_sql}"
        self._require_connection()
        with self.conn.cursor() as cur:
            cur.execute(query, where_params)
            deleted = cur.rowcount
            self.conn.commit()
            return deleted
