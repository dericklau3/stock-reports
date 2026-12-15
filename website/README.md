# Stock Reports Website

This Astro site renders the Markdown research files under `../research/COMPANIES`.

## Local Development

```bash
bun install
bun run dev
```

## Build

```bash
bun run test
bun run build
```

The build script regenerates `src/data/report-index.json` before Astro renders the static site.

## Adding or removing stock reports

- The only source of truth for published stocks is `research/COMPANIES/<SYMBOL>/deep-research/*.md`.
- Add, update, remove, or restore a report directory without editing a stock list or test expectations. The generated report index drives the home page, stock routes and valuation overview.
- Earnings metadata is optional: add verified entries to `src/data/earnings-q3-2026.json` when available. Missing entries render as 待核实; entries for stocks without a report are not shown. Never invent dates.
- Missing or unquantified scenario prices render as 待量化.
- Tests validate supplied data, generic index behavior and fixed synthetic regression fixtures instead of a hard-coded stock roster or today's financial dates. The library can be empty.
- Run `bun run test` and `bun run build` before publishing. Do not edit tests solely to add or remove a ticker.
