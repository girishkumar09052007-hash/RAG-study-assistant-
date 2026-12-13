# Complete Setup Guide

## Prerequisites

- Windows 10/11
- Python 3.8 or higher
- Internet connection (for downloading dependencies and API calls)
- 2GB free disk space

## Step-by-Step Installation

### Option 1: Automated Setup (Recommended)

1. **Open PowerShell in project directory**
   ```powershell
   cd "d:\community project svit\pro"
   ```

2. **Run setup script**
   ```powershell
   .\setup.bat
   ```

3. **Configure API key**
   - Edit `.env` file (created from `.env.example`)
   - Add your Groq API key: `GROQ_API_KEY=your_key_here`

4. **Start the application**
   ```powershell
   .\start.bat
   ```

### Option 2: Manual Setup

1. **Create virtual environment**
   ```powershell
   python -m venv venv
   ```

2. **Activate virtual environment**
   ```powershell
   .\venv\Scripts\activate
   ```

3. **Install dependencies**
   ```powershell
   pip install -r requirements.txt
   ```

4. **Configure environment**
   ```powershell
   copy .env.example .env
   # Edit .env and add your API key
   ```

5. **Run the application**
   ```powershell
   python app.py
   ```

## Getting API Keys

### Groq API (Free - Recommended)

1. Visit: https://console.groq.com/
2. Sign up for free account
3. Navigate to API Keys section
4. Create new API key
5. Copy key to `.env` file

**Models available:**
- `mixtral-8x7b-32768` (default, best for complex questions)
- `llama2-70b-4096` (fast, good for simple queries)
- `gemma-7b-it` (lightweight)

### OpenAI API (Paid - Alternative)

1. Visit: https://platform.openai.com/
2. Sign up and add payment method
3. Create API key
4. Update `.env`:
   ```
   OPENAI_API_KEY=your_key_here
   ```
5. Update `rag_engine.py` to use OpenAI instead of Groq

## Testing the Installation

### 1. Run Component Tests

```powershell
python test_basic.py
```

This tests:
- PDF processor initialization
- Vector store operations
- RAG pipeline integration

### 2. Access Web Interface

1. Open browser
2. Go to: http://localhost:5000
3. You should see the RAG Study Assistant interface

### 3. Test with Sample PDF

1. Upload any educational PDF (syllabus, textbook chapter, etc.)
2. Wait for processing (progress shown on screen)
3. Ask a question related to the content
4. Verify you get an accurate answer with source citations

## Project Structure Verification

After setup, your directory should look like:

```
pro/
├── venv/                     # Virtual environment (created)
├── uploads/                  # PDF storage (auto-created)
├── vector_db/                # ChromaDB data (auto-created)
├── templates/
│   └── index.html
├── app.py
├── rag_engine.py
├── pdf_processor.py
├── vector_store.py
├── requirements.txt
├── .env                      # Your configuration
├── .env.example
├── .gitignore
├── setup.bat
├── start.bat
├── test_basic.py
├── README.md
└── SETUP_GUIDE.md
```

## Common Issues and Solutions

### Issue: "pip not recognized"

**Solution:** Add Python to PATH or use full path:
```powershell
C:\Users\YourName\AppData\Local\Programs\Python\Python311\python.exe -m pip install -r requirements.txt
```

### Issue: "GROQ_API_KEY not found"

**Solution:** 
1. Verify `.env` file exists in project root
2. Check the key is formatted correctly: `GROQ_API_KEY=gsk_...`
3. No quotes needed around the key

### Issue: ChromaDB errors

**Solution:**
```powershell
Remove-Item -Recurse -Force vector_db
```
Then restart the app - database will be recreated

### Issue: Port 5000 already in use

**Solution:** Edit `app.py`, change last line:
```python
app.run(debug=True, host='0.0.0.0', port=5001)
```

### Issue: Slow embeddings generation

**Solution:** 
- First run downloads the embedding model (~100MB)
- Subsequent runs will be much faster
- Consider using smaller `CHUNK_SIZE` in `.env`

### Issue: "No module named 'langchain'"

**Solution:**
```powershell
.\venv\Scripts\activate
pip install -r requirements.txt --force-reinstall
```

## Performance Optimization

### For Faster Processing

1. **Reduce chunk size** (`.env`):
   ```
   CHUNK_SIZE=500
   CHUNK_OVERLAP=50
   ```

2. **Use lighter embedding model** (`.env`):
   ```
   EMBEDDING_MODEL=sentence-transformers/paraphrase-MiniLM-L3-v2
   ```

3. **Use faster LLM** (`.env`):
   ```
   LLM_MODEL=llama2-70b-4096
   ```

### For Better Accuracy

1. **Increase context retrieval** in queries:
   - Frontend: Modify API call `top_k=5`
   - Backend: Default is 3 chunks

2. **Larger chunks** (`.env`):
   ```
   CHUNK_SIZE=1500
   CHUNK_OVERLAP=300
   ```

## Usage Tips

### Best Practices

1. **PDF Quality:** Use text-based PDFs, not scanned images
2. **File Size:** Keep individual PDFs under 50MB
3. **Question Format:** Be specific in your questions
4. **Context:** Upload all relevant syllabus materials together

### Example Questions

Good questions:
- "What is Retrieval-Augmented Generation?"
- "Explain the concept of vector embeddings"
- "What are the prerequisites for this course?"

Poor questions:
- "Tell me everything" (too broad)
- "What's the weather?" (not in syllabus)
- Random gibberish

## Next Steps

1. ✅ Complete setup
2. ✅ Test with sample PDFs
3. 📚 Upload your actual syllabus documents
4. 🎓 Start asking questions!
5. 📊 Monitor the statistics dashboard
6. 🎨 Customize the interface (optional)

## Support

For issues specific to:
- **Python/Pip:** Check Python installation
- **API Keys:** Verify at provider website
- **Code bugs:** Check error messages in terminal
- **Performance:** Try optimization tips above

## Development Mode

To run in development mode with auto-reload:

```powershell
$env:FLASK_ENV="development"
python app.py
```

## Production Deployment

For production use (beyond academic project):

1. Set `debug=False` in `app.py`
2. Use production WSGI server (gunicorn/waitress)
3. Add authentication
4. Use environment variables for sensitive config
5. Implement rate limiting
6. Add logging and monitoring

---

**Ready to start? Run `.\setup.bat` now!** 🚀
