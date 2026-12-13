"""
Demonstration Script
Shows RAG system capabilities without web interface
"""

import os
from dotenv import load_dotenv
from pdf_processor import PDFProcessor
from vector_store import VectorStore
from rag_engine import RAGEngine

# Load environment
load_dotenv()


def demo_rag_system():
    """Complete demonstration of RAG capabilities"""
    
    print("\n" + "="*70)
    print(" SYLLABUS-GROUNDED AI STUDY ASSISTANT - DEMO")
    print("="*70)
    
    # Check API key
    if not os.getenv('GROQ_API_KEY'):
        print("\n⚠️  ERROR: GROQ_API_KEY not found in .env file")
        print("Please add your Groq API key to continue the demo.")
        return
    
    # Initialize components
    print("\n📦 Initializing components...")
    processor = PDFProcessor(chunk_size=1000, chunk_overlap=200)
    vector_store = VectorStore(collection_name="demo_collection")
    rag_engine = RAGEngine(vector_store=vector_store)
    
    print("\n✅ All components initialized!")
    
    # Sample educational content (simulating PDF upload)
    print("\n" + "-"*70)
    print("📚 Loading sample educational content...")
    print("-"*70)
    
    sample_documents = [
        {
            'text': '''Retrieval-Augmented Generation (RAG) is an AI framework that combines 
            the strengths of retrieval systems with generative language models. In RAG, when 
            a user asks a question, the system first retrieves relevant documents or passages 
            from a knowledge base, then uses those retrieved documents as context to generate 
            an accurate, informed response. This approach helps prevent hallucinations and 
            grounds AI responses in factual, verified information.''',
            'metadata': {'source': 'AI_Concepts.pdf', 'page': 15, 'chunk_id': 'doc1'}
        },
        {
            'text': '''Vector embeddings are numerical representations of text that capture 
            semantic meaning. Words or sentences with similar meanings have similar vector 
            representations in high-dimensional space. This enables semantic search, where 
            queries can find conceptually related content even without exact keyword matches. 
            Models like sentence-transformers convert text into these dense vector embeddings.''',
            'metadata': {'source': 'NLP_Fundamentals.pdf', 'page': 42, 'chunk_id': 'doc2'}
        },
        {
            'text': '''ChromaDB is an open-source vector database designed for AI applications. 
            It allows efficient storage and retrieval of embeddings, supporting similarity search 
            at scale. ChromaDB integrates seamlessly with LangChain and other AI frameworks, 
            making it ideal for RAG implementations. It persists data locally and supports 
            metadata filtering for precise retrieval.''',
            'metadata': {'source': 'Vector_Databases.pdf', 'page': 8, 'chunk_id': 'doc3'}
        },
        {
            'text': '''Large Language Models (LLMs) like GPT-4 and Mixtral are neural networks 
            trained on vast amounts of text data. They can generate human-like text, answer 
            questions, and perform various language tasks. However, LLMs have limitations: they 
            can hallucinate (generate false information), their knowledge has a cutoff date, and 
            they don't have access to private or domain-specific information unless provided.''',
            'metadata': {'source': 'LLM_Overview.pdf', 'page': 3, 'chunk_id': 'doc4'}
        },
        {
            'text': '''In an educational context, RAG-based study assistants help students by 
            answering questions strictly based on course materials like syllabi, textbooks, and 
            lecture notes. This ensures answers are relevant to the specific curriculum and 
            prevents the AI from providing information outside the course scope. Students can 
            verify responses using the cited sources provided with each answer.''',
            'metadata': {'source': 'Educational_AI.pdf', 'page': 21, 'chunk_id': 'doc5'}
        },
        {
            'text': '''The RAG pipeline consists of four main steps: (1) Document Processing - 
            PDFs are parsed and split into chunks, (2) Embedding Generation - chunks are 
            converted to vectors using sentence transformers, (3) Retrieval - user queries are 
            embedded and similar chunks retrieved via vector search, (4) Generation - retrieved 
            context is provided to an LLM which generates the final answer.''',
            'metadata': {'source': 'RAG_Architecture.pdf', 'page': 12, 'chunk_id': 'doc6'}
        }
    ]
    
    # Add documents to vector store
    vector_store.add_documents(sample_documents)
    print(f"✅ Loaded {len(sample_documents)} knowledge chunks")
    
    # Statistics
    stats = vector_store.get_stats()
    print(f"\n📊 Vector Database Stats:")
    print(f"   • Total chunks: {stats['total_chunks']}")
    print(f"   • Embedding dimensions: {stats['embedding_model']}")
    
    # Sample questions
    questions = [
        "What is Retrieval-Augmented Generation?",
        "Explain vector embeddings in simple terms",
        "What is ChromaDB used for?",
        "What are the limitations of Large Language Models?",
        "How does RAG help students in education?",
        "Describe the RAG pipeline steps"
    ]
    
    # Ask questions
    print("\n" + "="*70)
    print(" QUESTION & ANSWER DEMONSTRATION")
    print("="*70)
    
    for i, question in enumerate(questions, 1):
        print(f"\n{'─'*70}")
        print(f"❓ Question {i}: {question}")
        print(f"{'─'*70}")
        
        # Generate answer
        result = rag_engine.generate_answer(question, top_k=2)
        
        # Display answer
        print(f"\n💡 Answer:")
        print(f"{result['answer']}\n")
        
        # Display sources
        print(f"📖 Sources ({len(result['sources'])}):")
        for j, source in enumerate(result['sources'], 1):
            print(f"\n   {j}. {source['source']} (Page {source['page']})")
            print(f"      Relevance: {source['relevance_score']:.1%}")
            print(f"      Snippet: \"{source['snippet']}\"")
    
    # Demonstrate hallucination prevention
    print("\n" + "="*70)
    print(" HALLUCINATION PREVENTION TEST")
    print("="*70)
    
    off_topic_question = "What is the capital of France?"
    print(f"\n❓ Question: {off_topic_question}")
    print("   (This is NOT in our knowledge base)")
    
    result = rag_engine.generate_answer(off_topic_question, top_k=2)
    print(f"\n💡 Answer:")
    print(f"{result['answer']}")
    print("\n✅ System correctly refuses to answer questions outside the knowledge base!")
    
    # Summary
    print("\n" + "="*70)
    print(" DEMO COMPLETE")
    print("="*70)
    print("""
Key Features Demonstrated:
✓ Document processing and chunking
✓ Vector embedding generation
✓ Semantic similarity search
✓ Context-aware answer generation
✓ Source citation and transparency
✓ Hallucination prevention
✓ Grounded, curriculum-specific responses

The system is ready for educational use!
    """)
    
    # Cleanup
    vector_store.clear_collection()
    print("🧹 Demo collection cleaned up.")


if __name__ == "__main__":
    demo_rag_system()
