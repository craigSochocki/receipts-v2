# Cutover and cleanup plan

The new app (`/receipts/app`) becomes the public site, and what it
replaces is cleared out. Written Dec 8, 2026.

**Status: partly flipped Dec 9, 2026 (Craig asked for the landing page now, ahead of the gate).** The home page `/` is the app's two
front doors, with a header nav and an "Older pages" footer line; the receipt front page moved to `/receipt`; `AppLayout` lost
its noindex and preview tag; `/receipts/app` redirects to `/` (`site/public/_redirects`). The app's other pages stay under
`/receipts/app/*` (decision 3's move to the root, the hidden previews, the prototype and the cleanup are not done), and the
gate boxes below are not ticked. **Otherwise waiting.** Nothing below runs until every roadmap step is
merged and Craig says yes to that exact step. Each step is its own
small pull request, merged under the rules in `AGENTS.md`.

## Gate: before cutover

- [x] Incoming Congress step (PRs 24 to 43)
- [ ] Votes step
- [ ] Polls and funders step
- [ ] Step 4: the live layer
- [ ] Step 5: promises, challengers and forecasts
- [ ] No app page shows a placeholder label or placeholder figures
- [ ] Craig has checked every app screen on his phone
- [ ] The nightly pipeline ran green on master the night before

The full audit of app, codebase, architecture and design comes after
public launch and is not a gate.

## Decisions (Craig's)

All six decided by Craig on Dec 7, 2026.

1. **Home page.** Does the app replace the receipt front page?
   (SPEC.md open question 1.) **Decided Dec 7 (Craig): yes, the
   app's two front doors become the home page.**
2. **Old pages.** Candidates, Results, Methodology and Data sources:
   keep as they are, fold into the app, or retire. SPEC.md requires a
   Methodology page that publishes every formula, so one survives in
   some form. **Decided Dec 7 (Craig): keep Methodology and Data
   sources, linked from the app; retire Candidates and Results.**
3. **Address.** Does the app move to `/`, or stay at `/receipts/app`?
   **Decided Dec 7 (Craig): move to the root (home at `/`, story at
   `/story` and so on); `/receipts/app/*` redirects there.**
4. **Hidden previews** the app now covers (`/receipts/member`,
   `/receipts/preview`, `/receipts/congress`, `/receipts/votes`):
   remove with redirects into the app, or keep. **Decided Dec 7
   (Craig): remove, each redirecting to the app's own screen.**
5. **Prototype** at `/prototype/`: remove, or keep as a design record.
   **Decided Dec 7 (Craig): "Once it has been fully realized we can
   cut it." Removed after cutover, once every flow it demos is live
   in the app.**
6. **v1** (github.com/craigSochocki/the-receipts): keep live as the
   reference, or archive the repo and take its site down.
   **Decided Dec 7 (Craig): keep it live as the reference through the
   post-launch audit.**

## What exists today (Dec 8)

| Thing | Where | Visible how |
| --- | --- | --- |
| New app | `site/src/pages/receipts/app*`, `AppLayout.astro` | noindex, "Preview · not public yet" tag, footer link |
| Receipt front page | `site/src/pages/index.astro`, `ReceiptFooter.astro` | public home page |
| Old pages | `candidates`, `results`, `methodology`, `data` `.astro`, `roster.json.ts`, `vocabularies.json.ts` | public, read `docs/*.json` |
| Hidden previews | `site/src/pages/receipts/{member,preview,congress,votes}.astro` | noindex, footer "Previews, hidden" line (`rel="nofollow"`) |
| Review queue | `site/src/pages/receipts/review.astro` | noindex admin page, footer preview link; stays outside the app and isn't one of decision 4's previews |
| Prototype | `site/public/prototype/` | noindex, footer link, README paragraph |
| Exporters | `pipeline/exporters/`, `docs/*.json` | feed the old pages; `checks.yml` reruns them and fails on a diff |
| Daily and weekly refresh | `refresh.yml`, `refresh-pas2.yml` | refresh the committed pins and rerun the exporters |
| Match review | `match-review.yml`, `MATCHER.md`, `data/results/` | matcher for the old results page |
| Scratch branches | `claude/diagnose-summary-duplicates`, `claude/rerun-duplicate-fix`, `claude/check-earmarks` | no open PRs |
| Done plans | `MIGRATION.md`, `docs/plans/` | records |

There is no `robots.txt`, sitemap or `_redirects` file yet.

## Cutover, in order

1. **Gate check.** Every box above ticked; no PR.
2. **Prep PR** (site checks only). Build the app's pages at the root
   beside the receipt pages they will replace, still noindex, and add
   `site/public/_redirects` from `/receipts/app/*` to the root
   addresses. The live home page doesn't change yet.
3. **Flip PR**, one PR so one revert undoes it:
   - the app's two front doors become the home page (decision 1);
   - drop `noindex` and the preview tag from `AppLayout.astro`;
   - replace the footer's "Previews, hidden" line with the public nav;
     keep a way for Craig to reach `/receipts/review`;
   - README status, SPEC.md site map and VISION.md updated in the
     same PR.
4. **After deploy.** Cloudflare Pages deploy green; `/data/latest`
   serves; Craig checks the home page, story, verdict, explore and a
   member page on his phone.

Proposed, not asked for (flagged): a `robots.txt` and a sitemap in
the flip PR so search engines find the public pages.

## Rollback

Cutover touches only the site. R2 snapshots, the nightly pipeline and
the data are unchanged, so there is no data rollback.

1. In Cloudflare Pages, roll production back to the deployment
   before the flip (immediate).
2. Revert the flip PR on master so the next push doesn't redeploy it.

Cleanup waits at least one week after the flip (proposed, flagged),
so a rollback still has the old pages to land on.

## Cleanup after cutover

Each item is its own PR, opened only after Craig's yes to it. Before
removing anything, check that nothing else reads it.

1. **Hidden previews** (decision 4): pages, their `site/src/lib`
   modules and tests, Playwright specs, redirects into the app.
2. **Prototype** (decision 5), once every flow it demos is live in
   the app: `site/public/prototype/`, its footer link, the README
   paragraph.
3. **Candidates and Results** (decision 2): the two pages, the
   receipt front page, their components (`Leaderboard`,
   `PaidOffList`, `ReceiptFooter` and the rest) and specs, with
   redirects into the app. Methodology and Data sources stay.
4. **Exporters.** Data sources still reads `docs/*.json`, so the
   exporters stay until that page reads the snapshot instead (its
   own change, after cutover). Then, once nothing reads them:
   `pipeline/exporters/`, `docs/*.json`, the exporter rerun in
   `checks.yml`, `refresh.yml`, `refresh-pas2.yml`, and the committed
   pins under `data/fec/2026/` once nothing reads them. This touches
   `pipeline/`, so it gets the nightly dry run on real FEC data before
   Craig is asked to merge.
5. **Matcher**: `match-review.yml`, `MATCHER.md`, `data/results/`,
   if the app's results come only from the nightly pipeline.
6. **Branches**: delete the three scratch branches above after
   checking none holds unmerged work Craig wants.
7. **Docs**: README rewritten for the app; SPEC.md's build path and
   open questions trimmed to what's still open; `MIGRATION.md` and
   this file kept as records.
8. **v1** (decision 6) stays live through the post-launch audit;
   archiving it afterward is Craig's call and his action on GitHub.
