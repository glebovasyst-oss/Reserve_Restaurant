# Графический интерфейс мини-системы бронирования на tkinter.
# Каждая вкладка — своя сущность: пользователи, столы, бронирования,
# а также вкладка проверки свободен ли стол на выбранное время.
#
# Запуск:
#     python gui.py

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, datetime

import backend


# ------------------------------------------------------------------
# Вспомогательные функции
# ------------------------------------------------------------------

def parse_date(text: str) -> date:
    """Превращает строку 'ГГГГ-ММ-ДД' в объект date; иначе ошибка."""
    return datetime.strptime(text.strip(), "%Y-%m-%d").date()


def parse_time(text: str):
    """Превращает строку 'ЧЧ:ММ' в объект time; иначе ошибка."""
    return datetime.strptime(text.strip(), "%H:%M").time()


# Русские названия статусов стола для отображения в интерфейсе
TABLE_STATUS_NAMES = {
    "free": "Свободен",
    "reserved": "Зарезервирован",
    "busy": "Занят",
}


# ------------------------------------------------------------------
# Вкладка "Пользователи"
# ------------------------------------------------------------------

class UsersTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self._build()
        self.refresh()

    def _build(self):
        # --- Форма ввода данных ---
        form = ttk.LabelFrame(self, text="Данные пользователя")
        form.pack(fill="x", padx=10, pady=5)

        self.entries = {}
        fields = [
            ("full_name", "ФИО:"),
            ("email", "Email:"),
            ("phone", "Телефон:"),
            ("password_hash", "Пароль (хэш):"),
        ]
        for i, (key, label) in enumerate(fields):
            ttk.Label(form, text=label).grid(row=i, column=0, sticky="e", padx=5, pady=2)
            entry = ttk.Entry(form, width=35)
            entry.grid(row=i, column=1, sticky="w", padx=5, pady=2)
            self.entries[key] = entry

        # --- Кнопки ---
        buttons = ttk.Frame(self)
        buttons.pack(fill="x", padx=10, pady=5)
        ttk.Button(buttons, text="Добавить", command=self.create_user).pack(side="left", padx=3)
        ttk.Button(buttons, text="Обновить выбранного", command=self.update_user).pack(side="left", padx=3)
        ttk.Button(buttons, text="Удалить выбранного", command=self.delete_user).pack(side="left", padx=3)
        ttk.Button(buttons, text="Очистить форму", command=self.clear_form).pack(side="left", padx=3)
        ttk.Button(buttons, text="Обновить список", command=self.refresh).pack(side="left", padx=3)

        # --- Таблица со списком пользователей ---
        tree_frame = ttk.Frame(self)
        tree_frame.pack(fill="both", expand=True, padx=10, pady=5)

        columns = ("id", "full_name", "email", "phone", "role", "is_active")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=12)
        headers = {"id": "ID", "full_name": "ФИО", "email": "Email",
                   "phone": "Телефон", "role": "Роль", "is_active": "Активен"}
        for col in columns:
            self.tree.heading(col, text=headers[col])
            self.tree.column(col, width=60 if col == "id" else 120)
        self.tree.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        scrollbar.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=scrollbar.set)

        # Клик по строке заполняет форму данными пользователя
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

    def refresh(self):
        """Перечитывает пользователей из базы и обновляет таблицу."""
        for row in self.tree.get_children():
            self.tree.delete(row)
        for user in backend.get_all_users():
            self.tree.insert("", "end", values=(
                user.id, user.full_name, user.email,
                user.phone, user.role, "да" if user.is_active else "нет",
            ))

    def on_select(self, event):
        """При выборе строки подставляет её данные в форму."""
        selection = self.tree.selection()
        if not selection:
            return
        values = self.tree.item(selection[0], "values")
        self.entries["full_name"].delete(0, "end")
        self.entries["full_name"].insert(0, values[1])
        self.entries["email"].delete(0, "end")
        self.entries["email"].insert(0, values[2])
        self.entries["phone"].delete(0, "end")
        self.entries["phone"].insert(0, values[3])

    def _get_selected_id(self):
        """Возвращает id выбранного пользователя или None."""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Внимание", "Сначала выберите пользователя в списке.")
            return None
        return int(self.tree.item(selection[0], "values")[0])

    def create_user(self):
        try:
            user = backend.create_user(
                full_name=self.entries["full_name"].get().strip(),
                email=self.entries["email"].get().strip(),
                phone=self.entries["phone"].get().strip(),
                password_hash=self.entries["password_hash"].get().strip(),
            )
            messagebox.showinfo("Готово", f"Пользователь создан, id = {user.id}")
            self.refresh()
        except Exception as exc:
            messagebox.showerror("Ошибка", f"Не удалось создать пользователя:\n{exc}")

    def update_user(self):
        user_id = self._get_selected_id()
        if user_id is None:
            return
        try:
            fields = {}
            full_name = self.entries["full_name"].get().strip()
            email = self.entries["email"].get().strip()
            phone = self.entries["phone"].get().strip()
            if full_name:
                fields["full_name"] = full_name
            if email:
                fields["email"] = email
            if phone:
                fields["phone"] = phone
            if not fields:
                messagebox.showwarning("Внимание", "Заполните хотя бы одно поле.")
                return
            backend.update_user(user_id, **fields)
            messagebox.showinfo("Готово", "Данные пользователя обновлены.")
            self.refresh()
        except Exception as exc:
            messagebox.showerror("Ошибка", f"Не удалось обновить пользователя:\n{exc}")

    def delete_user(self):
        user_id = self._get_selected_id()
        if user_id is None:
            return
        if messagebox.askyesno("Подтверждение",
                               f"Удалить пользователя id={user_id}?\n"
                               "Его бронирования тоже будут удалены."):
            try:
                backend.delete_user(user_id)
                self.clear_form()
                self.refresh()
            except Exception as exc:
                messagebox.showerror("Ошибка", f"Не удалось удалить пользователя:\n{exc}")

    def clear_form(self):
        for entry in self.entries.values():
            entry.delete(0, "end")


