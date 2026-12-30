# Мини-система бронирования столов в ресторане

Учебный проект: система бронирования столов в ресторане с графическим
интерфейсом на tkinter и базой данных PostgreSQL.

## Возможности

- **Пользователи** — регистрация, редактирование, удаление;
- **Столы** — добавление столов с номером, количеством мест, залом
  и статусом (свободен / зарезервирован / занят);
- **Бронирования** — бронь конкретного стола конкретным пользователем
  на дату и интервал времени; отмена и удаление броней;
- **Проверка доступности** — проверка свободен ли стол на выбранное время;
- **Защита от пересечений** — система не даст создать две пересекающиеся
  брони на один и тот же стол (проверка на уровне бэкенда).

## Структура проекта

```
Reserve_Restaurant/
├── backend.py           # Бэкенд: CRUD-функции для всех моделей
├── gui.py               # Графический интерфейс (tkinter, 4 вкладки)
├── postgres_driver.py   # Драйвер (обёртка) для работы с PostgreSQL
├── models/
│   ├── user.py          # Модель User + UserRepository
│   ├── tables.py        # Модель Table + TableRepository
│   └── booking.py       # Модель Booking + BookingRepository (FK на users и tables)
├── requirements.txt     # Зависимости
├── .env                 # Настройки подключения к БД (в git НЕ попадает)
├── .envExample          # Шаблон настроек для .env
└── .gitignore
```

## Установка

1. Установите Python 3 и создайте виртуальное окружение:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Установите зависимости:

   ```powershell
   pip install -r requirements.txt
   ```

## Настройка базы данных

1. Установите и запустите PostgreSQL.
2. Создайте базу данных (например, через pgAdmin):

   ```sql
   CREATE DATABASE booking;
   ```

3. Создайте файл `.env` рядом со скриптом (образец — в `.envExample`):

   ```ini
   DB_HOST=localhost
   DB_PORT=5432
   DB_NAME=booking
   DB_USER=postgres
   DB_PASSWORD=ваш_пароль
   ```

   Настройки можно передать и вручную при создании драйвера — тогда они
   перекроют значения из `.env`:

   ```python
   db = PostgresDriver(host="192.168.1.10", dbname="mydb", user="admin", password="secret")
   ```

> **Важно:** файл `.env` содержит пароли. Не добавляйте его в git —
> он уже включён в `.gitignore`.

## Запуск

### Графический интерфейс

```powershell
python gui.py
```

При запуске таблицы в базе создаются автоматически
(`CREATE TABLE IF NOT EXISTS`). Интерфейс состоит из 4 вкладок:

| Вкладка | Действия |
|---|---|
| **Пользователи** | Добавление, редактирование, удаление, список |
| **Столы** | Добавление, редактирование, смена статуса, удаление, список |
| **Бронирования** | Создание брони (с проверкой занятости стола), отмена, удаление, список |
| **Проверка стола** | Проверка свободен ли стол на выбранное время + его брони на эту дату |

### Использование как библиотеки (бэкенд)

```python
from backend import (
    create_tables,
    create_user, get_user, get_all_users, update_user, delete_user,
    create_table_row, get_table, get_all_tables, update_table, delete_table,
    create_booking, get_booking, get_all_bookings, update_booking, delete_booking,
    check_table_availability,
)
from datetime import date, time

create_tables()  # создать таблицы, если их ещё нет

# Полный CRUD
user = create_user("Иван", "ivan@mail.ru", "+79001234567", "хэш_пароля")
table = create_table_row(5, 4, "Основной зал", status="free")
update_user(user.id, phone="+79009998877")

# Бронирование с запретом пересечений
d = date(2027, 1, 1)
if check_table_availability(table.id, d, time(18, 0), time(20, 0)):
    booking = create_booking(user.id, table.id, d, time(18, 0), time(20, 0))
else:
    print("Стол занят на это время")

# create_booking сама проверяет пересечения и выбрасывает ValueError,
# если стол уже забронирован на пересекающееся время.
```

## Модели данных

### User (таблица `users`)

| Колонка | Тип | Описание |
|---|---|---|
| id | SERIAL | первичный ключ |
| full_name | VARCHAR(200) | ФИО |
| email | VARCHAR(200) UNIQUE | электронная почта |
| phone | VARCHAR(20) | телефон |
| password_hash | VARCHAR(255) | хэш пароля |
| role | VARCHAR(20) | "client" / "admin" |
| is_active | BOOLEAN | активен ли аккаунт |
| created_at | TIMESTAMP | дата регистрации |

### Table (таблица `tables`)

| Колонка | Тип | Описание |
|---|---|---|
| id | SERIAL | первичный ключ |
| table_number | INT UNIQUE | номер стола |
| capacity | INT | количество мест |
| zone | VARCHAR(100) | зал/зона |
| status | VARCHAR(20) | "free" / "reserved" / "busy" |
| created_at | TIMESTAMP | дата добавления |

### Booking (таблица `bookings`)

| Колонка | Тип | Описание |
|---|---|---|
| id | SERIAL | первичный ключ |
| user_id | INT → users(id) | кто бронирует (FK, CASCADE) |
| table_id | INT → tables(id) | какой стол (FK, CASCADE) |
| booking_date | DATE | дата бронирования |
| time_from / time_to | TIME | интервал времени |
| status | VARCHAR(20) | "active" / "cancelled" / "completed" |
| comment | VARCHAR(500) | пожелания |
| created_at | TIMESTAMP | дата создания брони |

## Логика проверки доступности

Стол считается занятым, если на него есть активная бронь
(`status = 'active'`), интервал времени которой пересекается с
запрашиваемым (классическая проверка пересечения интервалов):

```sql
WHERE table_id = ... AND booking_date = ... AND status = 'active'
  AND time_from < :конец_новой
  AND time_to   > :начало_новой
```

Стыкующиеся брони (одна заканчивается в 20:00, другая начинается
в 20:00) не считаются пересечением. Отменённые брони
(`cancelled`) время не занимают.

## Драйвер postgres_driver.py

Модуль `postgres_driver.py` — обёртка над psycopg с CRUD-методами:

| Метод | Описание |
|---|---|
| `connect()` / `close()` | управление соединением |
| `with PostgresDriver() as db:` | контекст-менеджер |
| `insert(table, data)` / `insert_many(table, rows)` | создание записей |
| `create_table(table, columns_sql)` | создать таблицу |
| `create_table_from_model(model)` | создать таблицу из модели (`TABLE_NAME` + `COLUMNS_SQL`) |
| `drop_table(table)` | удалить таблицу |
| `select(...)` / `select_one(...)` / `count(...)` | чтение записей |
| `update(table, data, where)` | обновление |
| `delete(table, where)` | удаление |
| `execute(query, params)` | произвольный SQL |

Все значения передаются через именованные плейсхолдеры psycopg —
это защищает от SQL-инъекций. **Не подставляйте пользовательский ввод
в текст запроса через f-строки** — используйте параметры.

## Безопасность

- Файл `.env` с паролями исключён из git (`.gitignore`);
- пароли пользователей хранятся только в виде хэшей;
- все SQL-запросы параметризованы.