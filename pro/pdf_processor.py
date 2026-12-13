"""
PDF Processing Module
Handles PDF/text parsing, text extraction, automatic OCR fallback, and chunking
"""

import os
import re
from typing import List, Dict, Optional, Tuple
from pypdf import PdfReader
from langchain.text_splitter import RecursiveCharacterTextSplitter

try:
    import pymupdf
    HAS_PYMUPDF = True
except ImportError:
    pymupdf = None
    HAS_PYMUPDF = False

try:
    from rapidocr_onnxruntime import RapidOCR
    HAS_RAPIDOCR = True
except ImportError:
    RapidOCR = None
    HAS_RAPIDOCR = False

try:
    from pdf2image import convert_from_path
    import pytesseract
    HAS_TESSERACT = True
except ImportError:
    convert_from_path = None
    pytesseract = None
    HAS_TESSERACT = False


class PDFProcessor:
    """Process PDF and text files for RAG system with built-in OCR support"""

    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        use_ocr: bool = True,
        ocr_dpi: int = 150,
    ):
        """
        Initialize PDF processor.

        Args:
            chunk_size: Maximum size of text chunks
            chunk_overlap: Overlap between consecutive chunks
            use_ocr: Enable OCR for scanned PDF pages
            ocr_dpi: Rendering DPI for OCR on scanned pages
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.use_ocr = use_ocr
        self.ocr_dpi = ocr_dpi
        self._rapid_ocr = None
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""],
        )

    @staticmethod
    def _clean_text(text: str) -> str:
        """Normalize spaces while preserving line and paragraph breaks."""
        if not text:
            return ""
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
        cleaned = "\n".join(lines)
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
        return cleaned.strip()

    def _get_rapid_ocr(self):
        """Lazily initialize RapidOCR engine."""
        if self._rapid_ocr is None and HAS_RAPIDOCR:
            self._rapid_ocr = RapidOCR()
        return self._rapid_ocr

    def _ocr_pymupdf_page(self, page) -> str:
        """Run OCR on a single PyMuPDF page."""
        ocr = self._get_rapid_ocr()
        if ocr is None:
            return ""
        pix = page.get_pixmap(dpi=self.ocr_dpi)
        result, _ = ocr(pix.tobytes("png"))
        if not result:
            return ""
        lines = [item[1].strip() for item in result if len(item) >= 2 and item[1].strip()]
        return self._clean_text("\n".join(lines))

    def extract_text_with_ocr(self, pdf_path: str) -> List[Dict[str, any]]:
        """
        Extract text from a scanned PDF using RapidOCR (via PyMuPDF) or Tesseract fallback.

        Args:
            pdf_path: Path to PDF file

        Returns:
            List of dictionaries with page text and metadata
        """
        source_name = os.path.basename(pdf_path)
        pages_data: List[Dict[str, any]] = []

        if HAS_PYMUPDF and HAS_RAPIDOCR:
            try:
                doc = pymupdf.open(pdf_path)
                for page_num in range(len(doc)):
                    try:
                        text = self._ocr_pymupdf_page(doc[page_num])
                        if text and len(text) > 20:
                            pages_data.append({
                                "text": text,
                                "page": page_num + 1,
                                "source": source_name,
                                "method": "ocr",
                            })
                    except Exception as page_err:
                        print(f"  ✗ OCR Page {page_num + 1}: {page_err}")
                doc.close()
                if pages_data:
                    return pages_data
            except Exception as e:
                print(f"✗ RapidOCR Error: {e}")

        if HAS_TESSERACT:
            try:
                images = convert_from_path(pdf_path, dpi=self.ocr_dpi)
                for page_num, image in enumerate(images):
                    try:
                        text = self._clean_text(pytesseract.image_to_string(image, lang="eng"))
                        if text and len(text) > 20:
                            pages_data.append({
                                "text": text,
                                "page": page_num + 1,
                                "source": source_name,
                                "method": "ocr",
                            })
                    except Exception as page_err:
                        print(f"  ✗ Tesseract Page {page_num + 1}: {page_err}")
            except Exception as e:
                print(f"✗ Tesseract OCR Error: {e}")

        return pages_data

    def extract_text_from_pdf(
        self, pdf_path: str, max_ocr_pages: Optional[int] = None
    ) -> List[Dict[str, any]]:
        """
        Extract text from PDF file with automatic per-page OCR fallback.

        Args:
            pdf_path: Path to PDF file
            max_ocr_pages: Optional cap on OCR pages for huge scanned PDFs

        Returns:
            List of dictionaries with page text and metadata
        """
        pages_data, _ = self.extract_text_from_pdf_with_info(
            pdf_path, max_ocr_pages=max_ocr_pages
        )
        return pages_data

    def extract_text_from_pdf_with_info(
        self, pdf_path: str, max_ocr_pages: Optional[int] = None
    ) -> Tuple[List[Dict[str, any]], Dict[str, any]]:
        """Extract text from PDF and return detailed extraction metadata."""
        source_name = os.path.basename(pdf_path)
        pages_data: List[Dict[str, any]] = []
        info = {
            "source": source_name,
            "total_pages": 0,
            "text_pages": 0,
            "ocr_pages": 0,
            "skipped_pages": 0,
            "ocr_available": (HAS_PYMUPDF and HAS_RAPIDOCR) or HAS_TESSERACT,
            "error": None,
        }

        if HAS_PYMUPDF:
            try:
                doc = pymupdf.open(pdf_path)
                if doc.needs_pass:
                    doc.close()
                    info["error"] = f"{source_name} is password-protected."
                    return [], info

                info["total_pages"] = len(doc)
                print(f"📄 Processing PDF: {source_name} ({len(doc)} pages)")
                ocr_attempted = 0

                for page_num in range(len(doc)):
                    page = doc[page_num]
                    text = self._clean_text(page.get_text("text"))

                    if len(text) > 20:
                        pages_data.append({
                            "text": text,
                            "page": page_num + 1,
                            "source": source_name,
                            "method": "text",
                        })
                        info["text_pages"] += 1
                    elif self.use_ocr and HAS_RAPIDOCR:
                        if max_ocr_pages is not None and ocr_attempted >= max_ocr_pages:
                            info["skipped_pages"] += 1
                            continue
                        ocr_attempted += 1
                        ocr_text = self._ocr_pymupdf_page(page)
                        if len(ocr_text) > 20:
                            pages_data.append({
                                "text": ocr_text,
                                "page": page_num + 1,
                                "source": source_name,
                                "method": "ocr",
                            })
                            info["ocr_pages"] += 1
                        else:
                            info["skipped_pages"] += 1
                    else:
                        info["skipped_pages"] += 1

                doc.close()
                if pages_data:
                    print(
                        f"✓ Extracted {len(pages_data)}/{info['total_pages']} pages "
                        f"(text={info['text_pages']}, ocr={info['ocr_pages']})"
                    )
                    return pages_data, info
            except Exception as e:
                print(f"⚠ PyMuPDF failed for {source_name}, trying pypdf: {e}")

        # Fallback to pypdf (+ optional Tesseract OCR)
        try:
            reader = PdfReader(pdf_path)
            if reader.is_encrypted:
                info["error"] = f"{source_name} is password-protected."
                return [], info

            info["total_pages"] = len(reader.pages)
            print(f"📄 Processing PDF (pypdf): {source_name} ({len(reader.pages)} pages)")

            for page_num, page in enumerate(reader.pages):
                try:
                    text = self._clean_text(page.extract_text() or "")
                    if len(text) > 20:
                        pages_data.append({
                            "text": text,
                            "page": page_num + 1,
                            "source": source_name,
                            "method": "text",
                        })
                        info["text_pages"] += 1
                    else:
                        info["skipped_pages"] += 1
                except Exception as page_err:
                    print(f"  ✗ Page {page_num + 1}: {page_err}")
                    info["skipped_pages"] += 1

            if not pages_data and self.use_ocr:
                ocr_pages = self.extract_text_with_ocr(pdf_path)
                if ocr_pages:
                    pages_data = ocr_pages
                    info["ocr_pages"] = len(ocr_pages)
                    info["skipped_pages"] = max(0, info["total_pages"] - len(ocr_pages))

            if not pages_data and not info["error"]:
                info["error"] = f"No readable text could be extracted from {source_name}."

            return pages_data, info

        except Exception as e:
            info["error"] = f"Failed to read {source_name}: {str(e)}"
            print(f"✗ Error processing {pdf_path}: {e}")
            return [], info

    def extract_text_from_text_file(self, file_path: str) -> Tuple[List[Dict[str, any]], Dict[str, any]]:
        """Extract text from .txt or .md files."""
        source_name = os.path.basename(file_path)
        info = {
            "source": source_name,
            "total_pages": 1,
            "text_pages": 0,
            "ocr_pages": 0,
            "skipped_pages": 0,
            "ocr_available": True,
            "error": None,
        }
        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                text = self._clean_text(f.read())
            if len(text) <= 10:
                info["error"] = f"{source_name} is empty or too short."
                info["skipped_pages"] = 1
                return [], info
            info["text_pages"] = 1
            return [{"text": text, "page": 1, "source": source_name, "method": "text"}], info
        except Exception as e:
            info["error"] = f"Failed to read {source_name}: {str(e)}"
            return [], info

    def chunk_documents(self, pages_data: List[Dict[str, any]]) -> List[Dict[str, any]]:
        """
        Split extracted text into overlapping chunks with metadata.

        Args:
            pages_data: List of page data dictionaries

        Returns:
            List of chunk dictionaries with metadata
        """
        chunks = []

        for page_data in pages_data:
            text = page_data["text"]
            page_num = page_data["page"]
            source = page_data["source"]
            method = page_data.get("method", "text")

            text_chunks = self.text_splitter.split_text(text)

            for idx, chunk in enumerate(text_chunks):
                chunk_text = chunk.strip()
                if not chunk_text:
                    continue
                chunks.append({
                    "text": chunk_text,
                    "metadata": {
                        "source": source,
                        "page": page_num,
                        "chunk_id": f"{source}_p{page_num}_c{idx}",
                        "method": method,
                    },
                })

        return chunks

    def process_file(
        self, file_path: str, max_ocr_pages: Optional[int] = None
    ) -> Tuple[List[Dict[str, any]], Dict[str, any]]:
        """Process a PDF, TXT, or MD file and return chunks plus extraction info."""
        ext = os.path.splitext(file_path)[1].lower()
        if ext == ".pdf":
            pages_data, info = self.extract_text_from_pdf_with_info(
                file_path, max_ocr_pages=max_ocr_pages
            )
        elif ext in {".txt", ".md"}:
            pages_data, info = self.extract_text_from_text_file(file_path)
        else:
            return [], {
                "source": os.path.basename(file_path),
                "total_pages": 0,
                "text_pages": 0,
                "ocr_pages": 0,
                "skipped_pages": 0,
                "error": f"Unsupported file type: {ext}",
            }

        chunks = self.chunk_documents(pages_data)
        info["chunks"] = len(chunks)
        return chunks, info

    def process_pdf(self, pdf_path: str) -> List[Dict[str, any]]:
        """
        Complete pipeline: extract and chunk PDF.

        Args:
            pdf_path: Path to PDF file

        Returns:
            List of processed chunks with metadata
        """
        chunks, _ = self.process_file(pdf_path)
        return chunks

    def process_multiple_pdfs(self, pdf_paths: List[str]) -> List[Dict[str, any]]:
        """
        Process multiple PDF files.

        Args:
            pdf_paths: List of paths to PDF files

        Returns:
            Combined list of all chunks
        """
        all_chunks = []

        for pdf_path in pdf_paths:
            chunks = self.process_pdf(pdf_path)
            all_chunks.extend(chunks)

        print(f"\n✓ Processed {len(pdf_paths)} PDFs into {len(all_chunks)} chunks")
        return all_chunks


if __name__ == "__main__":
    processor = PDFProcessor()
    print("PDF Processor initialized successfully")
