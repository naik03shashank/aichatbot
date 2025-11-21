import sqlite3

# connect (creates file if not exists)
conn = sqlite3.connect("medicaldb.db")
cursor = conn.cursor()

# create doctors table
cursor.execute("""
CREATE TABLE IF NOT EXISTS doctors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    email TEXT,
    phone TEXT,
    specialization TEXT,
    experience INTEGER,
    is_active BOOLEAN DEFAULT 1
)
""")

# create patients table
cursor.execute("""
CREATE TABLE IF NOT EXISTS patients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    email TEXT,
    phone TEXT,
    address TEXT,
    dob TEXT,
    gender TEXT,
    allergies TEXT,
    conditions TEXT,
    medications TEXT
)
""")

# create appointments table
cursor.execute("""
CREATE TABLE IF NOT EXISTS appointments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doctor_id INTEGER,
    patient_id INTEGER,
    appointment_date TEXT,
    appointment_time TEXT,
    status TEXT,
    department TEXT,
    notes TEXT,
    FOREIGN KEY(doctor_id) REFERENCES doctors(id),
    FOREIGN KEY(patient_id) REFERENCES patients(id)
)
""")

conn.commit()
conn.close()
print("✅ Database and tables created successfully!")
