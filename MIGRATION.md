# Migration plan: the site grows a build step

Approved by Craig in chat, Dec 4, 2026. The driver is the third
wall in VISION.md: the site is headed for a page per person and
per race, plus interactive visualizations, and hand-written
pages that fetch JSON cannot carry that. The data layer does
not move: pins, translation, exporters, and the money rules are
untouched by every phase below.

## Target stack

- **Astro + TypeScript** for the site, in a new `site/` folder.
  Pages are pre-rendered at build time; interactivity is added
  as **React islands** only where a page earns it.
- **Exported JSON stays the contract** between the pipeline and
  the site, now with TypeScript types validated at build time,
  so a renamed exporter field fails the build instead of
  breaking a page silently.
- **Cloudflare Pages** hosts it: free, unlimited static
  bandwidth, a preview URL per branch. GitHub Pages serves the
  current site until cutover.
- **Later, when triggered, not now:** a Neon Postgres database
  loaded from the same pins (the data model is already the
  schema), and Cloudflare Workers for the first feature that
  needs a server. Vercel is avoided: its free tier bars
  commercial use, and this project may one day take money.

## Phases

1. **This plan.** MIGRATION.md in the repo, the decision noted
   in VISION.md. Nothing else changes.
2. **The spike.** On a branch: scaffold `site/`, rebuild only
   the receipt home page from the existing JSONs, deploy a
   Cloudflare preview, judge it on a phone against the live
   site. Gate: if it does not feel right, stop here.
   (Done Dec 4, 2026.)
3. **Foundations.** Types for every exported JSON, shared
   components (layout, party badge, pills, money formatting
   with tests mirroring the Python rules), the site build and
   typecheck in CI beside ruff, mypy, and pytest, and a
   Playwright smoke test over the built pages. Content-hashed
   asset names replace the `?v=` stamps. (Done Dec 4, 2026.)
4. **Page by page**, easiest first: data and methodology, then
   results, then the roster. Copy ports word for word; any
   wording change is its own step with Craig's approval.
   Amended Dec 4: the roster ports as an Astro page with a
   vanilla script, not a React island (the Michigan primaries
   filter proved the pattern; React is reserved for the
   visualizations, where its ecosystem matters), and generated
   candidate pages are deferred until a per-candidate address
   is actually needed for linking or the voter guide.
   (Done Dec 4, 2026.)
5. **Cutover.** Cloudflare Pages becomes production, the old
   pages and the asset-stamp rule retire, README and VISION
   update in the same commit. Until this phase the live site is
   untouched, and cutover is a hosting switch that can flip
   back. (Done Dec 4, 2026.)

## Rules for the migration itself

- One phase step per commit, as always.
- The exporters' byte-identical regeneration gate stays in
  force throughout; the pipeline's output is the spike's input,
  not its project.
- Every migrated page is verified against the live page's
  numbers before it replaces anything.
