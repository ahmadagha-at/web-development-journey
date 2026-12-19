# DocuMind AI delivery plan

| Milestone | Branch | Deliverable and checks |
| --- | --- | --- |
| 1. Contract | feat/documind-ai | Isolated worktrees, data model, configuration and reproducible build |
| 2a. Document API | feat/documind-api | PDF validation, page extraction, CRUD and durable chat with REST tests |
| 2b. Grounding | feat/documind-rag | Local embedding, page-aware retrieval, Groq evidence selection and negative tests |
| 2c. Workspace | feat/documind-ui | Responsive React client, dark mode and linked PDF sources |
| 3. Integration | feat/documind-ai | Inspect each diff, merge scoped commits and test the combined services |
| 4. Release | main | Verify Docker startup, document installation and confirm the remote tree |

## Shared contract

Same-origin /api: GET /documents -> Document[], POST /documents multipart repeated 'files' -> Document[] 201, DELETE /documents/{id} 204, GET /documents/{id}/file PDF, GET /chat -> Turn[], POST /chat JSON {question:string} -> Turn, DELETE /chat 204, GET /health -> {status:"ok",configured:boolean}. Document={id:string,filename:string,pages:number,created_at:string}; Turn={id:string,question:string,answer:string,sources:Source[],created_at:string}; Source={document_id:string,filename:string,page:number,excerpt:string}. ISO dates. Error {detail:string}.

The API stores uploaded files and chat locally. The index retains page boundaries. The answer layer must return only evidence found in retrieved text or the exact German fallback. No model fallback or paid upgrade is allowed. Live Groq verification requires a user-provided free-tier credential.
