"""
Sample Data Generator
Creates sample educational content for testing without PDFs
"""

SAMPLE_CONTENT = {
    "Python Programming": """
Python is a high-level, interpreted programming language known for its simplicity and readability.
It was created by Guido van Rossum and first released in 1991.

Key Features of Python:
- Easy to learn and use with clear, readable syntax
- Interpreted language - no compilation needed
- Dynamically typed - no need to declare variable types
- Large standard library with many built-in modules
- Cross-platform - runs on Windows, Mac, Linux
- Supports multiple programming paradigms: procedural, object-oriented, functional

Python Data Types:
1. Numbers: int, float, complex
2. Strings: text enclosed in quotes
3. Lists: ordered, mutable collections
4. Tuples: ordered, immutable collections
5. Dictionaries: key-value pairs
6. Sets: unordered collections of unique elements

Control Flow:
Python uses indentation to define code blocks.
- if/elif/else statements for conditional execution
- for loops for iteration
- while loops for conditional repetition
- break and continue for loop control

Functions:
Defined using the def keyword. Can take parameters and return values.
Example:
def greet(name):
    return f"Hello, {name}!"

Python is widely used in:
- Web development (Django, Flask)
- Data science and machine learning
- Automation and scripting
- Scientific computing
- Artificial intelligence
""",

    "Data Structures": """
Data Structures are specialized formats for organizing, processing, and storing data.
Choosing the right data structure is crucial for efficient algorithms.

Linear Data Structures:
1. Arrays: Fixed-size, contiguous memory
   - Fast random access O(1)
   - Fixed size limitation
   
2. Linked Lists: Dynamic size, nodes with pointers
   - Single Linked List: One pointer to next
   - Double Linked List: Pointers to next and previous
   - Circular Linked List: Last node points to first
   - Insertion/Deletion O(1) if position known

3. Stacks: LIFO (Last In First Out)
   - Push: Add element
   - Pop: Remove element
   - Peek: View top element
   - Used in: recursion, undo operations, parsing

4. Queues: FIFO (First In First Out)
   - Enqueue: Add element
   - Dequeue: Remove element
   - Used in: scheduling, breadth-first search

Non-Linear Data Structures:
1. Trees:
   - Binary Tree: Each node has max 2 children
   - Binary Search Tree: Left < Root < Right
   - AVL Tree: Self-balancing BST
   - Heap: Complete binary tree with heap property
   
2. Graphs:
   - Vertices and edges
   - Directed vs Undirected
   - Weighted vs Unweighted
   - Representations: Adjacency Matrix, Adjacency List

3. Hash Tables:
   - Key-value pairs
   - O(1) average case for search, insert, delete
   - Collision handling: Chaining, Open Addressing

Time Complexity:
- O(1): Constant time
- O(log n): Logarithmic time
- O(n): Linear time
- O(n log n): Linearithmic time
- O(n²): Quadratic time
""",

    "Machine Learning": """
Machine Learning is a subset of artificial intelligence that enables systems to learn and improve from experience without being explicitly programmed.

Types of Machine Learning:

1. Supervised Learning:
   - Learns from labeled training data
   - Makes predictions on new data
   - Classification: Predicts categories (spam/not spam)
   - Regression: Predicts continuous values (house prices)
   - Algorithms: Linear Regression, Logistic Regression, Decision Trees, SVM, Neural Networks

2. Unsupervised Learning:
   - Learns from unlabeled data
   - Finds hidden patterns
   - Clustering: Groups similar data (customer segmentation)
   - Dimensionality Reduction: Reduces features (PCA)
   - Algorithms: K-Means, Hierarchical Clustering, DBSCAN

3. Reinforcement Learning:
   - Agent learns through trial and error
   - Receives rewards for correct actions
   - Used in: game playing, robotics
   - Algorithms: Q-Learning, Deep Q-Networks

Machine Learning Pipeline:
1. Data Collection
2. Data Preprocessing: Cleaning, normalization, feature engineering
3. Model Selection
4. Training
5. Evaluation: Accuracy, Precision, Recall, F1-Score
6. Hyperparameter Tuning
7. Deployment

Common Algorithms:

Linear Regression:
- Predicts continuous output
- Finds best-fit line
- Formula: y = mx + b

Decision Trees:
- Tree-like model of decisions
- Easy to interpret
- Can overfit without pruning

Random Forest:
- Ensemble of decision trees
- Reduces overfitting
- More accurate than single tree

Neural Networks:
- Inspired by biological neurons
- Layers: Input, Hidden, Output
- Activation functions: ReLU, Sigmoid, Tanh
- Backpropagation for training

Deep Learning:
- Neural networks with many layers
- Used for: image recognition, NLP, speech
- Requires large datasets and computational power
- Frameworks: TensorFlow, PyTorch, Keras
""",

    "Database Management": """
Database Management Systems (DBMS) are software systems that store, retrieve, and manage data.

Types of Databases:

1. Relational Databases (SQL):
   - Structured data in tables
   - ACID properties: Atomicity, Consistency, Isolation, Durability
   - Examples: MySQL, PostgreSQL, Oracle, SQL Server
   - Use SQL for querying

2. NoSQL Databases:
   - Flexible schema
   - Scalable horizontally
   - Types:
     * Document: MongoDB, CouchDB
     * Key-Value: Redis, DynamoDB
     * Column-Family: Cassandra, HBase
     * Graph: Neo4j, Amazon Neptune

SQL Basics:

SELECT Queries:
- SELECT * FROM table_name
- SELECT column1, column2 FROM table_name WHERE condition
- SELECT COUNT(*), AVG(salary) FROM employees GROUP BY department

JOIN Operations:
- INNER JOIN: Returns matching rows
- LEFT JOIN: All left table rows + matching right
- RIGHT JOIN: All right table rows + matching left
- FULL OUTER JOIN: All rows from both tables

Data Manipulation:
- INSERT INTO table VALUES (...)
- UPDATE table SET column = value WHERE condition
- DELETE FROM table WHERE condition

Database Design:

Normalization:
- 1NF: Atomic values, no repeating groups
- 2NF: 1NF + no partial dependencies
- 3NF: 2NF + no transitive dependencies

Indexing:
- Speeds up data retrieval
- Slows down write operations
- Types: B-tree, Hash, Bitmap

Transactions:
- BEGIN TRANSACTION
- COMMIT: Save changes
- ROLLBACK: Undo changes

Best Practices:
- Use primary keys
- Create foreign key relationships
- Index frequently queried columns
- Normalize to reduce redundancy
- Regular backups
- Security: Use prepared statements, limit privileges
""",

    "Web Development": """
Web Development involves creating websites and web applications.

Frontend Development:

HTML (HyperText Markup Language):
- Structure of web pages
- Semantic elements: header, nav, main, footer, article, section
- Forms: input, textarea, select, button
- Media: img, video, audio

CSS (Cascading Style Sheets):
- Styling and layout
- Selectors: element, class, id, attribute
- Box Model: margin, border, padding, content
- Flexbox: One-dimensional layouts
- Grid: Two-dimensional layouts
- Responsive Design: Media queries, viewport units
- Animations: transitions, keyframes

JavaScript:
- Programming language for interactivity
- DOM Manipulation: getElementById, querySelector
- Events: click, submit, load, keypress
- AJAX: Asynchronous requests
- ES6+ Features: arrow functions, promises, async/await, destructuring, spread operator
- Frameworks: React, Vue, Angular

Backend Development:

Server-Side Languages:
- Python: Flask, Django
- JavaScript: Node.js, Express
- Java: Spring Boot
- PHP: Laravel

RESTful APIs:
- GET: Retrieve data
- POST: Create data
- PUT: Update data
- DELETE: Remove data
- Status Codes: 200 OK, 201 Created, 400 Bad Request, 404 Not Found, 500 Server Error

Authentication:
- JWT (JSON Web Tokens)
- OAuth 2.0
- Session-based authentication
- Password hashing: bcrypt, Argon2

Full Stack Development:

MERN Stack:
- MongoDB: Database
- Express: Backend framework
- React: Frontend framework
- Node.js: Runtime environment

LAMP Stack:
- Linux: Operating system
- Apache: Web server
- MySQL: Database
- PHP: Programming language

Best Practices:
- Responsive design for mobile
- Accessibility (WCAG guidelines)
- SEO optimization
- Performance: minification, compression, caching
- Security: HTTPS, input validation, CSRF protection
- Version control with Git
- Testing: Unit tests, integration tests
"""
}


