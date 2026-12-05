import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta

DB_NAME = "sports_club.db"


def connect():
    db = sqlite3.connect(DB_NAME)
    db.execute("PRAGMA foreign_keys = ON")
    return db


def setup_database():
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS equipment (
            equip_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            sport TEXT NOT NULL,
            total_units INTEGER NOT NULL,
            available_units INTEGER NOT NULL,
            hourly_rent REAL NOT NULL,
            deposit_amount REAL NOT NULL
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS members (
            member_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            membership_no TEXT UNIQUE NOT NULL
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS rentals (
            rental_id INTEGER PRIMARY KEY AUTOINCREMENT,
            equip_id INTEGER NOT NULL,
            member_id INTEGER NOT NULL,
            rent_time TEXT NOT NULL,
            return_time TEXT,
            deposit_collected REAL NOT NULL,
            total_rent REAL NOT NULL,
            damage_fine REAL NOT NULL DEFAULT 0,
            status TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            duration_hours INTEGER NOT NULL,
            FOREIGN KEY (equip_id) REFERENCES equipment(equip_id),
            FOREIGN KEY (member_id) REFERENCES members(member_id)
        )""")


class SportsClubApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Sports Club Equipment Rental & Return Manager")
        self.root.geometry("1050x680")
        self.root.minsize(850, 600)

        tabs = ttk.Notebook(root)
        tabs.pack(fill="both", expand=True, padx=12, pady=12)
        rent_tab = ttk.Frame(tabs, padding=12)
        setup_tab = ttk.Frame(tabs, padding=12)
        tabs.add(rent_tab, text="Rent & Return")
        tabs.add(setup_tab, text="Equipment & Members")

        self.build_rent_tab(rent_tab)
        self.build_setup_tab(setup_tab)
        self.refresh_all()

    def build_rent_tab(self, parent):
        form = ttk.LabelFrame(parent, text="New Equipment Rental", padding=12)
        form.pack(fill="x")

        ttk.Label(form, text="Sport Category").grid(row=0, column=0, sticky="w", pady=5)
        self.sport_var = tk.StringVar()
        self.sport_combo = ttk.Combobox(form, textvariable=self.sport_var, state="readonly", width=24)
        self.sport_combo.grid(row=0, column=1, padx=8, pady=5, sticky="w")
        self.sport_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_equipment_choices())

        ttk.Label(form, text="Equipment Name").grid(row=0, column=2, sticky="w", pady=5)
        self.equipment_var = tk.StringVar()
        self.equipment_combo = ttk.Combobox(form, textvariable=self.equipment_var, state="readonly", width=30)
        self.equipment_combo.grid(row=0, column=3, padx=8, pady=5, sticky="w")

        ttk.Label(form, text="Member").grid(row=1, column=0, sticky="w", pady=5)
        self.member_var = tk.StringVar()
        self.member_combo = ttk.Combobox(form, textvariable=self.member_var, state="readonly", width=24)
        self.member_combo.grid(row=1, column=1, padx=8, pady=5, sticky="w")

        ttk.Label(form, text="Quantity Rented").grid(row=1, column=2, sticky="w", pady=5)
        self.qty_var = tk.IntVar(value=1)
        ttk.Spinbox(form, from_=1, to=1000, textvariable=self.qty_var, width=8).grid(
            row=1, column=3, padx=8, pady=5, sticky="w")

        ttk.Label(form, text="Duration (Hours)").grid(row=2, column=0, sticky="w", pady=5)
        self.hours_var = tk.IntVar(value=1)
        ttk.Spinbox(form, from_=1, to=1000, textvariable=self.hours_var, width=8).grid(
            row=2, column=1, padx=8, pady=5, sticky="w")
        ttk.Button(form, text="Rent Equipment", command=self.rent_equipment).grid(
            row=2, column=3, padx=8, pady=8, sticky="w")

        return_form = ttk.LabelFrame(parent, text="Return Selected Rental", padding=10)
        return_form.pack(fill="x", pady=(12, 8))
        ttk.Label(return_form, text="Damage Fine (₹)").pack(side="left")
        self.fine_var = tk.StringVar(value="0")
        ttk.Entry(return_form, textvariable=self.fine_var, width=12).pack(side="left", padx=10)
        ttk.Button(return_form, text="Return Equipment", command=self.return_equipment).pack(side="left")
        ttk.Button(return_form, text="Refresh", command=self.refresh_all).pack(side="right")

        ttk.Label(parent, text="Active Lending Ledger (select a rental to return)").pack(anchor="w", pady=(7, 5))
        columns = ("id", "member", "equipment", "qty", "rent_time", "due", "rent", "deposit")
        self.ledger = ttk.Treeview(parent, columns=columns, show="headings", height=12)
        headings = ("Rental ID", "Member", "Equipment", "Qty", "Rent Time", "Due Time", "Rent ₹", "Deposit ₹")
        widths = (75, 130, 155, 50, 145, 145, 85, 90)
        for col, heading, width in zip(columns, headings, widths):
            self.ledger.heading(col, text=heading)
            self.ledger.column(col, width=width, minwidth=48, anchor="center")
        self.ledger.pack(fill="both", expand=True)

    def build_setup_tab(self, parent):
        equipment_box = ttk.LabelFrame(parent, text="Add Equipment", padding=12)
        equipment_box.pack(fill="x", pady=(0, 12))
        self.eq_inputs = {}
        equipment_fields = [
            ("Name", "name"), ("Sport", "sport"), ("Total Units", "units"),
            ("Hourly Rent ₹", "rent"), ("Deposit / Unit ₹", "deposit")
        ]
        for i, (label, key) in enumerate(equipment_fields):
            ttk.Label(equipment_box, text=label).grid(row=0, column=i, padx=5, sticky="w")
            entry = ttk.Entry(equipment_box, width=18)
            entry.grid(row=1, column=i, padx=5, pady=5)
            self.eq_inputs[key] = entry
        ttk.Button(equipment_box, text="Add Equipment", command=self.add_equipment).grid(
            row=1, column=5, padx=8)

        member_box = ttk.LabelFrame(parent, text="Register Member", padding=12)
        member_box.pack(fill="x", pady=(0, 12))
        self.member_inputs = {}
        for i, (label, key) in enumerate([("Name", "name"), ("Phone", "phone"),
                                          ("Membership No", "number")]):
            ttk.Label(member_box, text=label).grid(row=0, column=i, padx=5, sticky="w")
            entry = ttk.Entry(member_box, width=25)
            entry.grid(row=1, column=i, padx=5, pady=5)
            self.member_inputs[key] = entry
        ttk.Button(member_box, text="Add Member", command=self.add_member).grid(
            row=1, column=3, padx=8)

        ttk.Label(parent, text="Equipment Stock").pack(anchor="w", pady=(0, 5))
        cols = ("id", "name", "sport", "total", "available", "rent", "deposit")
        self.stock = ttk.Treeview(parent, columns=cols, show="headings", height=10)
        for col, title in zip(cols, ("ID", "Name", "Sport", "Total", "Available", "Hourly ₹", "Deposit ₹")):
            self.stock.heading(col, text=title)
            self.stock.column(col, width=115, anchor="center")
        self.stock.pack(fill="both", expand=True)

    def add_equipment(self):
        try:
            name = self.eq_inputs["name"].get().strip()
            sport = self.eq_inputs["sport"].get().strip()
            units = int(self.eq_inputs["units"].get())
            rent = float(self.eq_inputs["rent"].get())
            deposit = float(self.eq_inputs["deposit"].get())
            if not name or not sport or units <= 0 or rent < 0 or deposit < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Details", "Enter a name, sport, positive units and valid non-negative amounts.")
            return
        with connect() as db:
            db.execute("""INSERT INTO equipment (name, sport, total_units, available_units, hourly_rent, deposit_amount)
                          VALUES (?, ?, ?, ?, ?, ?)""", (name, sport, units, units, rent, deposit))
        for entry in self.eq_inputs.values():
            entry.delete(0, tk.END)
        self.refresh_all()
        messagebox.showinfo("Saved", "Equipment added successfully.")

    def add_member(self):
        name = self.member_inputs["name"].get().strip()
        phone = self.member_inputs["phone"].get().strip()
        number = self.member_inputs["number"].get().strip()
        if not all((name, phone, number)):
            messagebox.showerror("Missing Details", "Fill in all member details.")
            return
        try:
            with connect() as db:
                db.execute("INSERT INTO members (name, phone, membership_no) VALUES (?, ?, ?)",
                           (name, phone, number))
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate", "Membership number already exists.")
            return
        for entry in self.member_inputs.values():
            entry.delete(0, tk.END)
        self.refresh_all()
        messagebox.showinfo("Saved", "Member registered successfully.")

    def refresh_equipment_choices(self):
        sport = self.sport_var.get()
        with connect() as db:
            rows = db.execute("""SELECT equip_id, name, available_units FROM equipment
                                 WHERE sport = ? ORDER BY name""", (sport,)).fetchall()
        self.equipment_lookup = {f"{row[0]} - {row[1]} (Available: {row[2]})": row[0] for row in rows}
        self.equipment_combo["values"] = list(self.equipment_lookup)
        self.equipment_var.set("")

    def refresh_all(self):
        with connect() as db:
            equipment = db.execute("SELECT * FROM equipment ORDER BY sport, name").fetchall()
            members = db.execute("SELECT member_id, name, membership_no FROM members ORDER BY name").fetchall()
            active = db.execute("""SELECT r.rental_id, m.name, e.name, r.quantity, r.rent_time,
                                       r.duration_hours, r.total_rent, r.deposit_collected
                                FROM rentals r
                                JOIN members m ON r.member_id = m.member_id
                                JOIN equipment e ON r.equip_id = e.equip_id
                                WHERE r.status = 'Active' ORDER BY r.rental_id DESC""").fetchall()

        sports = sorted({row[2] for row in equipment})
        self.sport_combo["values"] = sports
        if self.sport_var.get() not in sports:
            self.sport_var.set(sports[0] if sports else "")
        self.refresh_equipment_choices()
        self.member_lookup = {f"{row[0]} - {row[1]} ({row[2]})": row[0] for row in members}
        self.member_combo["values"] = list(self.member_lookup)
        if self.member_var.get() not in self.member_lookup:
            self.member_var.set("")

        for item in self.stock.get_children():
            self.stock.delete(item)
        for row in equipment:
            self.stock.insert("", "end", values=row)
        for item in self.ledger.get_children():
            self.ledger.delete(item)
        for rental_id, member, equip, qty, rent_time, hours, rent, deposit in active:
            due = (datetime.strptime(rent_time, "%Y-%m-%d %H:%M") + timedelta(hours=hours)).strftime("%Y-%m-%d %H:%M")
            self.ledger.insert("", "end", values=(rental_id, member, equip, qty, rent_time,
                                                   due, f"{rent:.2f}", f"{deposit:.2f}"))

    def rent_equipment(self):
        equip_id = self.equipment_lookup.get(self.equipment_var.get())
        member_id = self.member_lookup.get(self.member_var.get())
        if not equip_id or not member_id:
            messagebox.showerror("Missing Selection", "Select an equipment item and a member.")
            return
        try:
            qty, hours = int(self.qty_var.get()), int(self.hours_var.get())
            if qty <= 0 or hours <= 0:
                raise ValueError
        except (ValueError, tk.TclError):
            messagebox.showerror("Invalid Quantity", "Quantity and duration must be positive whole numbers.")
            return
        with connect() as db:
            row = db.execute("SELECT available_units, hourly_rent, deposit_amount FROM equipment WHERE equip_id = ?",
                             (equip_id,)).fetchone()
            if not row or qty > row[0]:
                messagebox.showerror("Insufficient Stock", "Not enough equipment units available.")
                return
            total_rent = qty * hours * row[1]
            total_deposit = qty * row[2]
            now = datetime.now().strftime("%Y-%m-%d %H:%M")
            cursor = db.execute("""INSERT INTO rentals
                (equip_id, member_id, rent_time, return_time, deposit_collected, total_rent,
                 damage_fine, status, quantity, duration_hours)
                VALUES (?, ?, ?, NULL, ?, ?, 0, 'Active', ?, ?)""",
                (equip_id, member_id, now, total_deposit, total_rent, qty, hours))
            db.execute("UPDATE equipment SET available_units = available_units - ? WHERE equip_id = ?",
                       (qty, equip_id))
            rental_id = cursor.lastrowid
        self.refresh_all()
        messagebox.showinfo("Rental Created", f"Rental ID: {rental_id}\nRent: ₹{total_rent:.2f}\nDeposit collected: ₹{total_deposit:.2f}")

    def return_equipment(self):
        selection = self.ledger.selection()
        if not selection:
            messagebox.showerror("Select Rental", "Select an active rental from the ledger.")
            return
        try:
            fine = float(self.fine_var.get())
            if fine < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Fine", "Enter a valid, non-negative damage fine.")
            return
        rental_id = int(self.ledger.item(selection[0], "values")[0])
        with connect() as db:
            row = db.execute("""SELECT equip_id, quantity, deposit_collected, total_rent
                                FROM rentals WHERE rental_id = ? AND status = 'Active'""", (rental_id,)).fetchone()
            if not row:
                messagebox.showerror("Not Found", "Rental is no longer active.")
                self.refresh_all()
                return
            equip_id, qty, deposit, rent = row
            db.execute("""UPDATE rentals SET return_time = ?, damage_fine = ?, status = 'Returned'
                          WHERE rental_id = ?""", (datetime.now().strftime("%Y-%m-%d %H:%M"), fine, rental_id))
            db.execute("UPDATE equipment SET available_units = available_units + ? WHERE equip_id = ?",
                       (qty, equip_id))
        self.fine_var.set("0")
        self.refresh_all()
        messagebox.showinfo("Return Completed", f"Rental ID: {rental_id}\nRent: ₹{rent:.2f}\nDamage fine: ₹{fine:.2f}\nTotal charges: ₹{rent + fine:.2f}\nDeposit to refund: ₹{max(0, deposit - fine):.2f}")


if __name__ == "__main__":
    setup_database()
    root = tk.Tk()
    SportsClubApp(root)
    root.mainloop()
