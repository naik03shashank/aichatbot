import sqlite3

# Connect to the same SQLite database file you created earlier
conn = sqlite3.connect("medicaldb.db")
cursor = conn.cursor()

# 🔹 Check doctors table
print("\n--- DOCTORS ---")
cursor.execute("SELECT id, name, specialization, experience FROM doctors")
for row in cursor.fetchall():
    print(row)

# 🔹 Check patients table
print("\n--- PATIENTS ---")
cursor.execute("SELECT id, name, gender, conditions FROM patients")
for row in cursor.fetchall():
    print(row)

# 🔹 (Optional) Check appointments table
print("\n--- APPOINTMENTS ---")
cursor.execute("SELECT * FROM appointments")
for row in cursor.fetchall():
    print(row)

conn.close()
