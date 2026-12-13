# 🔧 Troubleshooting Guide

## Error: "localhost refused to connect"

This means the Flask server is not running. Follow these steps:

---

## ✅ Step-by-Step Solution

### Step 1: Check if you have Python installed

Open PowerShell and run:
```powershell
python --version
```

**Expected output:** `Python 3.8.x` or higher

**If you get an error:**
- Download Python from: https://www.python.org/downloads/
- During installation, CHECK "Add Python to PATH"
- Restart PowerShell after installation

---

### Step 2: Navigate to project folder

```powershell
cd "d:\community project svit\pro"
```

---

### Step 3: Check if you've run setup

**First time setup (required):**
```powershell
.\setup.bat
```

This will:
- Create virtual environment
- Install all dependencies
- Create necessary folders

**Wait for it to complete** (takes 2-3 minutes)

---

### Step 4: Configure API Key

**VERY IMPORTANT:** You need a Groq API key to run this.

#### Get Free API Key:
1. Go to: https://console.groq.com/
2. Sign up (free)
3. Click "API Keys" 
4. Click "Create API Key"
5. Copy the key (starts with `gsk_`)

#### Add to .env file:
1. Open file: `d:\community project svit\pro\.env`
2. Find line: `GROQ_API_KEY=your_groq_api_key_here`
3. Replace with: `GROQ_API_KEY=gsk_your_actual_key_here`
4. Save and close

**Example .env file:**
```
GROQ_API_KEY=gsk_1234567890abcdefghijklmnopqrstuvwxyz
OPENAI_API_KEY=your_openai_api_key_here
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
LLM_MODEL=mixtral-8x7b-32768
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
```

---

### Step 5: Start the Server

**Option A: Using batch file (easiest)**
```powershell
.\start.bat
```

**Option B: Manual start**
```powershell
.\venv\Scripts\activate
python app.py
```

---

### Step 6: Look for Success Messages

You should see:
```
Initializing RAG components...
Loading embedding model: sentence-transformers/all-MiniLM-L6-v2
✓ Loaded existing collection: syllabus_docs
✓ RAG Engine initialized with model: mixtral-8x7b-32768
✓ All components initialized successfully!

============================================================
🚀 RAG Study Assistant Server Starting...
============================================================
📂 Upload folder: ./uploads
🗄️  Vector DB: ./vector_db
🤖 LLM Model: mixtral-8x7b-32768
🔗 Server: http://localhost:5000
============================================================

 * Serving Flask app 'app'
 * Debug mode: on
WARNING: This is a development server.
 * Running on all addresses (0.0.0.0)
 * Running on http://127.0.0.1:5000
 * Running on http://192.168.x.x:5000
```

**If you see errors, check Step 7 below**

---

### Step 7: Open Browser

Once server is running, open:
```
http://localhost:5000
```

or

```
http://127.0.0.1:5000
```

---

## 🚨 Common Errors and Fixes

### Error 1: "python is not recognized"

**Problem:** Python not in PATH

**Solution:**
```powershell
# Find where Python is installed
Get-Command python

# If nothing, reinstall Python and check "Add to PATH"
```

---

### Error 2: "GROQ_API_KEY not found"

**Problem:** Missing or incorrect API key in .env

**Solution:**
1. Check `.env` file exists in project root
2. Verify key format: `GROQ_API_KEY=gsk_...` (no quotes, no spaces)
3. Make sure you saved the file

**Check if .env exists:**
```powershell
Get-Content .env
```

---

### Error 3: "No module named 'flask'" or similar

**Problem:** Dependencies not installed

**Solution:**
```powershell
.\venv\Scripts\activate
pip install -r requirements.txt
```

---

### Error 4: "Port 5000 already in use"

**Problem:** Another app is using port 5000

**Solution A: Use different port**

Edit `app.py`, change last line:
```python
app.run(debug=True, host='0.0.0.0', port=5001)
```

Then access: http://localhost:5001

**Solution B: Kill the process**
```powershell
# Find what's using port 5000
netstat -ano | findstr :5000

# Kill it (replace PID with actual number)
taskkill /PID <PID> /F
```

---

### Error 5: First run very slow

**Problem:** Downloading embedding model (~100MB)

**Solution:** Just wait! First run downloads the model. Future runs will be much faster.

You'll see:
```
Downloading sentence-transformers/all-MiniLM-L6-v2...
```

This is normal and only happens once.

---

### Error 6: "Access Denied" or Permission Error

**Problem:** Antivirus or permissions

**Solution:**
```powershell
# Run PowerShell as Administrator
# Right-click PowerShell -> Run as Administrator

# Then navigate and try again
cd "d:\community project svit\pro"
.\start.bat
```

