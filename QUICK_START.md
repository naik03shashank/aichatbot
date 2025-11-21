# Quick Start Guide - Medical Appointment RAG Bot

Follow these steps to get your RAG bot up and running:

## Step 1: Install Dependencies

Open your terminal/PowerShell and run:

```bash
pip install -r requirements.txt
```

This will install all required packages (LangChain, Google Gemini, FAISS, etc.)

## Step 2: Set Up Your Database

Make sure your database is set up with tables:

```bash
python setup_medical_db.py
```

Then add sample data:

```bash
python insert_data.py
```

## Step 3: Get Your Google Gemini API Key

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy your API key

## Step 4: Set Your API Key (Windows)

**In PowerShell:**
```powershell
$env:GOOGLE_API_KEY="paste-your-api-key-here"
```

**In Command Prompt:**
```cmd
set GOOGLE_API_KEY=paste-your-api-key-here
```

**Note:** This sets it for the current session only. To make it permanent, add it to your system environment variables.

## Step 5: Run the Bot!

```bash
python appointment_rag_bot.py
```

## Example Usage

When you run the bot, it will ask:

1. **Enter your name or patient ID**: Type "John Smith" or "1"
2. **Describe your medical concern**: Example: "I've been having chest pain and shortness of breath"
3. **Preferred date**: Press Enter for next available, or type "2024-12-25" for a specific date

The bot will automatically:
- Analyze your problem
- Find the right doctor
- Book the appointment
- Show you a detailed report

## Testing Without Chat Interface

You can also test programmatically:

```bash
python example_usage.py
```

## Troubleshooting

**"GOOGLE_API_KEY not set" error:**
- Make sure you set the environment variable in the same terminal window
- Restart your terminal if needed

**"No module named 'langchain'" error:**
- Run: `pip install -r requirements.txt` again
- Make sure you're using the correct Python environment

**"No available doctors" error:**
- Make sure you ran `python insert_data.py` to add sample doctors
- Check that doctors have `is_active = 1` in the database

## Next Steps

- Customize `medical_knowledge_base.txt` to add more specializations
- Modify appointment hours in `appointment_rag_bot.py` (currently 9 AM - 5 PM)
- Add more doctors/patients to the database



