# DocuMind AI

Ask questions in a German-language workspace and verify each answer in the original PDF. DocuMind embeds documents locally, retrieves relevant passages and asks [GPT-OSS 120B on Groq](https://console.groq.com/docs/model/openai/gpt-oss-120b) to select evidence. Answers consist of validated quotations in the language of the source.

![The DocuMind workspace with PDF library, upload controls and document chat](docs/workspace.png)

## Quick start

Install Docker Desktop or Docker Engine with Docker Compose v2 or newer. Start Docker with Linux containers. The first build downloads Python dependencies, CPU PyTorch and a pinned multilingual embedding model. Allow several GB of disk space. Subsequent queries use the local model cache inside the image.

1. Clone the repository and enter this project.

   ```sh
   git clone https://github.com/ahmadagha-at/web-development-journey.git
   cd web-development-journey/05-ai-applications/documind-ai
   ```

2. Select an organization on the **Free** plan in [Groq Console](https://console.groq.com/). Check its [limits](https://console.groq.com/docs/rate-limits) and create a key under [API Keys](https://console.groq.com/keys). Keep paid billing disabled. The application cannot determine the billing plan associated with a key.
3. Copy `.env.example` to `.env` using `Copy-Item .env.example .env` in PowerShell or `cp .env.example .env` in a POSIX shell. Set `GROQ_API_KEY` in that local file. Alternatively, export the variable in the shell that starts Compose. The API reads it from the process environment. Never put it in React, an image build argument or Git.
4. Start both services from this folder.

   ```sh
   docker compose up --build -d --wait
   ```

Open [DocuMind](http://127.0.0.1:8080) or the [interactive API reference](http://127.0.0.1:8080/api/docs). Set `DOCUMIND_PORT` to change the host port. After changing the key, run `docker compose up -d --wait` again. Use `docker compose logs api` to diagnose startup issues and `docker compose down` to stop without removing data.

### Try it

Upload a text PDF containing “Die monatliche Miete liegt bei 740 Euro.” Ask “Wie hoch ist die Miete?” and follow the source link to its page. Then ask for a fact absent from the document. The expected reply is exactly

> In den bereitgestellten PDFs gibt es keine Antwort auf diese Frage.

Without a key, upload, indexing, PDF viewing and history still work. A question with no qualifying passages returns the fallback locally. Questions requiring Groq return a configuration error until a key is supplied. Provider failures and exhausted quotas return HTTP 503. There is no alternate paid model, automatic upgrade or automatic completion retry.

## Features and boundaries

- Upload several PDFs at once or drop them into the workspace. A failed batch is rolled back. Each file needs selectable text. Password-protected and image-only PDFs require preprocessing.
- The API accepts up to 10 files per batch, 20 MiB per file, 50 MiB total, 300 pages per file and two million extracted characters per batch.
- Ask a standalone question of up to 1,000 characters across all indexed PDFs. Each source contains the file name, excerpt and physical PDF page, counting from one. Printed page labels can differ.
- Filter the library by filename, review persisted chat, copy an answer, switch themes, clear history or remove a document. The filter only changes the list. Questions still search all PDFs. Removing a PDF removes its index entries and any turns that cite it. Clearing history keeps documents.
- The local workspace has one shared library and history. It is designed for one user on loopback with one API worker. There is no account isolation. Keep it off public networks.
- SQLite stores PDF bytes, metadata and turns. Chroma stores passages, page metadata and vectors. Both use the Compose volume `documents`. Groq receives the question and relevant text excerpts. Only upload documents whose contents you can share with that provider.

## Architecture

```mermaid
flowchart LR
    UI[React + TypeScript] -->|same origin| Web[NGINX]
    Web -->|/api| API[FastAPI]
    API -->|uploads| PDF[PyMuPDF]
    PDF -->|page chunks| Encoder[Sentence Transformers on CPU]
    API -->|question| Encoder
    Encoder -->|cosine search| Index[(ChromaDB)]
    Index -->|top passages| RAG[Evidence selection]
    RAG -->|question and passages| Groq[Groq GPT-OSS 120B]
    Groq -->|indices and quotes| Check[Verify against retrieved text]
    Check --> API
    API <--> DB[(SQLite)]
```

The [multilingual MiniLM model](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) embeds 64-word chunks with 16 words of overlap. Chunks never cross a page boundary. Retrieval ranks up to 18 passages and discards scores below 0.35 cosine similarity. It keeps the strongest four and favors additional documents when filling the last two slots. This threshold is a heuristic. The model can miss a passage or choose an irrelevant quote.

Groq returns a [strict JSON selection](https://console.groq.com/docs/structured-outputs) with up to four quotations. The backend verifies each index and exact substring against whitespace-normalized text. It derives file names and page numbers from the local index. Missing or unverifiable evidence triggers the fallback with no citations. Check the linked pages for context, especially negations, tables and multi-part questions. Chat history is for display and is never added to retrieval prompts.

## REST API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Read service status and key presence without disclosing the key |
| GET | `/api/documents` | List indexed PDFs, newest first |
| POST | `/api/documents` | Send multipart form data with repeated `files` fields, returns 201 |
| GET | `/api/documents/{id}/file` | View the original PDF, optionally append `#page=2` in the browser |
| DELETE | `/api/documents/{id}` | Delete the document, vectors and dependent turns, returns 204 |
| POST | `/api/chat` | Send `{"question":"Wie hoch ist die Miete?"}` and receive a turn with sources |
| GET | `/api/chat` | Retrieve turns in chronological order |
| DELETE | `/api/chat` | Clear the conversation, returns 204 |

## Development and verification

Run the offline backend suite from the project directory. The image build needs network access. The tests use no external completion API and require no Groq credentials.

```sh
docker build --target semantic-test -t documind-semantic backend
docker run --rm --network none documind-semantic
```

For a smaller suite without model weights, use the `test` build target. The semantic tests exercise real local embeddings and persistent Chroma. They simulate only the external HTTP completion for end-to-end question answering.

For the client, use Node.js 24 and a current npm 11 release.

```sh
cd frontend
npm ci
npm test
npm run build
npm run dev
```

Vite proxies `/api` to port 8000. To use it with the Docker backend, stop the running Compose stack and start `docker compose run --rm -p 127.0.0.1:8000:8000 api` from the project folder in a separate terminal. Keep a single API instance attached to the volume.

See the [development plan](PLAN.md) for milestones and the shared contract.
