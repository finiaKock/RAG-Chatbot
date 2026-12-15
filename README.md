# RAG Chatbot

A Retrieval-Augmented Generation (RAG) chatbot built with Python, Ollama and LanceDB. The application allows users to ask questions about information contained in a collection of PDF documents through a web-based chat interface.

The chatbot retrieves relevant passages from the provided documents and uses a Large Language Model (LLM) to generate context-based answers. Its purpose is to make information from extensive documents easier to access and understand.

## Project Overview

This project was originally developed as part of a Bachelor's project in Business Information Systems at the University of Kiel, Germany.

The initial use case was to develop an AI-powered assistant capable of answering questions about university regulations, guidelines, statutes and other official documents. The goal was to reduce the effort required to search through lengthy and sometimes complex documents.

The resulting application was designed to be adaptable to other document collections and use cases.

## Features

- **Retrieval-Augmented Generation (RAG):** Generates answers based on information retrieved from the provided PDF documents.
- **PDF Processing:** Extracts text from PDF files and divides it into smaller text segments (chunks).
- **Vector Database:** Uses LanceDB to store document chunks and their embeddings for semantic similarity search.
- **Ollama Integration:** Connects to Ollama for language generation and text embeddings.
- **Multi-Query Retrieval:** Breaks down complex questions into smaller sub-questions to improve information retrieval.
- **Context-Aware Conversations:** Uses previous messages to understand follow-up questions.
- **Web Interface:** Provides a browser-based chat interface built with HTML, CSS and JavaScript.
- **Command-Line Interface:** Allows the chatbot to be used directly through the terminal.

## How It Works

The application follows a Retrieval-Augmented Generation workflow consisting of several steps:

1. **Document Processing:** PDF documents are loaded and their text is extracted.
2. **Text Chunking:** The extracted text is divided into smaller, overlapping sections to preserve relevant context.
3. **Embedding Generation:** Ollama generates vector embeddings for each text segment.
4. **Vector Storage:** The embeddings and corresponding text passages are stored in LanceDB.
5. **Query Processing:** When a user submits a question, the system analyses it and can break complex questions into multiple sub-queries.
6. **Information Retrieval:** LanceDB searches for relevant document passages using vector similarity.
7. **Answer Generation:** The retrieved passages are provided as context to the LLM through Ollama, which generates a response based on the available information.

The system prompt instructs the language model to rely exclusively on the retrieved document context and avoid introducing information from its own knowledge.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| Flask | Backend and web server |
| Ollama | LLM inference and embedding generation |
| LanceDB | Vector database |
| PyPDF2 | PDF text extraction |
| NumPy | Numerical operations and vector processing |
| HTML | Web interface structure |
| CSS | Interface styling |
| JavaScript | Frontend functionality |

## Project Structure

```text
RAG-Chatbot/
│
├── app.py              # Flask backend and web application
├── core.py             # Core RAG functionality
├── cli.py              # Command-line interface
├── pyproject.toml      # Project configuration and dependencies
│
├── templates/
│   └── index.html      # Web interface
│
├── static/
│   ├── style.css       # Interface styling
│   └── script.js       # Frontend functionality
│
├── pdfs/               # Local PDF document collection
├── lancedb/             # Generated vector database
│
├── .env.example         # Example environment configuration
├── .gitignore
└── README.md
```

The `pdfs/` and `lancedb/` directories are created or populated locally and are not intended to be committed to the repository.

## Requirements

To run the application, you need:

- Python 3.9 or later
- Ollama installed and running
- An accessible Ollama instance with a compatible chat model and embedding model
- Access to the configured Ollama API endpoints

The Ollama instance can run locally or on a remote server.

## Configuration

The connection to Ollama can be configured through environment variables.

Example `.env` configuration:

```env
OLLAMA_ENDPOINT=http://localhost:11434/api/chat
OLLAMA_EMBED_ENDPOINT=http://localhost:11434/api/embed
```

For remote Ollama instances, replace the endpoints with the appropriate server addresses.

## Running the Application

After installing the project dependencies and configuring the Ollama connection:

1. Place your PDF documents in the local `pdfs/` directory.
2. Start the Flask application:

```bash
python app.py
```

3. Open your browser and navigate to:

```text
http://127.0.0.1:5000
```

Alternatively, the chatbot can be started through the command-line interface:

```bash
rag-chatbot --pdf-dir pdfs --model llama3.1:70b
```

## Limitations

- The chatbot's answers depend on the quality and content of the provided documents.
- Retrieval quality depends on the embedding model and the configuration of the retrieval parameters.
- Language models may still generate incorrect or incomplete answers.
- The current version does not include a fully implemented PDF upload feature in the web interface. Documents must be provided through the local PDF directory.

The system is intended as an experimental and educational project rather than a production-ready application.

## Background

This project was developed with the support of Large Language Models during the implementation process. The generated code was reviewed, modified, extended and tested throughout development.

Particular attention was given to improving retrieval quality, handling complex multi-part questions and ensuring that generated answers remain grounded in the provided document context.

## Learning

Large Language Modules are indeed very powerful but without the proper know-how on the used programming languages and the way this project should work one would not be able to complete it. 
