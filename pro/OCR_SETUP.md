# OCR Setup Guide for Scanned PDFs

Your RAG Study Assistant now supports **OCR (Optical Character Recognition)** to extract text from scanned PDFs!

## 🚀 Quick Setup

### Step 1: Install Python Dependencies
```bash
pip install pdf2image pytesseract pillow
```

### Step 2: Install Tesseract OCR Engine

#### For Windows:
1. **Download Tesseract installer:**
   - Go to: https://github.com/UB-Mannheim/tesseract/wiki
   - Download: `tesseract-ocr-w64-setup-5.3.3.20231005.exe` (or latest version)

2. **Install Tesseract:**
   - Run the installer
   - **Important:** During installation, note the installation path (usually `C:\Program Files\Tesseract-OCR`)
   - Make sure to install the **English language pack** (selected by default)

3. **Add Tesseract to PATH:**
   - Open System Environment Variables
   - Edit the `Path` variable
   - Add: `C:\Program Files\Tesseract-OCR`
   - Click OK and restart your terminal

4. **Verify Installation:**
   ```bash
   tesseract --version
   ```
   You should see version information.

### Step 3: Install Poppler (for PDF to Image conversion)

1. **Download Poppler for Windows:**
   - Go to: https://github.com/oschwartz10612/poppler-windows/releases/
   - Download: Latest release (e.g., `Release-24.02.0-0.zip`)

2. **Extract and Setup:**
   - Extract the ZIP file to a permanent location (e.g., `C:\Program Files\poppler`)
   - Add the `bin` folder to PATH: `C:\Program Files\poppler\Library\bin`

3. **Verify Installation:**
   ```bash
   pdfinfo -v
   ```
   You should see version information.

### Step 4: Restart Your Server
```bash
.\start.bat
```

## ✅ Testing OCR

After setup, upload a scanned PDF and the system will:
1. First try regular text extraction
2. If that fails (0 pages extracted), automatically use OCR
3. Display progress in the console: `🔍 Attempting OCR extraction...`

## 📝 Notes

- **OCR is slower** than regular text extraction (a few seconds per page)
- **Quality matters**: Clear, high-contrast scans work best
- **Language**: Currently configured for English. For other languages, install additional Tesseract language packs
- **DPI**: OCR uses 300 DPI for best quality

## 🔧 Troubleshooting

### "pytesseract.pytesseract.TesseractNotFoundError"
- Tesseract not installed or not in PATH
- Solution: Follow Step 2 above

### "Unable to get page count"
- Poppler not installed or not in PATH
- Solution: Follow Step 3 above

### Still getting "0 pages extracted"
- Check if PDF is corrupted or password-protected
- Try opening the PDF in a viewer first
- Ensure the PDF actually contains visible content

## 🎓 For Your Mini Project

This OCR feature makes your RAG Study Assistant much more powerful because it can handle:
- ✅ Scanned textbooks
- ✅ Photographed notes
- ✅ Image-based PDFs
- ✅ Old documents without text layer

Perfect for academic submissions where you need to demonstrate real-world document processing! 🎉