# ------------------------------------------------------------------
# Вкладка "Столы"
# ------------------------------------------------------------------

class TablesTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self._build()
        self.refresh()

    def _build(self):
        # --- Форма ввода данных ---
        form = ttk.LabelFrame(self, text="Данные стола")
        form.pack(fill="x", padx=10, pady=5)

        self.entries = {}
        fields = [
            ("table_number", "Номер стола:"),
            ("capacity", "Мест:"),
            ("zone", "Зал/зона:"),
        ]
        for i, (key, label) in enumerate(fields):
            ttk.Label(form, text=label).grid(row=i, column=0, sticky="e", padx=5, pady=2)
            entry = ttk.Entry(form, width=20)
            entry.grid(row=i, column=1, sticky="w", padx=5, pady=2)
            self.entries[key] = entry

        # Статус стола — выпадающий список
        ttk.Label(form, text="Статус:").grid(row=len(fields), column=0, sticky="e", padx=5, pady=2)
        self.status_var = tk.StringVar(value="free")
        status_combo = ttk.Combobox(
            form, textvariable=self.status_var, width=18, state="readonly",
            values=list(TABLE_STATUS_NAMES.keys()),
        )
        status_combo.grid(row=len(fields), column=1, sticky="w", padx=5, pady=2)
        self.entries["status"] = status_combo

        # --- Кнопки ---
        buttons = ttk.Frame(self)
        buttons.pack(fill="x", padx=10, pady=5)
        ttk.Button(buttons, text="Добавить", command=self.create_table).pack(side="left", padx=3)
        ttk.Button(buttons, text="Обновить выбранного", command=self.update_table).pack(side="left", padx=3)
        ttk.Button(buttons, text="Удалить выбранного", command=self.delete_table).pack(side="left", padx=3)
        ttk.Button(buttons, text="Очистить форму", command=self.clear_form).pack(side="left", padx=3)
        ttk.Button(buttons, text="Обновить список", command=self.refresh).pack(side="left", padx=3)

        # --- Таблица со списком столов ---
        tree_frame = ttk.Frame(self)
        tree_frame.pack(fill="both", expand=True, padx=10, pady=5)

        columns = ("id", "table_number", "capacity", "zone", "status")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=12)
        headers = {"id": "ID", "table_number": "Номер", "capacity": "Мест",
                   "zone": "Зал", "status": "Статус"}
        for col in columns:
            self.tree.heading(col, text=headers[col])
            self.tree.column(col, width=60 if col == "id" else 110)
        self.tree.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        scrollbar.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.bind("<<TreeviewSelect>>", self.on_select)

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for table in backend.get_all_tables():
            self.tree.insert("", "end", values=(
                table.id, table.table_number, table.capacity,
                table.zone, TABLE_STATUS_NAMES.get(table.status, table.status),
            ))

    def on_select(self, event):
        selection = self.tree.selection()
        if not selection:
            return
        values = self.tree.item(selection[0], "values")
        self.entries["table_number"].delete(0, "end")
        self.entries["table_number"].insert(0, values[1])
        self.entries["capacity"].delete(0, "end")
        self.entries["capacity"].insert(0, values[2])
        self.entries["zone"].delete(0, "end")
        self.entries["zone"].insert(0, values[3])
        # Восстанавливаем статус по русскому названию из таблицы
        status_name = values[4]
        for key, name in TABLE_STATUS_NAMES.items():
            if name == status_name:
                self.entries["status"].set(key)
                break

    def _get_selected_id(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Внимание", "Сначала выберите стол в списке.")
            return None
        return int(self.tree.item(selection[0], "values")[0])

    def create_table(self):
        try:
            table = backend.create_table_row(
                table_number=int(self.entries["table_number"].get().strip()),
                capacity=int(self.entries["capacity"].get().strip()),
                zone=self.entries["zone"].get().strip(),
                status=self.entries["status"].get(),
            )
            messagebox.showinfo("Готово", f"Стол добавлен, id = {table.id}")
            self.refresh()
        except ValueError:
            messagebox.showerror("Ошибка", "Номер и количество мест должны быть числами.")
        except Exception as exc:
            messagebox.showerror("Ошибка", f"Не удалось создать стол:\n{exc}")

    def update_table(self):
        table_id = self._get_selected_id()
        if table_id is None:
            return
        try:
            fields = {}
            number = self.entries["table_number"].get().strip()
            capacity = self.entries["capacity"].get().strip()
            zone = self.entries["zone"].get().strip()
            if number:
                fields["table_number"] = int(number)
            if capacity:
                fields["capacity"] = int(capacity)
            if zone:
                fields["zone"] = zone
            # Статус всегда актуален — берём из выпадающего списка
            fields["status"] = self.entries["status"].get()
            backend.update_table(table_id, **fields)
            messagebox.showinfo("Готово", "Данные стола обновлены.")
            self.refresh()
        except ValueError:
            messagebox.showerror("Ошибка", "Номер и количество мест должны быть числами.")
        except Exception as exc:
            messagebox.showerror("Ошибка", f"Не удалось обновить стол:\n{exc}")

    def delete_table(self):
        table_id = self._get_selected_id()
        if table_id is None:
            return
        if messagebox.askyesno("Подтверждение",
                               f"Удалить стол id={table_id}?\n"
                               "Его бронирования тоже будут удалены."):
            try:
                backend.delete_table(table_id)
                self.clear_form()
                self.refresh()
            except Exception as exc:
                messagebox.showerror("Ошибка", f"Не удалось удалить стол:\n{exc}")

    def clear_form(self):
        for key in ("table_number", "capacity", "zone"):
            self.entries[key].delete(0, "end")
        self.entries["status"].set("free")


# ------------------------------------------------------------------
# Вкладка "Бронирования"
# ------------------------------------------------------------------

class BookingsTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self._build()
        self.refresh()

    def _build(self):
        # --- Форма ввода данных ---
        form = ttk.LabelFrame(self, text="Данные бронирования")
        form.pack(fill="x", padx=10, pady=5)

        self.entries = {}
        fields = [
            ("user_id", "ID пользователя:"),
            ("table_id", "ID стола:"),
            ("booking_date", "Дата (ГГГГ-ММ-ДД):"),
            ("time_from", "Время с (ЧЧ:ММ):"),
            ("time_to", "Время до (ЧЧ:ММ):"),
            ("comment", "Пожелания:"),
        ]
        for i, (key, label) in enumerate(fields):
            ttk.Label(form, text=label).grid(row=i, column=0, sticky="e", padx=5, pady=2)
            entry = ttk.Entry(form, width=25)
            entry.grid(row=i, column=1, sticky="w", padx=5, pady=2)
            self.entries[key] = entry

        # --- Кнопки ---
        buttons = ttk.Frame(self)
        buttons.pack(fill="x", padx=10, pady=5)
        ttk.Button(buttons, text="Забронировать", command=self.create_booking).pack(side="left", padx=3)
        ttk.Button(buttons, text="Отменить выбранную", command=self.cancel_booking).pack(side="left", padx=3)
        ttk.Button(buttons, text="Удалить выбранную", command=self.delete_booking).pack(side="left", padx=3)
        ttk.Button(buttons, text="Очистить форму", command=self.clear_form).pack(side="left", padx=3)
        ttk.Button(buttons, text="Обновить список", command=self.refresh).pack(side="left", padx=3)

        # --- Таблица со списком бронирований ---
        tree_frame = ttk.Frame(self)
        tree_frame.pack(fill="both", expand=True, padx=10, pady=5)

        columns = ("id", "user_id", "table_id", "booking_date",
                   "time_from", "time_to", "status", "comment")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=12)
        headers = {"id": "ID", "user_id": "Польз.", "table_id": "Стол",
                   "booking_date": "Дата", "time_from": "С", "time_to": "До",
                   "status": "Статус", "comment": "Пожелания"}
        for col in columns:
            self.tree.heading(col, text=headers[col])
            self.tree.column(col, width=55 if col in ("id", "user_id", "table_id") else 100)
        self.tree.pack(side="left", fill="both", expand=True)

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        scrollbar.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.bind("<<TreeviewSelect>>", self.on_select)

    def refresh(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for booking in backend.get_all_bookings():
            self.tree.insert("", "end", values=(
                booking.id, booking.user_id, booking.table_id,
                booking.booking_date, booking.time_from, booking.time_to,
                booking.status, booking.comment,
            ))

    def on_select(self, event):
        selection = self.tree.selection()
        if not selection:
            return
        values = self.tree.item(selection[0], "values")
        self.entries["user_id"].delete(0, "end")
        self.entries["user_id"].insert(0, values[1])
        self.entries["table_id"].delete(0, "end")
        self.entries["table_id"].insert(0, values[2])
        self.entries["booking_date"].delete(0, "end")
        self.entries["booking_date"].insert(0, values[3])
        self.entries["time_from"].delete(0, "end")
        self.entries["time_from"].insert(0, values[4])
        self.entries["time_to"].delete(0, "end")
        self.entries["time_to"].insert(0, values[5])
        self.entries["comment"].delete(0, "end")
        self.entries["comment"].insert(0, values[7])

    def _get_selected_id(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Внимание", "Сначала выберите бронирование в списке.")
            return None
        return int(self.tree.item(selection[0], "values")[0])

    def create_booking(self):
        try:
            user_id = int(self.entries["user_id"].get().strip())
            table_id = int(self.entries["table_id"].get().strip())
            booking_date = parse_date(self.entries["booking_date"].get())
            time_from = parse_time(self.entries["time_from"].get())
            time_to = parse_time(self.entries["time_to"].get())
        except ValueError:
            messagebox.showerror(
                "Ошибка",
                "Проверьте данные: ID — числа, дата в формате ГГГГ-ММ-ДД, "
                "время в формате ЧЧ:ММ.",
            )
            return

        # Перед созданием проверяем, свободен ли стол на это время
        if not backend.check_table_availability(table_id, booking_date, time_from, time_to):
            messagebox.showwarning(
                "Стол занят",
                f"Стол id={table_id} уже забронирован на это время.\n"
                "Выберите другое время или другой стол.",
            )
            return

        try:
            # create_booking сам проверяет пересечения и не даст создать
            # бронь на занятое время (защита даже при прямом вызове)
            booking = backend.create_booking(
                user_id=user_id, table_id=table_id,
                booking_date=booking_date, time_from=time_from, time_to=time_to,
                comment=self.entries["comment"].get().strip(),
            )
            messagebox.showinfo("Готово", f"Бронирование создано, id = {booking.id}")
            self.refresh()
        except ValueError as exc:
            messagebox.showwarning("Стол занят", str(exc))
        except Exception as exc:
            messagebox.showerror("Ошибка", f"Не удалось создать бронирование:\n{exc}")

    def cancel_booking(self):
        booking_id = self._get_selected_id()
        if booking_id is None:
            return
        if messagebox.askyesno("Подтверждение",
                               f"Отменить бронирование id={booking_id}?"):
            try:
                backend.update_booking(booking_id, status="cancelled")
                self.refresh()
            except Exception as exc:
                messagebox.showerror("Ошибка", f"Не удалось отменить бронирование:\n{exc}")

    def delete_booking(self):
        booking_id = self._get_selected_id()
        if booking_id is None:
            return
        if messagebox.askyesno("Подтверждение",
                               f"Удалить бронирование id={booking_id} безвозвратно?"):
            try:
                backend.delete_booking(booking_id)
                self.clear_form()
                self.refresh()
            except Exception as exc:
                messagebox.showerror("Ошибка", f"Не удалось удалить бронирование:\n{exc}")

    def clear_form(self):
        for entry in self.entries.values():
            entry.delete(0, "end")


# ------------------------------------------------------------------
# Вкладка "Проверка доступности"
# ------------------------------------------------------------------

class AvailabilityTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self._build()

    def _build(self):
        # --- Форма проверки ---
        form = ttk.LabelFrame(self, text="Свободен ли стол на выбранное время?")
        form.pack(fill="x", padx=10, pady=5)

        self.entries = {}
        fields = [
            ("table_id", "ID стола:"),
            ("booking_date", "Дата (ГГГГ-ММ-ДД):"),
            ("time_from", "Время с (ЧЧ:ММ):"),
            ("time_to", "Время до (ЧЧ:ММ):"),
        ]
        for i, (key, label) in enumerate(fields):
            ttk.Label(form, text=label).grid(row=i, column=0, sticky="e", padx=5, pady=2)
            entry = ttk.Entry(form, width=20)
            entry.grid(row=i, column=1, sticky="w", padx=5, pady=2)
            self.entries[key] = entry

        ttk.Button(form, text="Проверить", command=self.check).grid(
            row=len(fields), column=0, columnspan=2, pady=8)

        # --- Результат проверки ---
        self.result_label = ttk.Label(self, text="", font=("", 12, "bold"))
        self.result_label.pack(pady=10)

        # --- Список активных бронирований выбранного стола ---
        tree_frame = ttk.LabelFrame(self, text="Активные бронирования этого стола")
        tree_frame.pack(fill="both", expand=True, padx=10, pady=5)

        columns = ("id", "booking_date", "time_from", "time_to", "comment")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=8)
        headers = {"id": "ID", "booking_date": "Дата", "time_from": "С",
                   "time_to": "До", "comment": "Пожелания"}
        for col in columns:
            self.tree.heading(col, text=headers[col])
            self.tree.column(col, width=100)
        self.tree.pack(side="left", fill="both", expand=True)

    def check(self):
        try:
            table_id = int(self.entries["table_id"].get().strip())
            booking_date = parse_date(self.entries["booking_date"].get())
            time_from = parse_time(self.entries["time_from"].get())
            time_to = parse_time(self.entries["time_to"].get())
        except ValueError:
            messagebox.showerror(
                "Ошибка",
                "Проверьте данные: ID — число, дата в формате ГГГГ-ММ-ДД, "
                "время в формате ЧЧ:ММ.",
            )
            return

        try:
            available = backend.check_table_availability(table_id, booking_date, time_from, time_to)
        except Exception as exc:
            messagebox.showerror("Ошибка", f"Не удалось проверить доступность:\n{exc}")
            return

        if available:
            self.result_label.configure(text="Стол СВОБОДЕН на это время", foreground="green")
        else:
            self.result_label.configure(text="Стол ЗАНЯТ на это время", foreground="red")

        # Показываем активные брони этого стола
        for row in self.tree.get_children():
            self.tree.delete(row)
        try:
            for booking in backend.get_all_bookings():
                if booking.table_id == table_id and booking.booking_date == booking_date:
                    self.tree.insert("", "end", values=(
                        booking.id, booking.booking_date,
                        booking.time_from, booking.time_to, booking.comment,
                    ))
        except Exception:
            pass


# ------------------------------------------------------------------
# Главное окно
# ------------------------------------------------------------------

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Система бронирования столов в ресторане")
        self.geometry("700x600")

        # Сначала создаём таблицы в базе, если их ещё нет
        backend.create_tables()

        # Вкладки (Notebook)
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=5, pady=5)

        notebook.add(UsersTab(notebook), text="Пользователи")
        notebook.add(TablesTab(notebook), text="Столы")
        notebook.add(BookingsTab(notebook), text="Бронирования")
        notebook.add(AvailabilityTab(notebook), text="Проверка стола")


if __name__ == "__main__":
    app = App()
    app.mainloop()