def generate_sample_chunks():
    """Generate sample content chunks for testing"""
    chunks = []
    
    for topic, content in SAMPLE_CONTENT.items():
        # Split content into paragraphs
        paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]
        
        for idx, paragraph in enumerate(paragraphs):
            chunks.append({
                'text': paragraph,
                'metadata': {
                    'source': f'sample_{topic.lower().replace(" ", "_")}.txt',
                    'page': idx + 1,
                    'chunk_id': f'sample_{topic}_{idx}',
                    'topic': topic
                }
            })
    
    return chunks


def add_sample_data_to_rag(rag_engine):
    """Add sample content to RAG system"""
    chunks = generate_sample_chunks()
    
    print(f"📚 Adding {len(chunks)} sample content chunks...")
    
    # Add to vector store
    added = rag_engine.vector_store.add_documents(chunks)
    
    print(f"✓ Sample content added successfully!")
    print(f"  Topics: {', '.join(SAMPLE_CONTENT.keys())}")
    return added


if __name__ == "__main__":
    # Test the generator
    chunks = generate_sample_chunks()
    print(f"Generated {len(chunks)} sample chunks")
    print(f"Topics: {list(SAMPLE_CONTENT.keys())}")
    print(f"\nSample chunk:")
    print(chunks[0])
