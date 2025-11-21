# Medical Appointment Booking RAG Bot

An intelligent RAG (Retrieval-Augmented Generation) chatbot that helps patients book medical appointments based on their symptoms and problems. The bot uses AI to match patient concerns with appropriate medical specializations and finds available doctors.

## Features

- 🤖 **AI-Powered Problem Analysis**: Uses RAG to understand patient symptoms and match them to appropriate medical specializations
- 👨‍⚕️ **Smart Doctor Matching**: Automatically finds available doctors based on specialization
- 📅 **Availability Checking**: Checks doctor schedules and finds available time slots
- 📝 **Automated Booking**: Books appointments automatically with the best available doctor
- 📊 **Detailed Reports**: Generates comprehensive booking reports with all appointment details

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Database

First, create the database schema:

```bash
python setup_medical_db.py
```

Then, insert sample data:

```bash
python insert_data.py
```

### 3. Set Up Google Gemini API Key

You need a Google Gemini API key. Get one from [Google AI Studio](https://makersuite.google.com/app/apikey).

**Windows (PowerShell):**
```powershell
$env:GOOGLE_API_KEY="your-api-key-here"
```

**Windows (Command Prompt):**
```cmd
set GOOGLE_API_KEY=your-api-key-here
```

**Linux/Mac:**
```bash
export GOOGLE_API_KEY="your-api-key-here"
```

## Usage

### Run the Appointment Booking Bot

```bash
python appointment_rag_bot.py
```

The bot will:
1. Ask for your name or patient ID
2. Ask you to describe your medical concern
3. Optionally ask for a preferred date
4. Automatically:
   - Analyze your problem using RAG
   - Match it to the right specialization
   - Find available doctors
   - Book an appointment
   - Generate a detailed report

### Example Interaction

```
Enter your name or patient ID: John Smith
✅ Found patient: John Smith (ID: 1)

Describe your medical concern or symptoms: I've been having chest pain and shortness of breath

Preferred date (YYYY-MM-DD) or press Enter for next available: 

🔄 Processing your request...
🔍 Identified specialization: Cardiology

✅ Appointment booked successfully!
[Detailed report displayed]
```

## How It Works

1. **RAG System**: The bot uses a medical knowledge base (`medical_knowledge_base.txt`) with vector embeddings to understand which specialization is appropriate for a patient's symptoms.

2. **Specialization Matching**: When a patient describes their problem, the RAG system searches the knowledge base to recommend the best medical specialization.

3. **Doctor Availability**: The bot queries the database to find:
   - Active doctors in the recommended specialization
   - Their availability on the requested date
   - Available time slots (9 AM - 5 PM, hourly)

4. **Appointment Booking**: Automatically books with the most experienced available doctor and creates a record in the database.

5. **Report Generation**: Creates a detailed report with:
   - Appointment details (date, time, status)
   - Doctor information
   - Patient information
   - Instructions for the appointment

## Database Schema

- **doctors**: Stores doctor information (name, email, phone, specialization, experience)
- **patients**: Stores patient information (name, email, phone, address, medical history)
- **appointments**: Stores appointment records (doctor, patient, date, time, status, notes)

## Files

- `appointment_rag_bot.py`: Main RAG bot with appointment booking functionality
- `medical_knowledge_base.txt`: Knowledge base mapping symptoms to specializations
- `setup_medical_db.py`: Database schema setup
- `insert_data.py`: Sample data insertion
- `rag_chatbot.py`: Basic SQL chatbot (original version)
- `query_example.py`: Example database queries

## Customization

### Adding More Specializations

Edit `medical_knowledge_base.txt` to add more specializations and their associated symptoms/conditions.

### Adjusting Availability

Modify the `get_available_time_slots()` method in `appointment_rag_bot.py` to change:
- Working hours (currently 9 AM - 5 PM)
- Maximum appointments per day (currently 8)
- Time slot intervals (currently hourly)

## Troubleshooting

**Error: GOOGLE_API_KEY not set**
- Make sure you've set the environment variable correctly
- Restart your terminal after setting it

**Error: No available doctors**
- Check that doctors are marked as active (`is_active = 1`) in the database
- Verify that the specialization exists in your database

**RAG system not loading**
- Ensure `medical_knowledge_base.txt` exists in the same directory
- Check that FAISS is installed correctly

## License

This project is for educational purposes.



