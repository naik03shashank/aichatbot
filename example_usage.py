"""
Example script showing how to use the Medical Appointment Bot programmatically
"""
import os
from appointment_rag_bot import MedicalAppointmentBot

def main():
    # Get API key
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("❌ Error: GOOGLE_API_KEY environment variable not set.")
        return
    
    # Initialize bot
    bot = MedicalAppointmentBot(api_key)
    
    # Example 1: Book appointment for patient ID 1
    print("=" * 60)
    print("Example 1: Booking appointment for patient ID 1")
    print("=" * 60)
    
    result = bot.book_appointment(
        patient_id=1,
        patient_problem="I've been experiencing severe headaches and dizziness for the past week",
        preferred_date=None  # Will use next available date
    )
    
    if result["success"]:
        print("\n✅ Booking successful!")
        print(result["report"])
    else:
        print(f"\n❌ Booking failed: {result['message']}")
    
    # Example 2: Check available doctors for a specialization
    print("\n" + "=" * 60)
    print("Example 2: Checking available Cardiology doctors")
    print("=" * 60)
    
    available_doctors = bot.get_available_doctors("Cardiology")
    print(f"\nFound {len(available_doctors)} available Cardiology doctors:")
    for doctor in available_doctors:
        print(f"  - {doctor['name']} ({doctor['experience']} years experience)")
    
    # Example 3: Get available time slots
    if available_doctors:
        print("\n" + "=" * 60)
        print(f"Example 3: Available time slots for {available_doctors[0]['name']}")
        print("=" * 60)
        
        from datetime import datetime, timedelta
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        slots = bot.get_available_time_slots(available_doctors[0]["id"], tomorrow)
        print(f"\nAvailable slots on {tomorrow}:")
        for slot in slots:
            print(f"  - {slot}")
    
    # Close connection
    bot.conn.close()
    print("\n✅ Examples completed!")

if __name__ == "__main__":
    main()



