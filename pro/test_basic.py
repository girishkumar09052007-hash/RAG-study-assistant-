"""
Basic Test Script
Test individual components without full server
"""

import os
from pdf_processor import PDFProcessor
from vector_store import VectorStore
from rag_engine import RAGEngine


def test_pdf_processor():
    """Test PDF processing"""
    print("\n" + "="*60)
    print("Testing PDF Processor")
    print("="*60)
    
    processor = PDFProcessor(chunk_size=500, chunk_overlap=100)
    print("✓ PDF Processor initialized")
    
    # You can add a test PDF here
    # chunks = processor.process_pdf("test.pdf")
    # print(f"✓ Processed {len(chunks)} chunks")


def test_vector_store():
    """Test vector store"""
    print("\n" + "="*60)
    print("Testing Vector Store")
    print("="*60)
    
    vs = VectorStore(collection_name="test_collection")
    print("✓ Vector Store initialized")
    
    # Test adding sample documents
    test_chunks = [
        {
            'text': 'RAG stands for Retrieval-Augmented Generation.',
            'metadata': {'source': 'test.pdf', 'page': 1, 'chunk_id': 'test1'}
        },
        {
            'text': 'Vector databases store embeddings for semantic search.',
            'metadata': {'source': 'test.pdf', 'page': 1, 'chunk_id': 'test2'}
        }
    ]
    
    vs.add_documents(test_chunks)
    print(f"✓ Added {len(test_chunks)} test documents")
    
    # Test search
    results = vs.search("What is RAG?", top_k=1)
    print(f"✓ Search returned {len(results)} results")
    
    if results:
        print(f"\nTop result: {results[0]['text'][:100]}...")
    
    # Get stats
    stats = vs.get_stats()
    print(f"\nVector Store Stats:")
    print(f"  - Total chunks: {stats['total_chunks']}")
    print(f"  - Embedding dim: {stats['embedding_model']}")
    
    # Cleanup
    vs.clear_collection()
    print("\n✓ Cleaned up test collection")


def test_integration():
    """Test full RAG pipeline with sample data"""
    print("\n" + "="*60)
    print("Testing RAG Integration")
    print("="*60)
    
    # Check for API key
    if not os.getenv('GROQ_API_KEY'):
        print("⚠ GROQ_API_KEY not found. Set it in .env to test RAG engine")
        return
    
    # Initialize components
    vs = VectorStore(collection_name="integration_test")
    
    # Add sample educational content
    sample_docs = [
        {
            'text': '''Retrieval-Augmented Generation (RAG) is a technique that combines 
            information retrieval with text generation. It retrieves relevant documents 
            from a knowledge base and uses them to generate more accurate responses.''',
            'metadata': {'source': 'rag_intro.pdf', 'page': 1, 'chunk_id': 'int1'}
        },
        {
            'text': '''Vector databases store data as mathematical vectors (embeddings). 
            This enables semantic similarity search, where queries find conceptually 
            similar content rather than just keyword matches.''',
            'metadata': {'source': 'vector_db_guide.pdf', 'page': 2, 'chunk_id': 'int2'}
        },
        {
            'text': '''Large Language Models (LLMs) can sometimes hallucinate, generating 
            plausible but incorrect information. RAG helps prevent this by grounding 
            responses in retrieved factual documents.''',
            'metadata': {'source': 'llm_limitations.pdf', 'page': 3, 'chunk_id': 'int3'}
        }
    ]
    
    vs.add_documents(sample_docs)
    print(f"✓ Added {len(sample_docs)} sample documents")
    
    # Initialize RAG engine
    rag = RAGEngine(vector_store=vs)
    print("✓ RAG Engine initialized")
    
    # Test queries
    test_questions = [
        "What is RAG?",
        "How do vector databases work?",
        "Why do we need RAG for LLMs?"
    ]
    
    print("\n" + "-"*60)
    for question in test_questions:
        print(f"\nQ: {question}")
        result = rag.generate_answer(question, top_k=2)
        print(f"A: {result['answer'][:200]}...")
        print(f"Sources: {len(result['sources'])} documents")
    
    # Cleanup
    vs.clear_collection()
    print("\n✓ Cleaned up integration test")


def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("RAG STUDY ASSISTANT - COMPONENT TESTS")
    print("="*60)
    
    try:
        test_pdf_processor()
        test_vector_store()
        test_integration()
        
        print("\n" + "="*60)
        print("✅ ALL TESTS PASSED")
        print("="*60)
        print("\nYou can now run: python app.py")
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    main()
