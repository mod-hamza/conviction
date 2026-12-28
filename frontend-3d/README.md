# Conviction 3D

The website at <https://conviction.itshamza.me>: a Next.js, React and Three.js presentation of the frozen Conviction experiment. Historical prices, simulated trades. No broker, remote data calls or credentials. It only displays results. The Python project in the parent folder computes them.

## Run locally

Use Node 22.12+ and npm. From this directory run `npm ci`, `npm run build`, then `npm start`. The server listens on http://127.0.0.1:3210. For development use `npm run dev` instead of the production server. Stop the current server before launching another on the same port.

## Explore

- **/** — eight interactive chapters. Use the arrow keys, chapter menu, progress bar, wheel on desktop or swipe on mobile. Drag Vic and release to see him spring back. In Five signals, tap a token or choose the corresponding label. In The trade, reveal the outcome. On Proof, plant a bug.
- **Guided tour** — plays the audio from the provided 75-second competition film and advances the 3D story at the narration cues. Manual chapter navigation ends the tour. The footer pause button controls scene motion. The experience respects reduced-motion preferences. An illustrated fallback appears if WebGL is unavailable.
- **/lab** — 2,509 daily decisions, risk, monthly performance, 39 closed trades and date replay. One-factor removal results are the published development and validation comparisons. The lab displays frozen results and does not run arbitrary new backtests.
- **/proof** — five historical cutoffs with the original rules and two deliberately incorrect variants. The three paths for each case are precomputed by the original Python research functions.
- **/video** — the original captioned competition film. **/one-page.pdf** — the original one-page summary.

## Research provenance

The data snapshot was exported from commit 8588868 of this repository. The website itself needs only this folder. To rebuild the exports, use the Python environment from the parent folder and run `python scripts/archive.py` and `python scripts/proof.py` here. Recheck the story text and chapter candles against the source if the snapshot changes. The original backtest is the source of truth for trading logic. No live paper trading is exposed here.

## Checks

Run `npx playwright install chromium` once, or set PW_BIN to a compatible Chromium binary. With the production server running, run `npm test`. The smoke checks exercise navigation, WebGL scenes, the tour controls, date replay, proof experiments, factor switches, trade filters, video playback and screen widths. Screenshots go to qa/. The browser needs WebGL2 for the full 3D test. In an environment without a GPU, Chromium can use SwiftShader.

## Publish

Every page is static, so the live site is plain files behind nginx, with no Node server:

1. `npm run build`
2. `bash deploy/static.sh <new folder>` collects the pages and assets.
3. Serve that folder with [deploy/nginx.conf](deploy/nginx.conf).

This is done by hand. A push to GitHub does not change the live 3D site. The script in the parent `deploy/` folder only updates the separate Python dashboard.

## Files

- app/page.jsx handles chapter state, input and the guided audio timeline.
- scene/vic.js adapts the supplied film character to a persistent WebGL renderer.
- scene/stage.js handles the camera, lighting, animation loop, pointer tracking and particles.
- scene/chapters.js builds the interactive geometry, including the 1,000 instances in the timing comparison.
- public/archive.json and data/proof.json are generated offline. The provided video, Vic artwork and PDF are local.
- Local DM Sans, Space Grotesk and Caveat fonts are distributed with their license texts.

