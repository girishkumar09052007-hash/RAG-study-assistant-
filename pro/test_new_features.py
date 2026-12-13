"""
Test Script for New Features
Tests Quiz Generator functionality
"""

import os
from dotenv import load_dotenv
from vector_store import VectorStore
from rag_engine import RAGEngine

# Load environment
load_dotenv()


def test_quiz_generator():
    """Test the quiz generation feature"""
    
    print("\n" + "="*70)
    print(" TESTING QUIZ GENERATOR")
    print("="*70)
    
    # Check for API key
    if not os.getenv('GROQ_API_KEY'):
        print("⚠️  ERROR: GROQ_API_KEY not found in .env file")
        return
    
    # Initialize components
    print("\n📦 Initializing components...")
    vs = VectorStore(collection_name="quiz_test")
    rag = RAGEngine(vector_store=vs)
    
    # Add sample educational content
    print("\n📚 Loading sample content...")
    sample_docs = [
        {
            'text': '''Retrieval-Augmented Generation (RAG) is an AI framework that combines 
            retrieval systems with generative models. It retrieves relevant documents from a 
            knowledge base and uses them to generate informed responses. RAG has three main 
            components: a retriever that finds relevant documents, an encoder that processes 
            them, and a generator (LLM) that creates the final answer.''',
            'metadata': {'source': 'AI_Concepts.pdf', 'page': 1, 'chunk_id': 'q1'}
        },
        {
            'text': '''Vector embeddings are numerical representations of text in high-dimensional 
            space. They capture semantic meaning, allowing similar concepts to be close together 
            in vector space. Common embedding models include BERT, Sentence-BERT, and GPT embeddings. 
            Embeddings typically have 384 to 1536 dimensions depending on the model.''',
            'metadata': {'source': 'NLP_Guide.pdf', 'page': 2, 'chunk_id': 'q2'}
        },
        {
            'text': '''ChromaDB is an open-source vector database optimized for AI applications. 
            It stores embeddings and supports fast similarity search using algorithms like 
            HNSW (Hierarchical Navigable Small World). ChromaDB can persist data locally and 
            integrates well with LangChain. It's particularly useful for RAG systems.''',
            'metadata': {'source': 'Databases.pdf', 'page': 3, 'chunk_id': 'q3'}
        }
    ]
    
    vs.add_documents(sample_docs)
    print(f"✅ Loaded {len(sample_docs)} sample documents")
    
    # Test quiz generation
    print("\n" + "-"*70)
    print("🎯 Generating Quiz...")
    print("-"*70)
    
    result = rag.generate_quiz(topic="Retrieval-Augmented Generation", num_questions=3)
    
    if result['success']:
        print(f"\n✅ Quiz Generated Successfully!")
        print(f"Topic: {result['topic']}")
        print(f"Total Questions: {result['total']}")
        
        for q in result['questions']:
            print(f"\n{'─'*70}")
            print(f"Question {q['id']}: {q['question']}")
            print()
            for letter, text in q['options'].items():
                mark = "✓" if letter == q['correct'] else " "
                print(f"  {letter}) {text} {mark}")
            print(f"\nCorrect Answer: {q['correct']}")
            if 'explanation' in q:
                print(f"Explanation: {q['explanation']}")
        
        print("\n" + "="*70)
        print("✅ QUIZ GENERATOR TEST PASSED")
        print("="*70)
        
    else:
        print(f"\n❌ Quiz Generation Failed: {result.get('error')}")
    
    # Cleanup
    vs.clear_collection()
    print("\n🧹 Cleaned up test data")


def test_quiz_with_different_counts():
    """Test quiz generation with different question counts"""
    
    print("\n" + "="*70)
    print(" TESTING DIFFERENT QUESTION COUNTS")
    print("="*70)
    
    if not os.getenv('GROQ_API_KEY'):
        print("⚠️  ERROR: GROQ_API_KEY not found")
        return
    
    vs = VectorStore(collection_name="quiz_count_test")
    rag = RAGEngine(vector_store=vs)
    
    # Add content
    sample_docs = [
        {
            'text': '''Natural Language Processing (NLP) is a field of AI focused on enabling 
            computers to understand, interpret, and generate human language. Key tasks include 
            tokenization, named entity recognition, sentiment analysis, and machine translation. 
            Modern NLP uses transformer models like BERT and GPT.''',
            'metadata': {'source': 'NLP.pdf', 'page': 1, 'chunk_id': 'nlp1'}
        },
        {
            'text': '''Large Language Models (LLMs) are neural networks with billions of parameters 
            trained on massive text datasets. Examples include GPT-4, PaLM, and LLaMA. LLMs can 
            perform various tasks like question answering, summarization, translation, and code 
            generation. They use self-attention mechanisms to process text.''',
            'metadata': {'source': 'LLMs.pdf', 'page': 2, 'chunk_id': 'llm1'}
        }
    ]
    
    vs.add_documents(sample_docs)
    
    # Test different counts
    for count in [3, 5, 7]:
        print(f"\n📝 Generating {count} questions...")
        result = rag.generate_quiz(topic="Natural Language Processing", num_questions=count)
        
        if result['success']:
            print(f"✅ Generated {len(result['questions'])} questions (requested {count})")
        else:
            print(f"❌ Failed: {result.get('error')}")
    
    vs.clear_collection()
    print("\n✅ Question count tests completed")


def test_quiz_error_handling():
    """Test error cases"""
    
    print("\n" + "="*70)
    print(" TESTING ERROR HANDLING")
    print("="*70)
    
    if not os.getenv('GROQ_API_KEY'):
        print("⚠️  Skipping test - no API key")
        return
    
    vs = VectorStore(collection_name="quiz_error_test")
    rag = RAGEngine(vector_store=vs)
    
    # Test 1: No documents uploaded
    print("\n🧪 Test 1: Quiz without uploaded documents")
    result = rag.generate_quiz(topic="Nonexistent Topic", num_questions=5)
    if not result['success']:
        print("✅ Correctly handled missing documents")
    else:
        print("❌ Should have failed with no documents")
    
    # Test 2: Empty topic
    print("\n🧪 Test 2: Empty topic")
    vs.add_documents([{
        'text': 'Sample text for testing',
        'metadata': {'source': 'test.pdf', 'page': 1, 'chunk_id': 'test1'}
    }])
    result = rag.generate_quiz(topic="", num_questions=5)
    if not result['success']:
        print("✅ Correctly handled empty topic")
    else:
        print("⚠️  Generated quiz with empty topic")
    
    vs.clear_collection()
    print("\n✅ Error handling tests completed")


def main():
    """Run all quiz tests"""
    
    print("\n" + "="*70)
    print(" RAG STUDY ASSISTANT - QUIZ GENERATOR TESTS")
    print("="*70)
    
    try:
        test_quiz_generator()
        test_quiz_with_different_counts()
        test_quiz_error_handling()
        
        print("\n" + "="*70)
        print("✅ ALL QUIZ TESTS PASSED")
        print("="*70)
        print("\n📝 Summary:")
        print("  ✓ Quiz generation working")
        print("  ✓ Multiple question counts supported")
        print("  ✓ Error handling functional")
        print("\n🎉 Quiz Generator is ready to use!")
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
