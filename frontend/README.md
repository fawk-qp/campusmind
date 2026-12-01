# CampusMind frontend

React 19 and Vite single-page frontend for the CampusMind API.

## Development

Use Node.js 20 or newer. From this directory:

```bash
npm ci
npm run dev
```

Vite listens on `http://127.0.0.1:5173`. Run the FastAPI backend separately as described in the repository root README; the Vite configuration does not provide an API proxy.

## Verification and production build

```bash
npm run lint
npm run build
```

The optimized static bundle is written to `dist/`, which is ignored by Git. Use `npm run preview` for a local preview of that build.
