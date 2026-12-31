# Frontend

## Run locally

Requires Node.js 20+ and pnpm. From this directory:

```sh
pnpm install
```

Copy `.env.example` to `.env` and set `VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, and `VITE_SUPABASE_ANON_KEY`. Then start Vite:

```sh
pnpm dev
```

Open the local URL printed by Vite (usually `http://localhost:5173`).

## Checks

```sh
pnpm lint
pnpm build
```

Use pnpm for dependency changes. Never put Supabase service-role keys or database credentials in frontend environment variables; `VITE_` values are exposed to the browser.
