# Web Development Journey

I started with state in a React component, then connected a dashboard to an API and built a full-stack store. A separate FastAPI project explores how to expose a blockchain over HTTP.

## Projects

| Project | What I explored |
| --- | --- |
| [Taskly](01-react-fundamentals/taskly/) | Manage a task list and filter completed items with React and Vite. |
| [GitHub Dashboard](02-api-integration/github-dashboard/) | Explore GitHub profiles and repositories through a React interface. |
| [Maison de Parfum](03-fullstack-projects/maison-de-parfum/) | Follow an order from a React storefront to Spring Boot, PostgreSQL and Stripe. [Live demo](https://maison-de-parfum-three.vercel.app/) |
| [Blockchain API](04-backend-apis/blockchain/) | Build and validate a small chain of blocks through a Python FastAPI service. |
| [DocuMind AI](05-ai-applications/documind-ai/) | Ask questions about PDFs with React, FastAPI, local semantic search and page-level citations. |

## Getting started

Each folder is an independent project. Open the project link above for its README, prerequisites and configuration. Run commands from that project folder.

For Taskly and GitHub Dashboard, install Node.js 24 and run the following in the app folder.

```sh
npm ci
npm run dev
```

Maison de Parfum has separate frontend and backend services. The Blockchain API runs independently with Python.

DocuMind AI runs with Docker Compose. See its [setup guide](05-ai-applications/documind-ai/#quick-start) for the local embedding model and Groq Free configuration.

## More projects

[Spring Boot](https://github.com/ahmadagha-at/spring-boot-journey) · [Docker](https://github.com/ahmadagha-at/docker) · [AI Engineering](https://github.com/ahmadagha-at/ai-engineering-journey)
