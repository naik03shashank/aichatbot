import sqlite3

conn = sqlite3.connect("medicaldb.db")
cursor = conn.cursor()

# Doctors
doctors = [
    ("Dr. Jane Smith", "dr.jane.smith@healix.com", "+1-555-1001", "Cardiology", 15),
    ("Dr. Robert Johnson", "dr.robert.johnson@healix.com", "+1-555-1002", "Neurology", 12),
    ("Dr. Lisa Anderson", "dr.lisa.anderson@healix.com", "+1-555-1003", "Dermatology", 8),
    ("Dr. Mark Thompson", "dr.mark.thompson@healix.com", "+1-555-1004", "Orthopedics", 20)
]

cursor.executemany("""
INSERT INTO doctors (name, email, phone, specialization, experience)
VALUES (?, ?, ?, ?, ?)
""", doctors)

# Patients
patients = [
    ("John Smith", "john.smith@email.com", "+1-555-0101", "123 Main St, New York, NY", "1985-03-15", "Male", "Penicillin, Shellfish", "Diabetes Type 2, Hypertension", "Metformin 500mg, Lisinopril 10mg"),
    ("Sarah Johnson", "sarah.johnson@email.com", "+1-555-0201", "456 Oak Ave, Los Angeles, CA", "1990-07-22", "Female", "Latex", "Asthma, Seasonal Allergies", "Albuterol inhaler, Loratadine 10mg")
]

cursor.executemany("""
INSERT INTO patients (name, email, phone, address, dob, gender, allergies, conditions, medications)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
""", patients)

conn.commit()
conn.close()
print("✅ Sample data inserted successfully!")
