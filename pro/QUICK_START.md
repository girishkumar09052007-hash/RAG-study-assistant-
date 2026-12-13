# 🚀 Quick Start Guide - RAG Study Assistant

## For Immediate Testing (No PDF Required!)

### Option 1: Use Sample Data (Fastest!)
1. Start the server: `.\start.bat`
2. Open http://localhost:5000
3. Click **"📚 Load Sample Educational Content"** button
4. Wait 5 seconds for content to load
5. ✅ Ready! Try questions like:
   - "What is Python?"
   - "Explain data structures"
   - "What is machine learning?"
   - Generate quiz on "Python Programming"

**Sample topics included:**
- Python Programming
- Data Structures
- Machine Learning
- Database Management
- Web Development

---

## For PDF Testing

### If you have text-based PDFs:
1. Upload your PDFs directly
2. System extracts text instantly
3. Ask questions!

### If you have scanned PDFs (images):

#### Current Status:
Your PDFs (cobra.pdf, maths.pdf) appear to be **scanned images** without text layer.

#### Solution 1: Convert PDFs to Text-Based
- Use online tools like:
  - SmallPDF (https://smallpdf.com/ocr-pdf)
  - Adobe Acrobat OCR
  - Google Drive (upload PDF, open with Google Docs, download as PDF)
- These add a text layer to scanned PDFs

#### Solution 2: Enable OCR in the System
1. Run: `.\setup_ocr.bat` to install Python packages
2. Install **Tesseract OCR**: https://github.com/UB-Mannheim/tesseract/wiki
3. Install **Poppler**: https://github.com/oschwartz10612/poppler-windows/releases/
4. Add both to Windows PATH
5. Restart server
6. Upload scanned PDFs - they'll be automatically OCR'd!

📖 See **OCR_SETUP.md** for detailed OCR installation guide.

---

## Features Implemented

✅ **Q&A System**
- Upload PDFs or use sample data
- Ask questions in natural language
- Get AI-generated answers with sources
- Relevance scores for each source

✅ **Quiz Generator**
- Specify topic and number of questions (1-20)
- Multiple choice questions with 4 options
- Interactive answering with instant feedback
- Score display at the end

✅ **Question History**
- Automatically saves all questions
- View past Q&A sessions
- Search through history
- Export to text file

✅ **Bookmarks**
- Star important questions
- Filter bookmarked items
- Keep track of key learnings

✅ **Dark Mode**
- Toggle in top-right corner
- Saves preference
- Eye-friendly for night study

✅ **Statistics Dashboard**
- Track uploaded files
- Monitor question count
- View content chunks

---

## Common Issues & Solutions

### "No content found for this topic"
**Problem:** No PDFs uploaded OR scanned PDFs without OCR

**Solution:**
1. Click "📚 Load Sample Educational Content" for instant testing, OR
2. Upload text-based PDFs, OR
3. Enable OCR (see OCR_SETUP.md)

### "Failed to generate quiz" / "Only X questions possible"
**Problem:** Not enough content on the topic

**Solution:**
1. Load sample data first to test quiz feature
2. Upload more PDFs related to the topic
3. Try a broader topic name

### PDF shows "0 pages extracted"
**Problem:** Scanned PDF without text layer

**Solution:**
1. Test with sample data to verify system works
2. Try different PDF (download a text-based one)
3. Enable OCR support (see OCR_SETUP.md)
4. Convert your PDF online first

---

## System Architecture

```
Frontend (HTML/CSS/JS)
    ↓
Flask Backend (Python)
    ↓
RAG Pipeline:
  1. PDF Processor → Extract text
  2. Text Chunker → Split into pieces
  3. Embedding Model → Convert to vectors
  4. Vector Store → Store with numpy
  5. Query → Find similar chunks
  6. LLM (Groq Llama 3.1) → Generate answer
```

---

## For Your Mini Project Demo

**What to show:**

1. **Sample Data Demo** (Safest option!)
   - Load sample content
   - Ask 2-3 questions
   - Generate quiz
   - Show dark mode
   - Show bookmarks

2. **PDF Demo** (If you have text-based PDFs)
   - Upload PDF
   - Show stats update
   - Ask questions
   - Generate quiz

3. **Features Showcase**
   - Question history
   - Bookmarks
   - Quiz scoring
   - Dark mode
   - Export history

**What NOT to show:**
- Scanned PDFs without OCR setup (shows 0 pages extracted)
- Empty database without content
- Complex technical errors

---

## Technical Details (For Report)

- **Backend:** Flask (Python)
- **LLM:** Groq API (Llama-3.1-70B-Versatile)
- **Embeddings:** sentence-transformers/all-MiniLM-L6-v2
- **Vector DB:** In-memory numpy-based store
- **PDF Processing:** pypdf + optional OCR (Tesseract)
- **Frontend:** Vanilla HTML/CSS/JavaScript

**Why this stack:**
- ✅ Free (Groq API, no OpenAI costs)
- ✅ No complex database setup
- ✅ Fast response times
- ✅ Easy deployment
- ✅ Windows compatible

---

## Next Steps

1. **Test with Sample Data First**
   ```bash
   .\start.bat
   # Click "Load Sample Educational Content"
   # Try questions and quiz
   ```

2. **If Sample Works, Try Your PDFs**
   - Convert scanned PDFs online first
   - Or enable OCR (see OCR_SETUP.md)

3. **Polish for Submission**
   - Take screenshots showing features
   - Record demo video
   - Export sample Q&A history
   - Document in report

---

## Support

**Working:** ✅
- Flask server running on port 5000
- Groq API connected (Llama 3.1 model)
- Sample data generator ready
- All frontend features functional

**Needs Setup:** ⚠️
- OCR for scanned PDFs (optional)

**Have Questions?**
- Check OCR_SETUP.md for OCR installation
- Check README.md for general information
- Server logs show detailed processing info

---

🎓 **For Sai Vidya Institute of Technology Mini Project**

Good luck with your submission! The system is fully functional - just click "Load Sample Educational Content" to get started immediately! 🚀