---

### Error 7: Virtual environment not activating

**Problem:** Execution policy restriction

**Solution:**
```powershell
# Check current policy
Get-ExecutionPolicy

# If it says "Restricted", change it:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Try again
.\start.bat
```

---

## 🔍 Diagnostic Checklist

Run these commands to diagnose:

```powershell
# 1. Check Python
python --version

# 2. Check if in correct folder
Get-Location

# 3. Check if venv exists
Test-Path .\venv

# 4. Check if .env exists
Test-Path .env

# 5. Check if requirements.txt exists
Test-Path requirements.txt

# 6. Try to activate venv
.\venv\Scripts\activate

# 7. Check installed packages
pip list | Select-String "flask|langchain|chromadb"
```

---

## 📋 Complete Fresh Start

If nothing works, start completely fresh:

```powershell
# 1. Navigate to project
cd "d:\community project svit\pro"

# 2. Remove old virtual environment
Remove-Item -Recurse -Force venv -ErrorAction SilentlyContinue

# 3. Remove old databases
Remove-Item -Recurse -Force vector_db -ErrorAction SilentlyContinue

# 4. Run setup again
.\setup.bat

# 5. Configure .env with your API key
# Edit .env file manually

# 6. Start server
.\start.bat
```

---

## ✅ Success Indicators

You'll know it's working when:

1. ✅ PowerShell shows "Running on http://127.0.0.1:5000"
2. ✅ Browser shows the RAG Study Assistant interface
3. ✅ You can see "Upload PDFs" section
4. ✅ Dark mode toggle appears in top-right
5. ✅ No error messages in PowerShell

---

## 🎥 Visual Indicators

### Server Running Correctly:
```
PowerShell window shows:
 * Running on http://127.0.0.1:5000
 * Press CTRL+C to quit
 * Restarting with stat
```

### Server NOT Running:
```
Error messages appear
OR
Nothing happens after running start.bat
OR
Window closes immediately
```

---

## 💡 Pro Tips

1. **Keep PowerShell open** - Don't close it while using the app
2. **Check for typos** - In .env file, especially the API key
3. **Use correct folder** - Must be in `d:\community project svit\pro`
4. **Wait for first run** - Takes longer due to model download
5. **Check internet** - Needed for Groq API calls

---

## 🆘 Still Not Working?

### Check these files exist:

```powershell
Get-ChildItem | Select-Object Name
```

You should see:
- app.py
- rag_engine.py
- pdf_processor.py
- vector_store.py
- requirements.txt
- setup.bat
- start.bat
- .env.example
- .env (you need to create this!)
- templates/ (folder)

### Manual step-by-step:

```powershell
# 1. Create virtual environment
python -m venv venv

# 2. Activate it
.\venv\Scripts\activate

# 3. Upgrade pip
python -m pip install --upgrade pip

# 4. Install dependencies
pip install -r requirements.txt

# 5. Create .env from example
Copy-Item .env.example .env

# 6. Edit .env and add your GROQ_API_KEY

# 7. Run app
python app.py
```

---

## 📞 Quick Reference

| Issue | Command |
|-------|---------|
| Check Python | `python --version` |
| Navigate to folder | `cd "d:\community project svit\pro"` |
| Run setup | `.\setup.bat` |
| Start server | `.\start.bat` |
| Activate venv | `.\venv\Scripts\activate` |
| Check .env | `Get-Content .env` |
| Kill port 5000 | `netstat -ano | findstr :5000` |

---

## 🎯 Most Common Issue

**90% of problems are:**

1. ❌ GROQ_API_KEY not configured
2. ❌ Not running setup.bat first
3. ❌ Running from wrong folder
4. ❌ Virtual environment not activated

**Make sure you:**
1. ✅ Ran `.\setup.bat`
2. ✅ Created `.env` file with real API key
3. ✅ Are in the correct folder
4. ✅ See "Running on http://127.0.0.1:5000"

---

## 🚀 Expected Full Process

```powershell
# Terminal 1 - Setup (one time only)
cd "d:\community project svit\pro"
.\setup.bat
# Wait for completion...

# Edit .env file with your API key
notepad .env
# Add: GROQ_API_KEY=gsk_your_actual_key

# Start server
.\start.bat
# Wait for "Running on http://127.0.0.1:5000"

# Browser
# Open: http://localhost:5000
# Should see the interface!
```

---

If you've tried everything and still stuck, share:
1. The exact error message in PowerShell
2. Output of: `python --version`
3. Output of: `Get-Location`
4. Screenshot of the error

