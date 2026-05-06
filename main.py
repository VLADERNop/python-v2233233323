import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk
from reportlab.pdfgen import canvas
import json
import os

# ---------------- JSON ----------------
JSON_FILE = "data.json"

def load_json():
    if not os.path.exists(JSON_FILE):
        return []
    with open(JSON_FILE, "r") as f:
        return json.load(f)

def save_json(data):
    with open(JSON_FILE, "w") as f:
        json.dump(data, f, indent=4)

# ---------------- DATABASE INIT ----------------
conn = sqlite3.connect("app.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE,
    password TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer TEXT,
    net REAL,
    vat REAL,
    total REAL
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT
)
""")

conn.commit()
conn.close()

# ---------------- REGISTER ----------------
def register():
    u = reg_user.get()
    p = reg_pass.get()

    conn = sqlite3.connect("app.db")
    cursor = conn.cursor()

    try:
        cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)", (u, p))
        conn.commit()
        messagebox.showinfo("OK", "User created")
    except:
        messagebox.showerror("Error", "User exists")

    conn.close()

# ---------------- LOGIN ----------------
def login():
    u = user_entry.get()
    p = pass_entry.get()

    conn = sqlite3.connect("app.db")
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users WHERE username=? AND password=?", (u, p))
    user = cursor.fetchone()

    conn.close()

    if user:
        login_window.destroy()
        open_main()
    else:
        messagebox.showerror("Error", "Wrong login")

# ---------------- PDF ----------------
def generate_pdf(iid, customer, net, vat, total):
    c = canvas.Canvas(f"invoice_{iid}.pdf")
    c.drawString(100, 800, f"INVOICE #{iid}")
    c.drawString(100, 770, f"Customer: {customer}")
    c.drawString(100, 740, f"Net: {net}")
    c.drawString(100, 720, f"VAT: {vat}")
    c.drawString(100, 700, f"Total: {total}")
    c.save()

# ---------------- MAIN APP ----------------
def open_main():

    app = tk.Tk()
    app.title("Pelatologio")
    app.geometry("900x650")
    app.configure(bg="#0f172a")

    global customer_var, customer_dropdown, net_entry, tree, json_text

    # ---------------- LOADERS ----------------
    def load_customers():
        conn = sqlite3.connect("app.db")
        cursor = conn.cursor()

        cursor.execute("SELECT name FROM customers")
        data = [r[0] for r in cursor.fetchall()]

        conn.close()
        customer_dropdown["values"] = data

    def load_invoices():
        for i in tree.get_children():
            tree.delete(i)

        conn = sqlite3.connect("app.db")
        cursor = conn.cursor()

        for row in cursor.execute("SELECT * FROM invoices"):
            tree.insert("", tk.END, values=row)

        conn.close()

    def load_json_view():
        json_text.delete("1.0", tk.END)
        for i in load_json():
            json_text.insert(tk.END, str(i) + "\n")

    # ---------------- SAVE POPUP ----------------
    def open_add_popup():

        popup = tk.Toplevel(app)
        popup.title("Add Data")
        popup.geometry("300x300")
        popup.configure(bg="#1e293b")

        tk.Label(popup, text="Customer", bg="#1e293b", fg="white").pack()
        name_e = tk.Entry(popup)
        name_e.pack()

        tk.Label(popup, text="Username", bg="#1e293b", fg="white").pack()
        user_e = tk.Entry(popup)
        user_e.pack()

        tk.Label(popup, text="Net", bg="#1e293b", fg="white").pack()
        net_e = tk.Entry(popup)
        net_e.pack()

        def save():

            name = name_e.get()
            username = user_e.get()

            try:
                net = float(net_e.get())
            except:
                messagebox.showerror("Error", "Invalid number")
                return

            vat = net * 0.24
            total = net + vat

            # DB
            conn = sqlite3.connect("app.db")
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO invoices (customer, net, vat, total)
                VALUES (?, ?, ?, ?)
            """, (name, net, vat, total))

            conn.commit()
            iid = cursor.lastrowid
            conn.close()

            # JSON
            data = load_json()
            data.append({
                "id": iid,
                "customer": name,
                "username": username,
                "net": net,
                "vat": vat,
                "total": total
            })
            save_json(data)

            generate_pdf(iid, name, net, vat, total)

            load_invoices()
            load_json_view()
            load_customers()

            popup.destroy()
            messagebox.showinfo("OK", "Saved")

        tk.Button(popup, text="SAVE", command=save, bg="#22c55e").pack(pady=10)

    # ---------------- UI ----------------
    tk.Label(app, text="📊 PELATOLOGIO", font=("Arial", 20, "bold"),
             bg="#0f172a", fg="#38bdf8").pack(pady=10)

    tk.Button(app, text="➕ IN PUT DATA BASE",
              command=open_add_popup,
              bg="#38bdf8",
              font=("Arial", 10, "bold")).pack(pady=10)

    # DROPDOWN
    customer_var = tk.StringVar()

    customer_dropdown = ttk.Combobox(app, textvariable=customer_var)
    customer_dropdown.pack()

    # NET
    tk.Label(app, text="Net Amount", bg="#0f172a", fg="white").pack()

    net_entry = tk.Entry(app)
    net_entry.pack()

    # TABLE
    tree = ttk.Treeview(app, columns=("ID","Customer","Net","VAT","Total"), show="headings")
    for c in ("ID","Customer","Net","VAT","Total"):
        tree.heading(c, text=c)
    tree.pack()

    # JSON
    tk.Label(app, text="JSON DATA", bg="#0f172a", fg="#38bdf8").pack()

    json_text = tk.Text(app, height=10, bg="#1e293b", fg="white")
    json_text.pack()

    load_customers()
    load_invoices()
    load_json_view()

    app.mainloop()

# ---------------- LOGIN ----------------
login_window = tk.Tk()
login_window.title("Pelatologio Login")
login_window.configure(bg="#0f172a")

tk.Label(login_window, text="Username", bg="#0f172a", fg="white").pack()
user_entry = tk.Entry(login_window)
user_entry.pack()

tk.Label(login_window, text="Password", bg="#0f172a", fg="white").pack()
pass_entry = tk.Entry(login_window, show="*")
pass_entry.pack()

tk.Button(login_window, text="Login", command=login, bg="#38bdf8").pack(pady=5)

tk.Label(login_window, text="Register", bg="#0f172a", fg="#38bdf8").pack()

reg_user = tk.Entry(login_window)
reg_user.pack()

reg_pass = tk.Entry(login_window, show="*")
reg_pass.pack()

tk.Button(login_window, text="Create Account", command=register, bg="#22c55e").pack()

login_window.mainloop()