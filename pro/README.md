# Syllabus-Grounded AI Study Assistant

A complete, functional Retrieval-Augmented Generation (RAG) system designed for engineering students to get accurate, curriculum-specific answers from their syllabus materials.

## Features

### Core Features
- 📚 **PDF Processing**: Upload and process multiple PDF syllabi
- 🔍 **Semantic Search**: Find relevant passages using vector embeddings
- 🤖 **AI-Powered Answers**: Generate accurate answers using LLMs (Groq/OpenAI)
- ✅ **Hallucination Prevention**: Answers grounded only in uploaded materials
- 🎯 **Context-Aware**: Retrieves and cites relevant passages
- 🌐 **Web Interface**: Simple and intuitive UI

### NEW Features (v2.0)
- 🎯 **Quiz Generator**: Auto-generate MCQ quizzes from syllabus content to test your knowledge
- 📚 **Question History**: Automatically save all questions and answers for later review
- ⭐ **Bookmarks**: Star important answers to create your own study guide
- 📤 **Export History**: Download your Q&A history as a text file
- 🌙 **Dark Mode**: Eye-friendly theme for comfortable night studying

## Architecture

```
User Question → Embedding → Vector Search → Retrieve Context → LLM → Answer
                                ↓
                        ChromaDB (Vector Store)
```

## Installation

1. **Clone/Navigate to project**
   ```bash
   cd "d:\community project svit\pro"
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   .\venv\Scripts\activate  # Windows
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment**
   ```bash
   copy .env.example .env
   # Edit .env and add your API keys
   ```

5. **Get API Keys**
   - Groq (Free): https://console.groq.com/
   - OpenAI (Paid): https://platform.openai.com/

## Usage

### 1. Start the Backend Server

```bash
python app.py
```

Server runs on `http://localhost:5000`

### 2. Upload Syllabus PDFs

- Open `http://localhost:5000` in your browser
- Click "Upload PDFs" and select your syllabus documents
- Wait for processing to complete

### 3. Ask Questions

- Enter your question in the text box
- Get AI-generated answers with source citations
- View retrieved context passages
- Bookmark important answers for later

### 4. Generate Quizzes (NEW!)

- Switch to the Quiz tab
- Enter a topic (e.g., "Unit 2", "Vector Embeddings")
- Choose number of questions (5, 10, or 15)
- Take the quiz and get instant feedback with explanations

### 5. Review History (NEW!)

- Click the 📚 button to view question history
- Click any past question to reload it
- Star important questions to bookmark them
- Export your history for offline study

## API Endpoints

### Upload PDFs
```http
POST /api/upload
Content-Type: multipart/form-data

files: [pdf files]
```

### Ask Question
```http
POST /api/query
Content-Type: application/json

{
  "question": "What is RAG?",
  "top_k": 3
}
```

### Generate Quiz (NEW!)
```http
POST /api/generate-quiz
Content-Type: application/json

{
  "topic": "Vector Embeddings",
  "num_questions": 5
}
```

### Get Statistics
```http
GET /api/stats
```

## Configuration

Edit `.env` to customize:

- `EMBEDDING_MODEL`: Sentence transformer model for embeddings
- `LLM_MODEL`: Groq model (mixtral-8x7b-32768, llama2-70b-4096, etc.)
- `CHUNK_SIZE`: Document chunk size (default: 1000)
- `CHUNK_OVERLAP`: Chunk overlap (default: 200)

## Project Structure

```
pro/
├── app.py                 # Flask backend server
├── rag_engine.py         # Core RAG implementation
├── pdf_processor.py      # PDF parsing and chunking
├── vector_store.py       # ChromaDB vector database
├── templates/
│   └── index.html        # Web UI
├── uploads/              # Uploaded PDFs (auto-created)
├── vector_db/            # ChromaDB storage (auto-created)
├── requirements.txt      # Python dependencies
├── .env                  # Environment variables
└── README.md            # This file
```

## Technical Details

### RAG Pipeline

1. **Document Processing**
   - PDFs parsed using PyPDF
   - Text split into chunks with overlap
   - Metadata preserved (page numbers, source)

2. **Embedding Generation**
   - Sentence transformers create dense vectors
   - Stored in ChromaDB for fast similarity search

3. **Retrieval**
   - User question embedded
   - Top-K similar chunks retrieved
   - Relevance scoring applied

4. **Answer Generation**
   - Retrieved context fed to LLM
   - Prompt engineered to prevent hallucination
   - Citations included in response

### Hallucination Prevention

- Explicit instructions to only use provided context
- Prompt asks LLM to admit when answer not in context
- Source citations for transparency
- Retrieval quality scoring

## Troubleshooting

**ChromaDB errors**: Delete `vector_db/` folder and re-upload PDFs

**API rate limits**: Reduce query frequency or upgrade API plan

**Memory issues**: Reduce `CHUNK_SIZE` or process fewer PDFs

**No relevant answers**: Upload more comprehensive syllabi

## Development Team

- Student 1: Bhavan L S (1VA21IS022)
- Student 2: Charan S D (1VA21IS028)
- Student 3: Choudhuryprashanth V M (1VA21IS029)
- Student 4: Girish Kumar S (1VA21IS040)

**Institution**: Sai Vidya Institute of Technology  
**Department**: Computer Science and Engineering  
**Location**: Bangalore, Karnataka

## License

Educational project for academic purposes.
