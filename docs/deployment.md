# Deployment

1. Copy `.env.example` to `.env`.
2. Keep `AGENT_USE_LLM=false` for offline demos or set it to `true` after adding `DEEPSEEK_API_KEY`.
3. Run `docker compose up --build`.
4. Visit backend `http://localhost:8000` and frontend `http://localhost:5173`.

The backend uses SQLite by default and can be pointed at PostgreSQL by changing `DATABASE_URL`.

