import os
import sqlite3
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Tuple
from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits import create_sql_agent
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_community.document_loaders import TextLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.prompts import PromptTemplate
from langchain.chains import RetrievalQA

class MedicalAppointmentBot:
    def __init__(self, api_key: str, db_path: str = "medicaldb.db"):
        """
        Initialize the Medical Appointment RAG Bot
        
        Args:
            api_key: Google Gemini API key
            db_path: Path to SQLite database
        """
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        
        # Initialize LLM
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-1.5-flash",
            temperature=0,
            google_api_key=api_key
        )
        
        # Initialize embeddings
        self.embeddings = GoogleGenerativeAIEmbeddings(
            model="models/embedding-001",
            google_api_key=api_key
        )
        
        # Setup RAG system
        self._setup_rag()
        
        # Setup SQL agent for database queries
        self.db = SQLDatabase.from_uri(f"sqlite:///{db_path}")
        self.sql_agent = create_sql_agent(
            llm=self.llm,
            db=self.db,
            verbose=False
        )
        
        print("Medical Appointment RAG Bot initialized successfully!")
    
    def _setup_rag(self):
        """Setup the RAG (Retrieval-Augmented Generation) system"""
        try:
            print("Setting up RAG system...")
            # Load medical knowledge base
            loader = TextLoader("medical_knowledge_base.txt")
            documents = loader.load()
            
            # Split documents into chunks
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=500,
                chunk_overlap=50
            )
            docs = text_splitter.split_documents(documents)
            
            # Create vector store with timeout handling
            print("Creating embeddings (this may take a moment)...")
            try:
                self.vectorstore = FAISS.from_documents(docs, self.embeddings)
            except Exception as embed_error:
                print(f"Embedding creation failed: {embed_error}")
                print("   Continuing with SQL-only mode...")
                self.qa_chain = None
                return
            
            # Create retrieval chain
            self.qa_chain = RetrievalQA.from_chain_type(
                llm=self.llm,
                chain_type="stuff",
                retriever=self.vectorstore.as_retriever(search_kwargs={"k": 3}),
                return_source_documents=False
            )
            
            print("RAG system loaded with medical knowledge base")
        except Exception as e:
            print(f"Warning: Could not load RAG system: {e}")
            print("   Continuing with SQL-only mode...")
            self.qa_chain = None
    
    def identify_specialization(self, patient_problem: str) -> str:
        """
        Use RAG to identify the appropriate medical specialization for a patient's problem
        
        Args:
            patient_problem: Description of patient's symptoms/issue
            
        Returns:
            Recommended specialization
        """
        if self.qa_chain:
            query = f"Based on the following patient problem, recommend the most appropriate medical specialization: {patient_problem}"
            result = self.qa_chain.invoke({"query": query})
            specialization = result.get("result", "").strip()
            
            # Extract specialization from response (common ones)
            specializations = ["Cardiology", "Neurology", "Dermatology", "Orthopedics", "General Medicine"]
            for spec in specializations:
                if spec.lower() in specialization.lower():
                    return spec
            
            # If no match, try to get from SQL agent
            return self._get_specialization_from_db(patient_problem)
        else:
            return self._get_specialization_from_db(patient_problem)
    
    def _get_specialization_from_db(self, problem: str) -> str:
        """Fallback: Use LLM to determine specialization based on available doctors"""
        query = f"""
        Based on this patient problem: "{problem}"
        Which specialization from our available doctors would be most appropriate?
        Available specializations: Cardiology, Neurology, Dermatology, Orthopedics
        
        Respond with only the specialization name.
        """
        try:
            response = self.sql_agent.invoke({
                "input": f"What specializations do we have? Based on the problem '{problem}', which one is most suitable?"
            })
            result = response.get("output", "").strip()
            
            # Extract specialization
            for spec in ["Cardiology", "Neurology", "Dermatology", "Orthopedics"]:
                if spec.lower() in result.lower():
                    return spec
        except:
            pass
        
        # Default fallback
        return "General Medicine"
    
    def get_available_doctors(self, specialization: str, date: Optional[str] = None) -> List[Dict]:
        """
        Get available doctors for a given specialization
        
        Args:
            specialization: Medical specialization
            date: Optional date to check availability (YYYY-MM-DD format)
            
        Returns:
            List of available doctors
        """
        cursor = self.conn.cursor()
        
        # Get all active doctors with this specialization
        cursor.execute("""
            SELECT id, name, email, phone, specialization, experience
            FROM doctors
            WHERE specialization = ? AND is_active = 1
        """, (specialization,))
        
        doctors = []
        for row in cursor.fetchall():
            doctor_id, name, email, phone, spec, exp = row
            
            # Check if doctor has appointments on the given date
            is_available = True
            if date:
                cursor.execute("""
                    SELECT COUNT(*) FROM appointments
                    WHERE doctor_id = ? AND appointment_date = ? AND status != 'Cancelled'
                """, (doctor_id, date))
                appointment_count = cursor.fetchone()[0]
                # Assume max 8 appointments per day (9 AM to 5 PM, hourly)
                is_available = appointment_count < 8
            
            if is_available:
                doctors.append({
                    "id": doctor_id,
                    "name": name,
                    "email": email,
                    "phone": phone,
                    "specialization": spec,
                    "experience": exp
                })
        
        return doctors
    
    def get_available_time_slots(self, doctor_id: int, date: str) -> List[str]:
        """
        Get available time slots for a doctor on a specific date
        
        Args:
            doctor_id: Doctor ID
            date: Appointment date (YYYY-MM-DD format)
            
        Returns:
            List of available time slots (HH:MM format)
        """
        cursor = self.conn.cursor()
        
        # Get booked time slots
        cursor.execute("""
            SELECT appointment_time FROM appointments
            WHERE doctor_id = ? AND appointment_date = ? AND status != 'Cancelled'
        """, (doctor_id, date))
        
        booked_times = {row[0] for row in cursor.fetchall()}
        
        # Generate all possible time slots (9 AM to 5 PM, hourly)
        all_slots = [f"{hour:02d}:00" for hour in range(9, 17)]
        
        # Return available slots
        available = [slot for slot in all_slots if slot not in booked_times]
        return available
    
    def book_appointment(self, patient_id: int, patient_problem: str, 
                        preferred_date: Optional[str] = None) -> Dict:
        """
        Book an appointment for a patient based on their problem
        
        Args:
            patient_id: Patient ID
            patient_problem: Description of patient's problem
            preferred_date: Optional preferred date (YYYY-MM-DD format)
            
        Returns:
            Dictionary with booking details and report
        """
        # Step 1: Identify appropriate specialization
        specialization = self.identify_specialization(patient_problem)
        print(f"\nIdentified specialization: {specialization}")
        
        # Step 2: Get available doctors
        available_doctors = self.get_available_doctors(specialization, preferred_date)
        
        if not available_doctors:
            return {
                "success": False,
                "message": f"No available doctors found for {specialization}",
                "report": None
            }
        
        # Step 3: Select best doctor (highest experience or first available)
        selected_doctor = max(available_doctors, key=lambda x: x["experience"])
        
        # Step 4: Determine appointment date
        if not preferred_date:
            # Default to tomorrow
            appointment_date = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        else:
            appointment_date = preferred_date
        
        # Step 5: Get available time slot
        available_slots = self.get_available_time_slots(selected_doctor["id"], appointment_date)
        
        if not available_slots:
            # Try next day
            next_date = (datetime.strptime(appointment_date, "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d")
            available_slots = self.get_available_time_slots(selected_doctor["id"], next_date)
            if available_slots:
                appointment_date = next_date
            else:
                return {
                    "success": False,
                    "message": f"Doctor {selected_doctor['name']} is fully booked",
                    "report": None
                }
        
        appointment_time = available_slots[0]
        
        # Step 6: Create appointment
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO appointments (doctor_id, patient_id, appointment_date, 
                                    appointment_time, status, department, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            selected_doctor["id"],
            patient_id,
            appointment_date,
            appointment_time,
            "Scheduled",
            specialization,
            f"Patient concern: {patient_problem}"
        ))
        
        appointment_id = cursor.lastrowid
        self.conn.commit()
        
        # Step 7: Generate report
        report = self.generate_booking_report(appointment_id)
        
        return {
            "success": True,
            "appointment_id": appointment_id,
            "doctor": selected_doctor,
            "appointment_date": appointment_date,
            "appointment_time": appointment_time,
            "specialization": specialization,
            "report": report
        }
    
    def generate_booking_report(self, appointment_id: int) -> str:
        """
        Generate a detailed booking report
        
        Args:
            appointment_id: Appointment ID
            
        Returns:
            Formatted report string
        """
        cursor = self.conn.cursor()
        
        # Get appointment details
        cursor.execute("""
            SELECT a.id, a.appointment_date, a.appointment_time, a.status, a.department, a.notes,
                   d.name as doctor_name, d.email as doctor_email, d.phone as doctor_phone,
                   d.specialization, d.experience,
                   p.name as patient_name, p.email as patient_email, p.phone as patient_phone
            FROM appointments a
            JOIN doctors d ON a.doctor_id = d.id
            JOIN patients p ON a.patient_id = p.id
            WHERE a.id = ?
        """, (appointment_id,))
        
        row = cursor.fetchone()
        if not row:
            return "Appointment not found"
        
        (appt_id, appt_date, appt_time, status, dept, notes,
         doc_name, doc_email, doc_phone, doc_spec, doc_exp,
         pat_name, pat_email, pat_phone) = row
        
        # Format report
        report = f"""
╔══════════════════════════════════════════════════════════════╗
║           MEDICAL APPOINTMENT BOOKING REPORT                 ║
╚══════════════════════════════════════════════════════════════╝

📋 APPOINTMENT DETAILS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Appointment ID:     {appt_id}
Date:               {appt_date}
Time:               {appt_time}
Status:             {status}
Department:         {dept}
Notes:              {notes}

👨‍⚕️ DOCTOR INFORMATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Name:               {doc_name}
Specialization:     {doc_spec}
Experience:         {doc_exp} years
Email:              {doc_email}
Phone:              {doc_phone}

👤 PATIENT INFORMATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Name:               {pat_name}
Email:              {pat_email}
Phone:              {pat_phone}

📝 INSTRUCTIONS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Please arrive 15 minutes before your appointment time
• Bring a valid ID and insurance card (if applicable)
• If you need to cancel, please call at least 24 hours in advance
• For emergencies, call 911 or visit the emergency room

═══════════════════════════════════════════════════════════════
        """
        
        return report
    
    def chat_interface(self):
        """Interactive chat interface for the appointment bot"""
        print("\n" + "="*60)
        print("MEDICAL APPOINTMENT BOOKING BOT")
        print("="*60)
        print("\nI can help you book appointments based on your medical concerns.")
        print("Type 'exit' or 'quit' to end the session.\n")
        
        while True:
            try:
                # Get patient name/ID
                patient_input = input("Enter your name or patient ID: ").strip()
                if patient_input.lower() in ["exit", "quit"]:
                    break
                
                # Find patient
                cursor = self.conn.cursor()
                if patient_input.isdigit():
                    cursor.execute("SELECT id, name FROM patients WHERE id = ?", (patient_input,))
                else:
                    cursor.execute("SELECT id, name FROM patients WHERE name LIKE ?", (f"%{patient_input}%",))
                
                patient = cursor.fetchone()
                if not patient:
                    print("ERROR: Patient not found. Please check your name or ID.")
                    continue
                
                patient_id, patient_name = patient
                print(f"\nFound patient: {patient_name} (ID: {patient_id})")
                
                # Get patient problem
                problem = input("\nDescribe your medical concern or symptoms: ").strip()
                if not problem:
                    print("ERROR: Please describe your concern.")
                    continue
                
                # Optional: Get preferred date
                date_input = input("\nPreferred date (YYYY-MM-DD) or press Enter for next available: ").strip()
                preferred_date = date_input if date_input else None
                
                # Book appointment
                print("\nProcessing your request...")
                result = self.book_appointment(patient_id, problem, preferred_date)
                
                if result["success"]:
                    print("\nAppointment booked successfully!")
                    print(result["report"])
                else:
                    print(f"\nERROR: {result['message']}")
                
                # Ask if user wants to continue
                continue_booking = input("\nBook another appointment? (y/n): ").strip().lower()
                if continue_booking != 'y':
                    break
                    
            except KeyboardInterrupt:
                print("\n\nGoodbye!")
                break
            except Exception as e:
                print(f"\nERROR: An error occurred: {e}")
                import traceback
                traceback.print_exc()
        
        self.conn.close()
        print("\nThank you for using the Medical Appointment Booking Bot!")


def main():
    """Main function to run the bot"""
    # Get API key from environment variable
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("ERROR: GOOGLE_API_KEY environment variable not set.")
        print("   Please set it using: export GOOGLE_API_KEY='your-api-key'")
        print("   Or on Windows: set GOOGLE_API_KEY=your-api-key")
        return
    
    # Initialize and run bot
    bot = MedicalAppointmentBot(api_key)
    bot.chat_interface()


if __name__ == "__main__":
    main()

