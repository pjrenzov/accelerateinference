# Accelerate Inference

A three-page React, TypeScript, and Vite marketing website for adaptable artificial intelligence.

```sh
npm install
npm run dev -- --host 127.0.0.1
npm run build
```

## Pages

- `/` — the story: AI adapts to a company's workload, maintains its quality requirements, becomes more efficient, and creates model versions the company owns.
- `/product/` — the product: add a workload, ask the GPT plugin to integrate the model name and selected data events into a deployment repository, view signals and optimisation history, then download a model version or choose hosting.
- `/vision/` — the philosophy: context, learning from usage, quality, economics, privacy, and ownership.

All three pages are separate HTML entries in the production build. Navigation uses ordinary links and supports direct loads, reloads, and browser history. `/product/index.html` and `/vision/index.html` are supported as well.

## Design and motion

The dark interface uses off-white text, orange accents, and original SVG line drawings. Processor layers move with scroll, the adaptation diagram follows the story's chapters, and data traces move automatically while visible. The website respects the operating system's reduced-motion setting and includes a motion preference in the footer.

There are no playable demos, sliders, simulated approvals, or interactive model controls. The Product dashboard is a clearly labelled static illustration, not a connected application. The GPT integration is described on the marketing page; this repository does not implement the plugin or inference backend.

## Source

- `src/App.tsx` — pages, navigation, and static product illustrations.
- `src/TechnicalArt.tsx` — processor, adaptation, model, and hosting line drawings.
- `src/content.ts` — contact details, product answers, and Vision chapters.
- `src/styles.css` — visual system and responsive layouts.
- `index.html`, `product/index.html`, `vision/index.html` — page-specific titles and descriptions.

Contact: **paras@xgaming.club** — Paras Jadiya, CTO, XGaming.

Visual verification is recorded in `docs/validation.json`; version 3 screenshots are in `docs/previews/`. The preceding implementation is archived in `docs/previous/version-2-source.zip`. Previous GPT imagegen and Higgsfield source assets retain their provenance in `docs/asset-provenance.json`; this design uses live vector artwork.

## Vercel

The repository includes `vercel.json` with the Vite framework preset, `npm ci` installation, `npm run build`, and `dist` output. Node.js is pinned to 24.x. No environment variables are required for this marketing site.

Import the repository into Vercel with the project root set to this directory, or deploy from an authenticated terminal:

```sh
npx vercel login
npx vercel --prod
```

Home, Product, and Vision are separate HTML build entries. `trailingSlash` normalises `/product` and `/vision` to `/product/` and `/vision/`; no SPA catch-all rewrite is needed. `.vercelignore` excludes archived assets, screenshots, local agent configuration, and dependency folders from source uploads.
