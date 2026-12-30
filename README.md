# VideoRAG

**Ask questions about your videos using Retrieval-Augmented Generation (RAG).**

VideoRAG is a video-based Retrieval-Augmented Generation system that transforms video content into searchable knowledge. It extracts audio, generates transcripts, creates timestamped text chunks, builds vector indexes, and uses semantic retrieval to answer natural-language questions grounded in the video content.

The project combines **FastAPI, Whisper, Sentence Transformers, FAISS, Ollama, and the Model Context Protocol (MCP)** to provide both a web-based interface and AI assistant integration.

**GitHub:** https://github.com/shrey239/VideoRAG

---

## Features

- **Video Processing:** Extracts audio from uploaded video files using FFmpeg.
- **Automatic Transcription:** Converts audio into text using OpenAI Whisper.
- **Timestamped Chunking:** Splits transcripts into smaller, overlapping segments while preserving timestamps.
- **Semantic Embeddings:** Generates vector embeddings using Sentence Transformers.
- **Vector Search:** Uses FAISS for efficient similarity-based retrieval.
- **Context-Aware Q&A:** Retrieves relevant video segments and generates answers using Ollama.
- **Evidence-Based Responses:** Selects relevant evidence and provides associated video timestamps.
- **Video Library:** Maintains a searchable library of processed videos.
- **Duplicate Detection:** Uses SHA-256 hashing to identify previously uploaded videos.
- **Web Interface:** Provides an interface for uploading videos, browsing the library, and interacting with video content.
- **MCP Integration:** Exposes video processing, retrieval, and question-answering capabilities through 13 MCP tools.

---

## Architecture

```mermaid
flowchart TD
    A[Video Upload] --> B[FastAPI Backend]
    B --> C[FFmpeg Audio Extraction]
    C --> D[Whisper Transcription]
    D --> E[Timestamped Text Chunking]
    E --> F[Sentence Transformers]
    F --> G[FAISS Vector Index]
    G --> H[Semantic Retrieval]
    H --> I[Evidence Selection]
    I --> J[Ollama LLM]
    J --> K[Context-Aware Answer]

    L[Web Frontend] --> B
    M[MCP Client] --> N[MCP Server]
    N --> B
```

### Processing Pipeline

1. A user uploads a video through the web interface.
2. The backend extracts its audio using FFmpeg.
3. Whisper transcribes the extracted audio.
4. The transcript is divided into timestamped, overlapping chunks.
5. Sentence Transformers generates embeddings for the chunks.
6. FAISS stores the embeddings for similarity-based retrieval.
7. A user submits a natural-language question.
8. The retrieval pipeline identifies relevant video segments.
9. Evidence selection identifies the most relevant context.
10. Ollama generates an answer using the retrieved evidence.

---

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Frontend | HTML, CSS, JavaScript |
| Audio Extraction | FFmpeg |
| Speech Recognition | OpenAI Whisper |
| Embeddings | Sentence Transformers |
| Vector Database | FAISS |
| Language Model | Ollama |
| API Communication | REST |
| AI Tool Integration | Model Context Protocol (MCP) |
| Metadata Storage | SQLite |

---

## MCP Integration

VideoRAG includes an MCP server that exposes the application's functionality to compatible AI assistants and MCP clients.

The MCP server communicates with the FastAPI backend through HTTP APIs and provides tools for interacting with the video library.

### Available MCP Tools

| Category | MCP Tools |
|---|---|
| Video Library | `list_videos`, `get_video_details` |
| Search | `search_video`, `search_all_videos` |
| Question Answering | `ask_video` |
| Transcript and Snippets | `get_video_transcript`, `list_video_snippets` |
| Processing | `ingest_video`, `transcribe_video`, `chunk_video`, `index_video`, `process_video` |
| Management | `delete_video` |

These tools allow compatible AI assistants to search video content, retrieve transcripts, inspect relevant snippets, process videos, and answer questions about indexed videos.

Video uploads are currently handled through the web interface.

### MCP Configuration

The MCP server connects to the FastAPI backend using the `VIDEORAG_API_URL` environment variable.

The default backend URL is:

```text
http://127.0.0.1:8000
```

The backend must be running for MCP tools to communicate with the application.

---

## Prerequisites

The following components are required to run VideoRAG:

- Python 3.10 or later
- FFmpeg and FFprobe
- Ollama
- An Ollama-compatible language model (default: `llama3.2:3b`)

---

## Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/shrey239/VideoRAG.git
cd VideoRAG
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
source venv/bin/activate
```

### 3. Install Backend Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Ollama

Ensure Ollama is running and the configured model is available.

```bash
ollama pull llama3.2:3b
```

The model can be changed using the `OLLAMA_MODEL` environment variable.

### 5. Start the FastAPI Backend

```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The application will be available at:

```text
http://127.0.0.1:8000
```

Interactive API documentation is available at:

```text
http://127.0.0.1:8000/docs
```

---

## MCP Server Setup

The MCP server has its own dependency file.

Install the MCP dependencies in a separate virtual environment:

```bash
pip install -r requirements-mcp.txt
```

Configure the MCP server in your preferred MCP-compatible client, using the project's `mcp_server/server.py` entry point.

Set `VIDEORAG_API_URL` if your FastAPI backend runs at an address other than the default:

```text
http://127.0.0.1:8000
```

Keep the FastAPI backend running while using the MCP tools.

---

## Data Storage

VideoRAG maintains its generated data locally.

The `data/` directory is used for application-generated assets, including:

- Uploaded videos
- Extracted audio
- Transcripts
- Timestamped chunks
- FAISS indexes and metadata
- Video snippets and thumbnails
- Application database

Generated data and local media files are excluded from version control through `.gitignore`.

---

## Project Structure

```text
VideoRAG/
│
├── app/
│   ├── api/
│   │   └── video_routes.py
│   │
│   ├── models/
│   │   └── schemas.py
│   │
│   ├── services/
│   │   ├── chunking_service.py
│   │   ├── database_service.py
│   │   ├── embedding_service.py
│   │   ├── evidence_service.py
│   │   ├── faiss_service.py
│   │   ├── indexing_service.py
│   │   ├── llm_service.py
│   │   ├── retrieval_service.py
│   │   ├── snippet_service.py
│   │   ├── transcription_service.py
│   │   ├── video_processing_service.py
│   │   └── video_service.py
│   │
│   ├── config.py
│   └── main.py
│
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── app.js
│
├── mcp_server/
│   └── server.py
│
├── data/
│   └── .gitkeep
│
├── requirements.txt
├── requirements-mcp.txt
└── .gitignore
```

---

## Future Enhancements

Potential areas for further development include:

- Support for additional video and audio formats.
- Improved retrieval and evidence-ranking strategies.
- Multi-video contextual question answering.
- Additional MCP capabilities and integrations.
- Enhanced metadata filtering and search.
- Improved scalability for larger video libraries.

---

## License

No license has been specified yet. Please check the repository for licensing terms before using, modifying, or redistributing this project.

---

**Built with Python, FastAPI, FAISS, Whisper, Ollama, and MCP.**
