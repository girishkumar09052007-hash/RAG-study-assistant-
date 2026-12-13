"""
Flask Application
Backend server for the Syllabus-Grounded RAG Study Assistant
"""

import os
import tempfile
from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

from pdf_processor import PDFProcessor
from vector_store import VectorStore
from rag_engine import RAGEngine, DEFAULT_MODEL
from sample_data_generator import add_sample_data_to_rag
from youtube_recommender import YouTubeRecommender

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
)
CORS(app)

UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
VECTOR_DB_DIR = os.path.join(BASE_DIR, "vector_db")
ALLOWED_EXTENSIONS = {"pdf", "txt", "md"}
MAX_OCR_PAGES = int(os.getenv("MAX_OCR_PAGES", 25))

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(VECTOR_DB_DIR, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # 50MB max upload size
app.config["TEMPLATES_AUTO_RELOAD"] = True

print("Initializing RAG components...")
pdf_processor = PDFProcessor(
    chunk_size=int(os.getenv("CHUNK_SIZE", 1000)),
    chunk_overlap=int(os.getenv("CHUNK_OVERLAP", 200)),
    use_ocr=True,
)

vector_store = VectorStore(
    embedding_model=os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"),
    persist_directory=VECTOR_DB_DIR,
)

rag_engine = RAGEngine(
    vector_store=vector_store,
    model_name=os.getenv("LLM_MODEL", DEFAULT_MODEL),
)
youtube_recommender = YouTubeRecommender()

print("✓ All components initialized successfully!")


def allowed_file(filename: str) -> bool:
    """Check if uploaded filename has a supported extension."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.errorhandler(413)
def file_too_large(_error):
    return jsonify({"success": False, "error": "File exceeds the 50 MB upload limit."}), 413


@app.route("/")
def index():
    """Serve the main web application."""
    return render_template("index.html")


@app.route("/api/upload", methods=["POST"])
def upload_files():
    """Upload and index PDF, TXT, or MD syllabus files."""
    try:
        if "files" not in request.files:
            return jsonify({"success": False, "error": "No files provided"}), 400

        files = [f for f in request.files.getlist("files") if f and f.filename]
        if not files:
            return jsonify({"success": False, "error": "No files selected"}), 400

        processed_files = []
        skipped_files = []
        warnings = []
        total_chunks = 0

        for file in files:
            if not allowed_file(file.filename):
                skipped_files.append(f"{file.filename} (unsupported file type)")
                continue

            filename = secure_filename(file.filename)
            if not filename:
                skipped_files.append("Unnamed file")
                continue

            filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            file.save(filepath)

            chunks, info = pdf_processor.process_file(filepath, max_ocr_pages=MAX_OCR_PAGES)
            if chunks:
                added = vector_store.add_documents(chunks, replace_source=True)
                processed_files.append({
                    "filename": filename,
                    "chunks": added,
                    "pages": info.get("total_pages", 1),
                    "text_pages": info.get("text_pages", 0),
                    "ocr_pages": info.get("ocr_pages", 0),
                })
                total_chunks += added

                if (
                    info.get("ocr_pages", 0) >= MAX_OCR_PAGES
                    and info.get("total_pages", 0) > MAX_OCR_PAGES
                ):
                    warnings.append(
                        f"{filename}: scanned PDF had {info['total_pages']} pages; "
                        f"indexed first {MAX_OCR_PAGES} pages via OCR to keep upload responsive."
                    )
            else:
                err_detail = info.get("error") or "No readable text found."
                skipped_files.append(f"{filename} ({err_detail})")

        if not processed_files:
            return jsonify({
                "success": False,
                "error": "Could not extract text from uploaded file(s): " + "; ".join(skipped_files),
                "files": [],
                "skipped_files": skipped_files,
                "total_chunks": 0,
            }), 400

        return jsonify({
            "success": True,
            "message": f"Processed {len(processed_files)} file(s) into {total_chunks} chunks",
            "files": processed_files,
            "skipped_files": skipped_files,
            "warnings": warnings,
            "total_chunks": total_chunks,
        }), 200

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/query", methods=["POST"])
def query():
    """Answer a student question grounded in indexed syllabus materials."""
    try:
        data = request.get_json(silent=True) or {}
        question = str(data.get("question", "")).strip()
        if not question:
            return jsonify({"success": False, "error": "Please enter a question."}), 400

        top_k = max(1, min(10, int(data.get("top_k", 4))))
        source_filter = data.get("source_filter")
        history = data.get("history")
        model_name = data.get("model")

        result = rag_engine.generate_answer(
            question=question,
            top_k=top_k,
            source_filter=source_filter,
            history=history,
            model_name=model_name,
        )

        if not result.get("success", True):
            return jsonify({
                "success": False,
                "error": result.get("error", "Failed to generate answer"),
            }), 502

        youtube_recs = youtube_recommender.get_recommendations(
            question=question,
            max_results=4,
            source_filter=source_filter,
            history=history,
            sources=result.get("sources"),
        )

        return jsonify({
            "success": True,
            "question": question,
            "answer": result["answer"],
            "sources": result["sources"],
            "model": result["model"],
            "youtube": youtube_recs,
        }), 200

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/generate-quiz", methods=["POST"])
def generate_quiz():
    """Generate multiple-choice quiz questions from indexed materials."""
    try:
        data = request.get_json(silent=True) or {}
        topic = str(data.get("topic", "")).strip()
        source_filter = data.get("source_filter")
        if not topic and source_filter and str(source_filter).lower() != "all":
            topic = str(source_filter)

        if not topic:
            return jsonify({"success": False, "error": "Please enter a topic."}), 400

        try:
            num_questions = int(data.get("num_questions", 5))
        except (TypeError, ValueError):
            return jsonify({"success": False, "error": "num_questions must be an integer"}), 400

        if num_questions < 1 or num_questions > 20:
            return jsonify({"success": False, "error": "num_questions must be between 1 and 20"}), 400

        difficulty = str(data.get("difficulty", "medium")).lower()
        model_name = data.get("model")

        result = rag_engine.generate_quiz(
            topic=topic,
            num_questions=num_questions,
            difficulty=difficulty,
            source_filter=source_filter,
            model_name=model_name,
        )
        if result.get("success"):
            result["youtube"] = youtube_recommender.get_recommendations(
                question=topic,
                max_results=4,
                source_filter=source_filter,
            )

        status_code = 200 if result.get("success") else 400
        return jsonify(result), status_code

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/study-aid", methods=["POST"])
def study_aid():
    """Generate revision summary notes or interactive flashcards."""
    try:
        data = request.get_json(silent=True) or {}
        topic = str(data.get("topic", "")).strip()
        mode = str(data.get("mode", "summary")).lower()
        source_filter = data.get("source_filter")
        model_name = data.get("model")

        try:
            count = max(3, min(15, int(data.get("count", 8))))
        except (TypeError, ValueError):
            count = 8

        if mode not in {"summary", "flashcards"}:
            return jsonify({"success": False, "error": "mode must be 'summary' or 'flashcards'"}), 400

        result = rag_engine.generate_study_aid(
            topic=topic,
            mode=mode,
            source_filter=source_filter,
            count=count,
            model_name=model_name,
        )
        if result.get("success"):
            result["youtube"] = youtube_recommender.get_recommendations(
                question=topic or (source_filter if source_filter and source_filter.lower() != "all" else ""),
                max_results=4,
                source_filter=source_filter,
            )
        status_code = 200 if result.get("success") else 400
        return jsonify(result), status_code

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/youtube-recommendations", methods=["GET", "POST"])
def youtube_recommendations():
    """Get YouTube video recommendations for a requested topic or question."""
    try:
        if request.method == "GET":
            topic = str(request.args.get("topic") or request.args.get("q") or "").strip()
            raw_limit = request.args.get("max_results", 4)
            source_filter = request.args.get("source_filter")
        else:
            data = request.get_json(silent=True) or {}
            topic = str(data.get("topic") or data.get("question") or "").strip()
            raw_limit = data.get("max_results", 4)
            source_filter = data.get("source_filter")

        if not topic:
            return jsonify({"success": False, "error": "Please provide a topic."}), 400

        try:
            max_results = max(1, min(8, int(raw_limit)))
        except (TypeError, ValueError):
            max_results = 4

        recs = youtube_recommender.get_recommendations(
            question=topic,
            max_results=max_results,
            source_filter=source_filter,
        )
        return jsonify({"success": True, **recs}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/exam-questions", methods=["POST"])
def exam_questions():
    """Generate 2M/5M/10M university-style exam questions grounded in syllabus materials."""
    try:
        data = request.get_json(silent=True) or {}
        topic = str(data.get("topic", "")).strip()
        marks = str(data.get("marks", "all")).strip().lower()
        source_filter = data.get("source_filter")
        model_name = data.get("model")

        try:
            count_per_tier = max(1, min(5, int(data.get("count_per_tier", 3))))
        except (TypeError, ValueError):
            count_per_tier = 3

        result = rag_engine.generate_exam_questions(
            topic=topic,
            marks=marks,
            count_per_tier=count_per_tier,
            source_filter=source_filter,
            model_name=model_name,
        )
        if result.get("success"):
            yt_topic = topic or (source_filter if source_filter and source_filter.lower() != "all" else "")
            result["youtube"] = youtube_recommender.get_recommendations(
                question=yt_topic,
                max_results=4,
                source_filter=source_filter,
            )

        status_code = 200 if result.get("success") else 400
        return jsonify(result), status_code
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/files/<path:filename>", methods=["GET"])
def serve_uploaded_file(filename: str):
    """Serve an uploaded PDF/TXT/MD file inline so citations can jump to exact pages."""
    safe_name = os.path.basename(filename)
    if not safe_name or not allowed_file(safe_name):
        return jsonify({"success": False, "error": "Invalid or unsupported file."}), 400

    upload_root = os.path.realpath(app.config["UPLOAD_FOLDER"])
    target_path = os.path.realpath(os.path.join(upload_root, safe_name))
    if not target_path.startswith(upload_root + os.sep) or not os.path.isfile(target_path):
        return jsonify({"success": False, "error": f"File '{safe_name}' not found on disk."}), 404

    return send_from_directory(upload_root, safe_name, as_attachment=False)


@app.route("/api/source-preview", methods=["GET"])
def source_preview():
    """Return indexed chunk text for a source and optional page (used for sample/text sources)."""
    source = str(request.args.get("source", "")).strip()
    if not source:
        return jsonify({"success": False, "error": "Missing source parameter."}), 400

    raw_page = request.args.get("page")
    matches = []
    for text, meta in zip(vector_store.documents, vector_store.metadatas):
        if meta.get("source") != source:
            continue
        if raw_page is not None and str(raw_page).strip() != "":
            if str(meta.get("page", "")) != str(raw_page).strip():
                continue
        matches.append({
            "page": meta.get("page", "Unknown"),
            "text": text,
        })

    if not matches and raw_page is not None:
        # Fall back to all chunks of the source if the specific page wasn't matched
        matches = [
            {"page": meta.get("page", "Unknown"), "text": text}
            for text, meta in zip(vector_store.documents, vector_store.metadatas)
            if meta.get("source") == source
        ][:8]

    if not matches:
        return jsonify({"success": False, "error": f"No indexed content found for '{source}'."}), 404

    has_file = os.path.isfile(os.path.join(app.config["UPLOAD_FOLDER"], os.path.basename(source)))
    return jsonify({
        "success": True,
        "source": source,
        "page": raw_page,
        "has_file": has_file,
        "chunks": matches[:10],
    }), 200


@app.route("/api/extract-topics", methods=["POST"])
def extract_topics():
    """Extract structured units and topics from indexed syllabus materials."""
    try:
        data = request.get_json(silent=True) or {}
        result = rag_engine.extract_syllabus_topics(
            source_filter=data.get("source_filter"),
            model_name=data.get("model"),
        )
        status_code = 200 if result.get("success") else 400
        return jsonify(result), status_code
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/analyze-pyq", methods=["POST"])
def analyze_pyq():
    """Analyze a Previous Year Question Paper (file upload or pasted text) against indexed notes."""
    temp_path = None
    try:
        if request.content_type and "multipart/form-data" in request.content_type:
            pyq_text = str(request.form.get("pyq_text", "")).strip()
            source_filter = request.form.get("source_filter")
            model_name = request.form.get("model")
            uploaded = request.files.get("file")

            if uploaded and uploaded.filename:
                safe_name = secure_filename(uploaded.filename)
                if not safe_name or not allowed_file(safe_name):
                    return jsonify({"success": False, "error": "Unsupported PYQ file type. Use PDF, TXT, or MD."}), 400
                suffix = os.path.splitext(safe_name)[1]
                fd, temp_path = tempfile.mkstemp(suffix=suffix)
                os.close(fd)
                uploaded.save(temp_path)
                chunks, info = pdf_processor.process_file(temp_path, max_ocr_pages=MAX_OCR_PAGES)
                extracted = "\n".join(c["text"] for c in chunks)
                if not extracted.strip():
                    err = info.get("error") or "Could not extract readable text from the PYQ file."
                    return jsonify({"success": False, "error": err}), 400
                pyq_text = extracted if not pyq_text else f"{extracted}\n\n{pyq_text}"
        else:
            data = request.get_json(silent=True) or {}
            pyq_text = str(data.get("pyq_text", "")).strip()
            source_filter = data.get("source_filter")
            model_name = data.get("model")

        result = rag_engine.analyze_pyq(
            pyq_text=pyq_text,
            source_filter=source_filter,
            model_name=model_name,
        )
        status_code = 200 if result.get("success") else 400
        return jsonify(result), status_code
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
    finally:
        if temp_path and os.path.isfile(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass


@app.route("/api/evaluate-answer", methods=["POST"])
def evaluate_answer():
    """Grade a student's descriptive answer against the syllabus."""
    try:
        data = request.get_json(silent=True) or {}
        question = str(data.get("question", "")).strip()
        student_answer = str(data.get("student_answer", "")).strip()
        source_filter = data.get("source_filter")
        model_name = data.get("model")
        try:
            marks = max(1, min(20, int(data.get("marks", 5))))
        except (TypeError, ValueError):
            marks = 5

        result = rag_engine.evaluate_descriptive_answer(
            question=question,
            student_answer=student_answer,
            marks=marks,
            source_filter=source_filter,
            model_name=model_name,
        )
        status_code = 200 if result.get("success") else 400
        return jsonify(result), status_code
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/concept-map", methods=["POST"])
def concept_map():
    """Generate a Mermaid.js concept flowchart for a topic."""
    try:
        data = request.get_json(silent=True) or {}
        topic = str(data.get("topic", "")).strip()
        result = rag_engine.generate_concept_map(
            topic=topic,
            source_filter=data.get("source_filter"),
            model_name=data.get("model"),
        )
        status_code = 200 if result.get("success") else 400
        return jsonify(result), status_code
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/viva-coach", methods=["POST"])
def viva_coach():
    """Run one turn of a multi-turn syllabus-grounded Viva / Study Coach session."""
    try:
        data = request.get_json(silent=True) or {}
        topic = str(data.get("topic", "")).strip()
        history = data.get("history")
        student_answer = data.get("student_answer")
        result = rag_engine.viva_coach_step(
            topic=topic,
            source_filter=data.get("source_filter"),
            history=history,
            student_answer=student_answer,
            model_name=data.get("model"),
        )
        status_code = 200 if result.get("success") else 400
        return jsonify(result), status_code
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/documents", methods=["GET"])
def list_documents():
    """List all indexed documents/sources in the vector store."""
    try:
        sources = vector_store.get_sources()
        for src in sources:
            src["has_file"] = os.path.isfile(
                os.path.join(UPLOAD_FOLDER, os.path.basename(str(src.get("source", ""))))
            )
        return jsonify({
            "success": True,
            "documents": sources,
            "total_documents": len(sources),
        }), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/documents/<path:filename>", methods=["DELETE"])
def delete_document(filename: str):
    """Remove a document from the vector store and delete its uploaded file if present."""
    try:
        safe_name = os.path.basename(filename)
        removed_chunks = vector_store.delete_source(safe_name)

        file_path = os.path.join(app.config["UPLOAD_FOLDER"], safe_name)
        file_deleted = False
        if os.path.isfile(file_path):
            os.remove(file_path)
            file_deleted = True

        if removed_chunks == 0 and not file_deleted:
            return jsonify({"success": False, "error": f"Document '{safe_name}' not found"}), 404

        return jsonify({
            "success": True,
            "message": f"Removed '{safe_name}' ({removed_chunks} chunks)",
            "removed_chunks": removed_chunks,
            "file_deleted": file_deleted,
        }), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/stats", methods=["GET"])
def stats():
    """Get system statistics, indexed sources, and active model options."""
    try:
        vs_stats = vector_store.get_stats()
        sources = vector_store.get_sources()
        for src in sources:
            src["has_file"] = os.path.isfile(
                os.path.join(UPLOAD_FOLDER, os.path.basename(str(src.get("source", ""))))
            )

        uploaded_files = []
        if os.path.exists(UPLOAD_FOLDER):
            uploaded_files = sorted(
                f for f in os.listdir(UPLOAD_FOLDER) if allowed_file(f)
            )

        return jsonify({
            "success": True,
            "vector_store": vs_stats,
            "sources": sources,
            "uploaded_files": uploaded_files,
            "total_files": len(sources),
            "model_name": rag_engine.model_name,
            "available_models": rag_engine.get_available_models(),
        }), 200

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/clear", methods=["POST"])
def clear_database():
    """Clear vector database and optionally remove uploaded files."""
    try:
        data = request.get_json(silent=True) or {}
        clear_files = bool(data.get("clear_files", False))

        vector_store.clear_collection()
        removed_files = 0
        if clear_files and os.path.exists(UPLOAD_FOLDER):
            for fname in os.listdir(UPLOAD_FOLDER):
                fpath = os.path.join(UPLOAD_FOLDER, fname)
                if os.path.isfile(fpath):
                    os.remove(fpath)
                    removed_files += 1

        return jsonify({
            "success": True,
            "message": "Knowledge base cleared successfully",
            "removed_files": removed_files,
        }), 200

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/add-sample-data", methods=["POST"])
def add_sample_data():
    """Add sample educational content for testing."""
    try:
        chunk_count = add_sample_data_to_rag(rag_engine)

        return jsonify({
            "success": True,
            "message": "Sample educational content added successfully",
            "chunks_added": chunk_count,
            "topics": [
                "Python Programming",
                "Data Structures",
                "Machine Learning",
                "Database Management",
                "Web Development",
            ],
        }), 200

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "model": rag_engine.model_name,
        "total_chunks": len(vector_store.documents),
        "components": {
            "pdf_processor": "ok",
            "vector_store": "ok",
            "rag_engine": "ok",
        },
    }), 200


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("🚀 RAG Study Assistant Server Starting...")
    print("=" * 60)
    print(f"📂 Upload folder: {UPLOAD_FOLDER}")
    print(f"🗄️  Vector DB: {VECTOR_DB_DIR}")
    print(f"🤖 LLM Model: {rag_engine.model_name}")
    print("🔗 Server: http://localhost:5000")
    print("=" * 60 + "\n")

    debug_mode = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(debug=debug_mode, use_reloader=False, host="0.0.0.0", port=5000)
