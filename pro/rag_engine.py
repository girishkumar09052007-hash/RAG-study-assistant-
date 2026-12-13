"""
RAG Engine Module
Core Retrieval-Augmented Generation, Quiz Generation, and Study Aid implementation
"""

import json
import os
import re
from typing import List, Dict, Optional
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

DEFAULT_MODEL = "openai/gpt-oss-120b"
RECOMMENDED_MODELS = [
    {"id": "openai/gpt-oss-120b", "label": "GPT-OSS 120B (Balanced)"},
    {"id": "openai/gpt-oss-20b", "label": "GPT-OSS 20B (Fast)"},
    {"id": "qwen/qwen3.8-27b", "label": "Qwen 3.8 27B (Reasoning)"},
]
DECOMMISSIONED_MODELS = {
    "llama-3.1-70b-versatile",
    "llama3-70b-8192",
    "llama3-8b-8192",
    "mixtral-8x7b-32768",
    "gemma2-9b-it",
}


class RAGEngine:
    """Retrieval-Augmented Generation Engine"""

    def __init__(
        self,
        vector_store,
        model_name: str = DEFAULT_MODEL,
        temperature: float = 0.1,
    ):
        """
        Initialize RAG engine.

        Args:
            vector_store: Initialized VectorStore instance
            model_name: Groq model name
            temperature: LLM temperature (0-1)
        """
        self.vector_store = vector_store
        if not model_name or model_name in DECOMMISSIONED_MODELS:
            if model_name in DECOMMISSIONED_MODELS:
                print(
                    f"⚠ Model '{model_name}' is decommissioned on Groq; "
                    f"switching to '{DEFAULT_MODEL}'."
                )
            model_name = DEFAULT_MODEL

        self.model_name = model_name
        self.temperature = temperature

        groq_api_key = os.getenv("GROQ_API_KEY")
        if not groq_api_key or groq_api_key == "your_groq_api_key_here":
            raise ValueError("Valid GROQ_API_KEY not found in environment variables")

        self.client = Groq(api_key=groq_api_key)

        self.system_prompt = """You are a helpful study assistant that answers questions based ONLY on the provided syllabus materials.

IMPORTANT INSTRUCTIONS:
1. Answer the question using ONLY the information from the Context below.
2. If the answer is not in the Context, clearly state: "I cannot find this information in the uploaded syllabus materials."
3. Do not use external knowledge or invent facts not supported by the Context.
4. Cite the source document and page number inline (e.g., [Source: notes.pdf, p. 3]) when possible.
5. Structure your answer clearly with concise paragraphs, bullet points, or code blocks when helpful.
6. If the context only partially answers the question, explain what is covered and what is missing."""

        print(f"✓ RAG Engine initialized with model: {self.model_name}")

    def get_available_models(self) -> List[Dict[str, str]]:
        """Return selectable chat models, ensuring active model is included."""
        models = list(RECOMMENDED_MODELS)
        if not any(m["id"] == self.model_name for m in models):
            models.insert(0, {"id": self.model_name, "label": self.model_name})
        return models

    def _resolve_model(self, model_name: Optional[str] = None) -> str:
        chosen = (model_name or self.model_name or DEFAULT_MODEL).strip()
        if chosen in DECOMMISSIONED_MODELS:
            return DEFAULT_MODEL
        return chosen

    def _chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        model_name: Optional[str] = None,
    ) -> tuple[str, str]:
        """Call Groq chat completions with automatic fallback if a model was decommissioned."""
        active_model = self._resolve_model(model_name)
        try:
            completion = self.client.chat.completions.create(
                messages=messages,
                model=active_model,
                temperature=temperature,
            )
            return completion.choices[0].message.content or "", active_model
        except Exception as e:
            err_msg = str(e).lower()
            if (
                ("model_decommissioned" in err_msg or "does not exist" in err_msg)
                and active_model != DEFAULT_MODEL
            ):
                print(f"⚠ Model '{active_model}' unavailable, falling back to '{DEFAULT_MODEL}'")
                completion = self.client.chat.completions.create(
                    messages=messages,
                    model=DEFAULT_MODEL,
                    temperature=temperature,
                )
                return completion.choices[0].message.content or "", DEFAULT_MODEL
            raise

    def retrieve_context(
        self,
        query: str,
        top_k: int = 3,
        source_filter: Optional[str] = None,
    ) -> List[Dict[str, any]]:
        """Retrieve relevant context chunks for a query."""
        return self.vector_store.search(query, top_k=top_k, source_filter=source_filter)

    def format_context(self, retrieved_docs: List[Dict[str, any]]) -> str:
        """Format retrieved documents into a context string for the LLM."""
        if not retrieved_docs:
            return "No relevant information found in syllabus materials."

        context_parts = []
        for i, doc in enumerate(retrieved_docs, 1):
            source = doc["metadata"].get("source", "Unknown")
            page = doc["metadata"].get("page", "Unknown")
            text = doc["text"]
            relevance = float(doc.get("relevance_score", 0.0))

            context_parts.append(
                f"[Source {i}: {source}, Page {page}, Relevance: {relevance:.2f}]\n{text}\n"
            )

        return "\n".join(context_parts)

    @staticmethod
    def _extract_sources(retrieved_docs: List[Dict[str, any]]) -> List[Dict[str, any]]:
        sources = []
        for doc in retrieved_docs:
            snippet = doc["text"][:220] + "..." if len(doc["text"]) > 220 else doc["text"]
            sources.append({
                "source": doc["metadata"].get("source", "Unknown"),
                "page": doc["metadata"].get("page", "Unknown"),
                "relevance_score": float(doc.get("relevance_score", 0.0)),
                "snippet": snippet,
            })
        return sources

    def generate_answer(
        self,
        question: str,
        top_k: int = 4,
        source_filter: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
        model_name: Optional[str] = None,
    ) -> Dict[str, any]:
        """
        Generate a grounded answer using the RAG pipeline.

        Args:
            question: Student question
            top_k: Number of chunks to retrieve
            source_filter: Optional source document name to filter retrieval
            history: Optional recent conversation turns [{"role": "user"|"assistant", "content": "..."}]
            model_name: Optional model override
        """
        if not question or not question.strip():
            return {
                "success": False,
                "error": "Please enter a valid question.",
                "answer": "",
                "sources": [],
                "context": [],
                "model": self._resolve_model(model_name),
            }

        question = question.strip()
        retrieved_docs = self.retrieve_context(question, top_k=top_k, source_filter=source_filter)

        if not retrieved_docs:
            scope_note = (
                f" in '{source_filter}'"
                if source_filter and source_filter.lower() != "all"
                else ""
            )
            return {
                "success": True,
                "answer": (
                    f"No indexed syllabus materials were found{scope_note}. "
                    "Please upload a PDF or load the sample educational content first."
                ),
                "sources": [],
                "context": [],
                "model": self._resolve_model(model_name),
            }

        context = self.format_context(retrieved_docs)
        user_prompt = (
            f"Context from Syllabus Materials:\n{context}\n\n"
            f"Student Question: {question}\n\n"
            "Answer (based only on the context above):"
        )

        messages: List[Dict[str, str]] = [{"role": "system", "content": self.system_prompt}]
        if history:
            for turn in history[-4:]:
                role = turn.get("role")
                content = str(turn.get("content", "")).strip()
                if role in {"user", "assistant"} and content:
                    messages.append({"role": role, "content": content[:1200]})
        messages.append({"role": "user", "content": user_prompt})

        try:
            response_text, active_model = self._chat_completion(
                messages=messages,
                temperature=self.temperature,
                model_name=model_name,
            )
        except Exception as e:
            return {
                "success": False,
                "error": f"LLM request failed: {str(e)}",
                "answer": f"Error generating answer: {str(e)}",
                "sources": [],
                "context": [],
                "model": self._resolve_model(model_name),
            }

        return {
            "success": True,
            "answer": response_text.strip(),
            "sources": self._extract_sources(retrieved_docs),
            "context": retrieved_docs,
            "model": active_model,
        }

    def batch_query(self, questions: List[str], top_k: int = 3) -> List[Dict[str, any]]:
        """Answer multiple questions sequentially."""
        return [self.generate_answer(q, top_k=top_k) for q in questions]

    @staticmethod
    def _extract_json_object(raw_text: str) -> Optional[dict]:
        """Extract JSON object from raw LLM response (handling markdown code fences)."""
        cleaned = raw_text.strip()
        fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
        if fence_match:
            cleaned = fence_match.group(1)
        else:
            start = cleaned.find("{")
            end = cleaned.rfind("}")
            if start != -1 and end != -1 and end > start:
                cleaned = cleaned[start : end + 1]
        try:
            return json.loads(cleaned)
        except Exception:
            return None

    def generate_quiz(
        self,
        topic: str,
        num_questions: int = 5,
        difficulty: str = "medium",
        source_filter: Optional[str] = None,
        model_name: Optional[str] = None,
    ) -> Dict[str, any]:
        """
        Generate multiple-choice quiz questions grounded in syllabus materials.
        """
        if not topic or not topic.strip():
            return {
                "success": False,
                "error": "Please enter a topic for the quiz.",
                "questions": [],
            }

        topic = topic.strip()
        difficulty = difficulty if difficulty in {"easy", "medium", "hard"} else "medium"
        top_k = max(5, min(10, num_questions + 2))

        retrieved_docs = self.retrieve_context(topic, top_k=top_k, source_filter=source_filter)
        if not retrieved_docs and source_filter and source_filter.lower() != "all":
            retrieved_docs = self.vector_store.get_source_chunks(source_filter, limit=top_k)

        if not retrieved_docs:
            return {
                "success": False,
                "error": "No content found for this topic. Please upload relevant materials first.",
                "questions": [],
            }

        context = self.format_context(retrieved_docs)

        quiz_prompt = f"""Based ONLY on the educational content below, generate {num_questions} {difficulty}-difficulty multiple-choice questions about "{topic}".

Rules:
- Every question must be strictly answerable from the provided content.
- Each question must have exactly 4 options labeled A, B, C, D.
- Only ONE option is correct.
- Include a concise explanation citing why the correct answer is right.
- Return ONLY valid JSON in this exact schema (no extra prose):
{{
  "questions": [
    {{
      "question": "Question text here?",
      "options": {{
        "A": "Option A",
        "B": "Option B",
        "C": "Option C",
        "D": "Option D"
      }},
      "correct": "A",
      "explanation": "Brief explanation based on the context."
    }}
  ]
}}

Content:
{context}"""

        try:
            response_text, active_model = self._chat_completion(
                messages=[
                    {
                        "role": "system",
                        "content": "You are an educational quiz generator. Return valid JSON only, grounded strictly in the provided context.",
                    },
                    {"role": "user", "content": quiz_prompt},
                ],
                temperature=0.3,
                model_name=model_name,
            )

            questions = self._parse_quiz_json(response_text, num_questions)
            if not questions:
                questions = self._parse_quiz_response(response_text, num_questions)

            if not questions:
                return {
                    "success": False,
                    "error": "Could not parse generated quiz questions. Please try again.",
                    "questions": [],
                }

            return {
                "success": True,
                "topic": topic,
                "difficulty": difficulty,
                "questions": questions,
                "total": len(questions),
                "model": active_model,
                "sources": self._extract_sources(retrieved_docs[:4]),
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to generate quiz: {str(e)}",
                "questions": [],
            }

    def _parse_quiz_json(self, response: str, expected_count: int) -> List[Dict[str, any]]:
        """Parse JSON quiz payload into normalized question dictionaries."""
        payload = self._extract_json_object(response)
        if not payload or not isinstance(payload.get("questions"), list):
            return []

        valid_questions = []
        for raw_q in payload["questions"]:
            if not isinstance(raw_q, dict):
                continue
            q_text = str(raw_q.get("question", "")).strip()
            raw_opts = raw_q.get("options", {})
            if not q_text or not isinstance(raw_opts, dict):
                continue

            options = {}
            for letter in ["A", "B", "C", "D"]:
                val = raw_opts.get(letter) or raw_opts.get(letter.lower())
                if val is not None and str(val).strip():
                    options[letter] = str(val).strip()

            correct = str(raw_q.get("correct", "")).strip().upper()
            if correct and correct[0] in {"A", "B", "C", "D"}:
                correct = correct[0]
            else:
                continue

            if len(options) == 4:
                valid_questions.append({
                    "id": len(valid_questions) + 1,
                    "question": q_text,
                    "options": options,
                    "correct": correct,
                    "explanation": str(raw_q.get("explanation", "")).strip()
                    or "Based on the uploaded syllabus material.",
                })

        return valid_questions[:expected_count]

    def _parse_quiz_response(self, response: str, expected_count: int) -> List[Dict[str, any]]:
        """Fallback parser for plain-text / markdown formatted quiz responses."""
        questions = []
        lines = response.strip().split("\n")

        current_q: Dict[str, any] = {}
        question_num = 0

        for raw_line in lines:
            line = re.sub(r"\*\*", "", raw_line).strip()
            if not line:
                continue

            q_match = re.match(r"^(?:Q\s*\d+|\d+)[\.\):]\s*(.+)$", line, re.IGNORECASE)
            opt_match = re.match(r"^([A-D])[\)\.\:]\s*(.+)$", line, re.IGNORECASE)
            corr_match = re.match(r"^(?:Correct(?:\s+Answer)?|Answer)\s*:\s*([A-D])", line, re.IGNORECASE)
            exp_match = re.match(r"^Explanation\s*:\s*(.+)$", line, re.IGNORECASE)

            if q_match and not opt_match:
                if current_q and "question" in current_q:
                    questions.append(current_q)
                question_num += 1
                current_q = {
                    "id": question_num,
                    "question": q_match.group(1).strip(),
                    "options": {},
                }
            elif opt_match and "options" in current_q:
                current_q["options"][opt_match.group(1).upper()] = opt_match.group(2).strip()
            elif corr_match:
                current_q["correct"] = corr_match.group(1).upper()
            elif exp_match:
                current_q["explanation"] = exp_match.group(1).strip()

        if current_q and "question" in current_q:
            questions.append(current_q)

        valid_questions = []
        for q in questions:
            if (
                q.get("question")
                and len(q.get("options", {})) == 4
                and q.get("correct") in ["A", "B", "C", "D"]
            ):
                q["id"] = len(valid_questions) + 1
                valid_questions.append(q)

        return valid_questions[:expected_count]

    def generate_study_aid(
        self,
        topic: str,
        mode: str = "summary",
        source_filter: Optional[str] = None,
        count: int = 8,
        model_name: Optional[str] = None,
    ) -> Dict[str, any]:
        """
        Generate study summary notes or interactive flashcards from syllabus content.

        Args:
            topic: Topic or focus area (can be 'overview' or specific topic)
            mode: 'summary' or 'flashcards'
            source_filter: Optional source document filter
            count: Number of flashcards when mode='flashcards'
            model_name: Optional model override
        """
        if not topic or not topic.strip():
            if source_filter and source_filter.lower() != "all":
                topic = source_filter
            else:
                return {
                    "success": False,
                    "error": "Please enter a topic or select a specific document.",
                }

        topic = topic.strip()
        retrieved_docs = self.retrieve_context(topic, top_k=6, source_filter=source_filter)
        if not retrieved_docs and source_filter and source_filter.lower() != "all":
            retrieved_docs = self.vector_store.get_source_chunks(source_filter, limit=6)

        if not retrieved_docs:
            return {
                "success": False,
                "error": "No matching syllabus materials found. Please upload PDFs or load sample data first.",
            }

        context = self.format_context(retrieved_docs)
        sources = self._extract_sources(retrieved_docs[:4])

        if mode == "flashcards":
            prompt = f"""Based ONLY on the syllabus content below, create {count} high-value study flashcards for "{topic}".

Return ONLY valid JSON with this exact schema:
{{
  "flashcards": [
    {{
      "front": "Concise question or concept prompt",
      "back": "Clear, accurate answer from the syllabus",
      "hint": "Short memory cue or source reference"
    }}
  ]
}}

Content:
{context}"""
            try:
                response_text, active_model = self._chat_completion(
                    messages=[
                        {
                            "role": "system",
                            "content": "You create concise, accurate study flashcards strictly from provided syllabus materials. Output valid JSON only.",
                        },
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0.3,
                    model_name=model_name,
                )
                payload = self._extract_json_object(response_text)
                cards = []
                if payload and isinstance(payload.get("flashcards"), list):
                    for c in payload["flashcards"]:
                        if isinstance(c, dict) and c.get("front") and c.get("back"):
                            cards.append({
                                "front": str(c["front"]).strip(),
                                "back": str(c["back"]).strip(),
                                "hint": str(c.get("hint", "")).strip(),
                            })
                if not cards:
                    return {
                        "success": False,
                        "error": "Could not parse generated flashcards. Please try again.",
                    }
                return {
                    "success": True,
                    "mode": "flashcards",
                    "topic": topic,
                    "flashcards": cards[:count],
                    "model": active_model,
                    "sources": sources,
                }
            except Exception as e:
                return {"success": False, "error": f"Failed to generate flashcards: {str(e)}"}

        # Summary / Revision Notes mode
        prompt = f"""Based ONLY on the syllabus content below, create well-structured revision notes for "{topic}".

Include:
- **Overview** (2-3 sentences)
- **Key Concepts & Definitions** (bullet points)
- **Important Details / Formulas / Steps** (if present in the text)
- **Quick Self-Check Questions** (2-3 short review prompts)

Cite source document and page numbers inline where applicable. Do not invent information outside the context.

Content:
{context}"""
        try:
            response_text, active_model = self._chat_completion(
                messages=[
                    {
                        "role": "system",
                        "content": "You are an academic study assistant creating clear, syllabus-grounded revision notes.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                model_name=model_name,
            )
            return {
                "success": True,
                "mode": "summary",
                "topic": topic,
                "summary": response_text.strip(),
                "model": active_model,
                "sources": sources,
            }
        except Exception as e:
            return {"success": False, "error": f"Failed to generate study summary: {str(e)}"}

    def generate_exam_questions(
        self,
        topic: str,
        marks: str = "all",
        count_per_tier: int = 3,
        source_filter: Optional[str] = None,
        model_name: Optional[str] = None,
    ) -> Dict[str, any]:
        """
        Generate university-style 2M, 5M, and 10M exam questions with marking schemes
        strictly grounded in the uploaded syllabus materials.
        """
        if not topic or not topic.strip():
            if source_filter and source_filter.lower() != "all":
                topic = source_filter
            else:
                return {
                    "success": False,
                    "error": "Please enter a topic or select a specific document.",
                    "sections": [],
                }

        topic = topic.strip()
        marks = str(marks or "all").strip().lower()
        if marks not in {"all", "2", "5", "10"}:
            marks = "all"

        count_per_tier = max(1, min(5, int(count_per_tier)))
        tiers = [2, 5, 10] if marks == "all" else [int(marks)]

        retrieved_docs = self.retrieve_context(topic, top_k=8, source_filter=source_filter)
        if not retrieved_docs and source_filter and source_filter.lower() != "all":
            retrieved_docs = self.vector_store.get_source_chunks(source_filter, limit=8)

        if not retrieved_docs:
            return {
                "success": False,
                "error": "No matching syllabus materials found. Please upload PDFs or load sample data first.",
                "sections": [],
            }

        context = self.format_context(retrieved_docs)
        sources = self._extract_sources(retrieved_docs[:5])

        tier_instructions = {
            2: f"2-mark short-answer / definition questions ({count_per_tier} questions, 2-3 concise bullet points in answer_points)",
            5: f"5-mark medium-length analytical / explanation questions ({count_per_tier} questions, 4-5 structured bullet points in answer_points)",
            10: f"10-mark long essay / derivation / architecture questions ({count_per_tier} questions, 5-7 comprehensive bullet points in answer_points)",
        }
        requested_spec = "\n".join(f"- Tier {t}M: {tier_instructions[t]}" for t in tiers)

        prompt = f"""Based ONLY on the syllabus content below, generate university engineering exam questions for "{topic}".

Generate the following mark tiers:
{requested_spec}

Rules:
- Every question and answer point MUST be strictly grounded in the provided content.
- Include 2-4 essential exam keywords in "keywords" for each question.
- Include "source_ref" citing the document and page (e.g., "notes.pdf, p. 3").
- Return ONLY valid JSON in this exact schema (no extra prose):
{{
  "sections": [
    {{
      "marks": 2,
      "label": "2 Marks — Short Answer",
      "questions": [
        {{
          "question": "Question text here?",
          "answer_points": ["Point 1", "Point 2"],
          "keywords": ["keyword1", "keyword2"],
          "source_ref": "document.pdf, p. 1"
        }}
      ]
    }}
  ]
}}

Content:
{context}"""

        try:
            response_text, active_model = self._chat_completion(
                messages=[
                    {
                        "role": "system",
                        "content": "You are a university exam paper setter. Return valid JSON only, grounded strictly in the provided syllabus context.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.25,
                model_name=model_name,
            )
            payload = self._extract_json_object(response_text)
            sections = self._normalize_exam_sections(payload, tiers, count_per_tier)
            if not sections:
                return {
                    "success": False,
                    "error": "Could not parse generated exam questions. Please try again.",
                    "sections": [],
                }

            total = sum(len(sec["questions"]) for sec in sections)
            return {
                "success": True,
                "topic": topic,
                "marks": marks,
                "sections": sections,
                "total": total,
                "model": active_model,
                "sources": sources,
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to generate exam questions: {str(e)}",
                "sections": [],
            }

    @staticmethod
    def _normalize_exam_sections(
        payload: Optional[dict],
        tiers: List[int],
        count_per_tier: int,
    ) -> List[Dict[str, any]]:
        """Validate and normalize exam question sections by mark weightage."""
        if not payload or not isinstance(payload.get("sections"), list):
            return []

        default_labels = {
            2: "2 Marks — Short Answer",
            5: "5 Marks — Analytical / Descriptive",
            10: "10 Marks — Long Essay / Derivation",
        }
        normalized: List[Dict[str, any]] = []

        for raw_sec in payload["sections"]:
            if not isinstance(raw_sec, dict):
                continue
            try:
                sec_marks = int(str(raw_sec.get("marks", "")).replace("M", "").strip())
            except ValueError:
                continue
            if sec_marks not in tiers:
                continue

            raw_questions = raw_sec.get("questions")
            if not isinstance(raw_questions, list):
                continue

            valid_qs = []
            for raw_q in raw_questions:
                if not isinstance(raw_q, dict):
                    continue
                q_text = str(raw_q.get("question", "")).strip()
                if not q_text:
                    continue
                points = [
                    str(p).strip()
                    for p in (raw_q.get("answer_points") or [])
                    if str(p).strip()
                ]
                if not points:
                    continue
                keywords = [
                    str(k).strip()
                    for k in (raw_q.get("keywords") or [])
                    if str(k).strip()
                ][:5]
                valid_qs.append({
                    "id": len(valid_qs) + 1,
                    "question": q_text,
                    "answer_points": points,
                    "keywords": keywords,
                    "source_ref": str(raw_q.get("source_ref", "")).strip(),
                })

            if valid_qs:
                normalized.append({
                    "marks": sec_marks,
                    "label": str(raw_sec.get("label") or default_labels.get(sec_marks, f"{sec_marks} Marks")),
                    "questions": valid_qs[:count_per_tier],
                })

        normalized.sort(key=lambda s: s["marks"])
        return normalized

    def _get_scope_docs(
        self,
        query: str,
        source_filter: Optional[str] = None,
        top_k: int = 6,
    ) -> List[Dict[str, any]]:
        """Retrieve relevant chunks for a topic, falling back to source chunks when scoped."""
        docs = self.retrieve_context(query, top_k=top_k, source_filter=source_filter)
        if not docs and source_filter and source_filter.lower() != "all":
            docs = self.vector_store.get_source_chunks(source_filter, limit=top_k)
        return docs

    def extract_syllabus_topics(
        self,
        source_filter: Optional[str] = None,
        model_name: Optional[str] = None,
    ) -> Dict[str, any]:
        """Extract structured units/modules and clickable topics from indexed materials."""
        if not self.vector_store.documents:
            return {"success": False, "error": "No indexed materials found.", "units": []}

        if source_filter and source_filter.lower() != "all":
            docs = self.vector_store.get_source_chunks(source_filter, limit=12)
        else:
            total = len(self.vector_store.documents)
            step = max(1, total // 12)
            docs = [
                {
                    "text": self.vector_store.documents[i],
                    "metadata": self.vector_store.metadatas[i],
                    "relevance_score": 1.0,
                }
                for i in range(0, total, step)
            ][:12]

        if not docs:
            return {"success": False, "error": "No chunks available for selected scope.", "units": []}

        context = self.format_context(docs)
        prompt = f"""Analyze the syllabus excerpts below and organize the main Units / Modules / Subjects and their key study topics.

Rules:
- Extract ONLY topics actually present in the content.
- Keep unit titles concise and topic names 2-5 words each (suitable as search/quiz topics).
- Return ONLY valid JSON in this exact schema:
{{
  "units": [
    {{
      "title": "Unit or Subject Name",
      "topics": ["Topic 1", "Topic 2", "Topic 3"]
    }}
  ]
}}

Content:
{context}"""

        try:
            response_text, active_model = self._chat_completion(
                messages=[
                    {
                        "role": "system",
                        "content": "You extract structured syllabus outlines strictly from provided excerpts. Output valid JSON only.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                model_name=model_name,
            )
            payload = self._extract_json_object(response_text)
            units = []
            for raw_unit in (payload or {}).get("units", [])[:8]:
                if not isinstance(raw_unit, dict):
                    continue
                title = str(raw_unit.get("title", "")).strip()
                topics = [
                    str(t).strip()
                    for t in (raw_unit.get("topics") or [])
                    if str(t).strip()
                ][:8]
                if title and topics:
                    units.append({"title": title, "topics": topics})

            if not units:
                return {"success": False, "error": "Could not extract syllabus topics. Try again.", "units": []}

            return {"success": True, "units": units, "model": active_model}
        except Exception as e:
            return {"success": False, "error": f"Topic extraction failed: {str(e)}", "units": []}

    def analyze_pyq(
        self,
        pyq_text: str,
        source_filter: Optional[str] = None,
        model_name: Optional[str] = None,
    ) -> Dict[str, any]:
        """Parse a previous year question paper and map each question to syllabus notes."""
        cleaned_pyq = (pyq_text or "").strip()
        if not cleaned_pyq:
            return {"success": False, "error": "Please upload a PYQ file or paste exam questions."}

        if not self.vector_store.documents:
            return {"success": False, "error": "Please index your syllabus/notes first before analyzing a PYQ."}

        prompt = f"""Extract the exam questions from the Previous Year Question Paper (PYQ) text below.

Rules:
- Extract up to 20 distinct exam questions (skip headers, instructions, college names, and max marks banners).
- For each question, include its marks if mentioned (e.g. "2M", "5M", "10M", or "N/A") and a concise 2-4 word "topic" label.
- Return ONLY valid JSON:
{{
  "questions": [
    {{
      "question": "Full question text",
      "marks": "10M",
      "topic": "Short Topic Name"
    }}
  ]
}}

PYQ Text:
{cleaned_pyq[:12000]}"""

        try:
            response_text, active_model = self._chat_completion(
                messages=[
                    {
                        "role": "system",
                        "content": "You parse university exam question papers into structured JSON.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.1,
                model_name=model_name,
            )
            payload = self._extract_json_object(response_text)
            raw_qs = (payload or {}).get("questions", [])
            if not isinstance(raw_qs, list) or not raw_qs:
                return {"success": False, "error": "Could not detect exam questions in the provided PYQ text."}

            mapped_questions = []
            topic_counts: Dict[str, int] = {}

            for item in raw_qs[:20]:
                if not isinstance(item, dict):
                    continue
                q_text = str(item.get("question", "")).strip()
                if not q_text:
                    continue
                marks = str(item.get("marks", "N/A")).strip() or "N/A"
                topic = str(item.get("topic", "General")).strip() or "General"

                matches = self.retrieve_context(q_text, top_k=1, source_filter=source_filter)
                top_match = matches[0] if matches else None
                meta = top_match["metadata"] if top_match else {}
                snippet = ""
                if top_match:
                    txt = top_match["text"]
                    snippet = txt[:180] + "..." if len(txt) > 180 else txt

                topic_key = topic.strip()
                topic_counts[topic_key] = topic_counts.get(topic_key, 0) + 1

                mapped_questions.append({
                    "id": len(mapped_questions) + 1,
                    "question": q_text,
                    "marks": marks,
                    "topic": topic_key,
                    "matched_source": meta.get("source", "Not found in scope"),
                    "matched_page": meta.get("page", "-"),
                    "relevance_score": float(top_match.get("relevance_score", 0.0)) if top_match else 0.0,
                    "snippet": snippet,
                })

            topic_frequency = [
                {
                    "topic": t,
                    "count": c,
                    "priority": "High" if c >= 3 else ("Medium" if c == 2 else "Normal"),
                }
                for t, c in sorted(topic_counts.items(), key=lambda kv: (-kv[1], kv[0]))
            ]

            return {
                "success": True,
                "total_questions": len(mapped_questions),
                "questions": mapped_questions,
                "topic_frequency": topic_frequency,
                "model": active_model,
            }
        except Exception as e:
            return {"success": False, "error": f"PYQ analysis failed: {str(e)}"}

    def evaluate_descriptive_answer(
        self,
        question: str,
        student_answer: str,
        marks: int = 5,
        source_filter: Optional[str] = None,
        model_name: Optional[str] = None,
    ) -> Dict[str, any]:
        """Grade a student's descriptive answer against the syllabus context."""
        question = (question or "").strip()
        student_answer = (student_answer or "").strip()
        max_marks = max(1, min(20, int(marks)))

        if not question or not student_answer:
            return {"success": False, "error": "Please enter both a question and your answer."}

        docs = self._get_scope_docs(question, source_filter=source_filter, top_k=5)
        if not docs:
            return {"success": False, "error": "No matching syllabus materials found to grade against."}

        context = self.format_context(docs)
        prompt = f"""Evaluate the student's written answer out of {max_marks} marks using ONLY the syllabus context below.

Question ({max_marks} Marks): {question}
Student's Answer: {student_answer}

Return ONLY valid JSON in this exact schema:
{{
  "score": 0,
  "max_marks": {max_marks},
  "strengths": ["What the student got right"],
  "missing_points": ["Important syllabus points missed"],
  "missing_keywords": ["key_term_1", "key_term_2"],
  "feedback": "2-3 sentence constructive feedback.",
  "model_answer": "Concise ideal answer grounded in the syllabus."
}}

Syllabus Context:
{context}"""

        try:
            response_text, active_model = self._chat_completion(
                messages=[
                    {
                        "role": "system",
                        "content": "You are a fair, strict university examiner grading answers strictly against syllabus materials. Return valid JSON only.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.15,
                model_name=model_name,
            )
            payload = self._extract_json_object(response_text)
            if not isinstance(payload, dict):
                return {"success": False, "error": "Could not parse grading result. Please try again."}

            try:
                raw_score = float(payload.get("score", 0))
            except (TypeError, ValueError):
                raw_score = 0.0
            score = round(max(0.0, min(float(max_marks), raw_score)), 1)
            pct = round((score / max_marks) * 100)

            return {
                "success": True,
                "score": score,
                "max_marks": max_marks,
                "percentage": pct,
                "strengths": [str(s).strip() for s in (payload.get("strengths") or []) if str(s).strip()],
                "missing_points": [str(m).strip() for m in (payload.get("missing_points") or []) if str(m).strip()],
                "missing_keywords": [str(k).strip() for k in (payload.get("missing_keywords") or []) if str(k).strip()],
                "feedback": str(payload.get("feedback", "")).strip(),
                "model_answer": str(payload.get("model_answer", "")).strip(),
                "sources": self._extract_sources(docs[:4]),
                "model": active_model,
            }
        except Exception as e:
            return {"success": False, "error": f"Evaluation failed: {str(e)}"}

    def generate_concept_map(
        self,
        topic: str,
        source_filter: Optional[str] = None,
        model_name: Optional[str] = None,
    ) -> Dict[str, any]:
        """Generate a Mermaid.js concept flowchart for a topic grounded in syllabus materials."""
        topic = (topic or "").strip()
        if not topic and source_filter and source_filter.lower() != "all":
            topic = source_filter
        if not topic:
            return {"success": False, "error": "Please provide a topic for the concept map."}

        docs = self._get_scope_docs(topic, source_filter=source_filter, top_k=5)
        if not docs:
            return {"success": False, "error": "No matching syllabus materials found for this topic."}

        context = self.format_context(docs)
        prompt = f"""Create a clear Mermaid.js concept flowchart summarizing "{topic}" based ONLY on the syllabus context below.

Rules:
- Start with `flowchart TD`
- Keep 6 to 14 nodes so the diagram stays readable.
- Use simple node IDs (A, B, C1, etc.) and ALWAYS wrap labels in double quotes like A["Main Concept"] to avoid syntax errors.
- Do NOT use HTML tags like <br> inside labels.
- Output ONLY the raw Mermaid code inside a ```mermaid code block (or plain Mermaid lines), no extra explanation.

Content:
{context}"""

        try:
            response_text, active_model = self._chat_completion(
                messages=[
                    {
                        "role": "system",
                        "content": "You output clean, syntactically valid Mermaid flowchart diagrams based strictly on provided syllabus content.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                model_name=model_name,
            )
            cleaned = response_text.strip()
            fence = re.search(r"```(?:mermaid)?\s*(.*?)```", cleaned, re.DOTALL | re.IGNORECASE)
            if fence:
                cleaned = fence.group(1).strip()
            if not re.match(r"^(flowchart|graph)\s+(TD|TB|LR|RL|BT)", cleaned, re.IGNORECASE):
                cleaned = "flowchart TD\n" + cleaned

            return {
                "success": True,
                "topic": topic,
                "mermaid": cleaned,
                "sources": self._extract_sources(docs[:4]),
                "model": active_model,
            }
        except Exception as e:
            return {"success": False, "error": f"Concept map generation failed: {str(e)}"}

    def viva_coach_step(
        self,
        topic: str,
        source_filter: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
        student_answer: Optional[str] = None,
        model_name: Optional[str] = None,
    ) -> Dict[str, any]:
        """Run one turn of a multi-turn Viva / Oral Exam Coach grounded in syllabus materials."""
        topic = (topic or "").strip()
        if not topic and source_filter and source_filter.lower() != "all":
            topic = source_filter
        if not topic:
            return {"success": False, "error": "Please enter a viva topic or select a specific document."}

        docs = self._get_scope_docs(topic, source_filter=source_filter, top_k=6)
        if not docs:
            return {"success": False, "error": "No matching syllabus materials found for this viva topic."}

        context = self.format_context(docs)
        turns = history or []
        ans = (student_answer or "").strip()

        if not ans:
            prompt = f"""You are conducting a friendly university oral/viva exam on "{topic}" based ONLY on the syllabus context below.
Ask the student the FIRST concise viva question (1-2 sentences) to test conceptual understanding.

Return ONLY valid JSON:
{{
  "feedback": "",
  "score": null,
  "ideal_point": "",
  "next_question": "Your opening viva question?"
}}

Content:
{context}"""
        else:
            transcript = "\n".join(
                f"{'Examiner' if t.get('role') == 'assistant' else 'Student'}: {t.get('content', '')}"
                for t in turns[-6:]
            )
            prompt = f"""You are conducting a university oral/viva exam on "{topic}" based ONLY on the syllabus context below.

Recent Viva Transcript:
{transcript}

Student's Latest Answer: {ans}

Tasks:
1. Evaluate the student's latest answer honestly out of 10 based on the syllabus context.
2. Give concise 1-2 sentence feedback and 1 key takeaway/ideal point from the syllabus.
3. Ask ONE logical follow-up viva question (either probing deeper or moving to another concept in the context).

Return ONLY valid JSON:
{{
  "score": 8,
  "feedback": "Concise evaluation of the student's answer.",
  "ideal_point": "Key syllabus point to remember.",
  "next_question": "Next viva question?"
}}

Content:
{context}"""

        try:
            response_text, active_model = self._chat_completion(
                messages=[
                    {
                        "role": "system",
                        "content": "You are an encouraging yet rigorous university viva examiner. Output valid JSON only, grounded strictly in the provided syllabus context.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.25,
                model_name=model_name,
            )
            payload = self._extract_json_object(response_text)
            if not isinstance(payload, dict) or not payload.get("next_question"):
                return {"success": False, "error": "Could not parse viva response. Please try again."}

            raw_score = payload.get("score")
            score_val = None
            if raw_score is not None and ans:
                try:
                    score_val = max(0, min(10, int(round(float(raw_score)))))
                except (TypeError, ValueError):
                    score_val = None

            return {
                "success": True,
                "topic": topic,
                "score": score_val,
                "feedback": str(payload.get("feedback", "")).strip(),
                "ideal_point": str(payload.get("ideal_point", "")).strip(),
                "next_question": str(payload.get("next_question", "")).strip(),
                "sources": self._extract_sources(docs[:3]),
                "model": active_model,
            }
        except Exception as e:
            return {"success": False, "error": f"Viva coach failed: {str(e)}"}


if __name__ == "__main__":
    print("RAG Engine module loaded successfully")
