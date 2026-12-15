# RAG Chatbot

A Retrieval-Augmented Generation (RAG) chatbot built with Python, Ollama and LanceDB. The application allows users to ask questions about information contained in a collection of PDF documents through a web-based chat interface.

The chatbot retrieves relevant passages from the provided documents and uses a Large Language Model (LLM) to generate context-based answers. Its purpose is to make information from extensive documents easier to access and understand.

> **Note:** This is an unofficial student project. It is not affiliated with, endorsed by or operated by Kiel University (CAU Kiel). The university documents used during development are **not** part of this repository. One can look them up under this link: https://www.uni-kiel.de/gf-praesidium/de/recht/interne-regelwerke

## Project Overview

This project was originally developed as part of a Bachelor's project in Business Information Systems at the University of Kiel, Germany. Because of this the documentation in the code and the example questions are in German.

The initial use case was to develop an AI-powered assistant capable of answering questions about university regulations, guidelines, statutes and other official documents. The goal was to reduce the effort required to search through lengthy and sometimes complex documents.

The resulting application is designed to be adaptable to other document collections and use cases.

See [SCREENSHOTS.md](docs/SCREENSHOTS.md) for screenshots of usage in the web interface.

## Features

- **Retrieval-Augmented Generation (RAG):** Generates answers based on information retrieved from the provided PDF documents.
- **PDF Processing:** Extracts text from PDF files and divides it into smaller, overlapping text segments (chunks).
- **Vector Database:** Uses LanceDB to store document chunks and their embeddings for semantic similarity search.
- **Ollama Integration:** Connects to Ollama for language generation and text embeddings.
- **Multi-Query Retrieval:** Breaks down complex questions into smaller sub-questions to improve information retrieval.
- **Context-Aware Conversations:** Uses previous messages to understand follow-up questions.
- **Web Interface:** Provides a browser-based chat interface built with HTML, CSS and JavaScript, including a chat history sidebar.
- **Command-Line Interface:** Allows the chatbot to be used directly through the terminal.

## How It Works

The application follows a RAG workflow consisting of several steps:

1. **Document Processing:** PDF documents are loaded and their text is extracted.
2. **Text Chunking:** The extracted text is divided into smaller, overlapping sections to preserve relevant context.
3. **Embedding Generation:** Ollama generates vector embeddings for each text segment.
4. **Vector Storage:** The embeddings and corresponding text passages are stored in LanceDB.
5. **Query Processing:** When a user submits a question, the system analyses it and can break complex questions into multiple sub-queries.
6. **Information Retrieval:** LanceDB searches for relevant document passages using vector similarity.
7. **Answer Generation:** The retrieved passages are provided as context to the LLM through Ollama, which generates a response based on the available information.

The system prompt instructs the language model to rely exclusively on the retrieved document context and to avoid introducing information from its own knowledge.

## Technology Stack

| Technology | Purpose |
|------------|---------|
| Python | Core application logic |
| Flask | Backend and web server |
| Ollama | LLM inference and embedding generation |
| LanceDB | Vector database |
| PyPDF2 | PDF text extraction |
| NumPy | Numerical operations and vector processing |
| HTML / CSS / JavaScript | Web interface |

## Project Structure

```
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
├── pdfs/               # Local PDF document collection (not committed)
├── lancedb/            # Generated vector database (not committed)
│
├── .env.example        # Example environment configuration
├── .gitignore
├── LICENSE
└── README.md
```

The `pdfs/` and `lancedb/` directories are created or populated locally and are not part of the repository.

## Requirements

- Python 3.9 or later
- [Ollama](https://ollama.com), installed and running (locally or on a remote server)
- A chat model and an embedding model available in Ollama:
  - Chat model: `llama3.1:70b` (default in this project; any other Ollama chat model can be passed via `--model`)
  - Embedding model: `bge-m3` (1024 dimensions)

 While researching and creating this project there were a few models examined and the llama3.1:70b turned out to be the best one for this specific use case.

## Installation

```bash
# 1. Clone the repository
git clone https://github.com/finiaKock/RAG-Chatbot.git
cd RAG-Chatbot

# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install the dependencies
pip install -e .

# 4. Download the models in Ollama
ollama pull bge-m3
ollama pull llama3.1:70b
```

## Configuration

The connection to Ollama is configured through environment variables. Copy the example file and adjust it if needed:

```bash
cp .env.example .env
```

Example `.env` configuration:

```
OLLAMA_ENDPOINT=http://localhost:11434/api/chat
OLLAMA_EMBED_ENDPOINT=http://localhost:11434/api/embed
```

For remote Ollama instances, replace the endpoints with the appropriate server addresses. The `.env` file is listed in `.gitignore` and must never be committed.

## Running the Application

1. Place your PDF documents in the local `pdfs/` directory.
2. Start the Flask application:

   ```bash
   python app.py
   ```

   On the first start, all PDFs are chunked and embedded. This can take a while depending on the number of documents.

3. Open your browser and navigate to:

   ```
   http://127.0.0.1:5000
   ```

Alternatively, the chatbot can be started through the command-line interface:

```bash
rag-chatbot --pdf-dir pdfs --model llama3.1:70b
```

## Limitations

- The chatbot's answers depend on the quality and content of the provided documents.
- Retrieval quality depends on the embedding model and the configuration of the retrieval parameters (chunk size, overlap, top-k, similarity threshold).
    - Although this has been tested with different values for all of these categories the quality of the answer might differ if the llm or embedding model is being changed.
- Language models may still generate incorrect or incomplete answers.
- The PDF upload button in the web interface is not fully implemented: uploaded files are indexed, but the feature was not completed due to the lack of time. Documents should be provided through the local `pdfs/` directory.
- The system is intended as an experimental and educational project rather than a production-ready application.

## Background

This project was developed with the support of Large Language Models during the implementation process. The generated code had to be reviewed, modified, extended and tested throughout development.

Particular attention was given to improving retrieval quality, handling complex multi-part questions and ensuring that generated answers remain grounded in the provided document context.

## Lessons Learned

Large Language Models are very powerful, but without the necessary know-how about the programming languages used and about how a RAG system works, this project could not have been completed. LLM support is a great time saver as long as the generated output is questioned critically, tested thoroughly and corrected where necessary.

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
