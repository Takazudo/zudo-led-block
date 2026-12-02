# ZUDO_DEPS_PINS

Provenance for artifacts vendored or generated from first-party (Takazudo/zudolab) upstreams.
Updated by `/dev-bump-zudo-deps` on every sync — keep `pinned:` accurate.

## create-zudo-doc

- repo: zudolab/zudo-doc
- what: doc-site host scaffold, copied with the `doc/` host-glue lines (chrome bindings import,
  islands seed import, `@takazudo/zudo-circuit-doc/styles.css` import) layered on top — see
  `circuit/WORKFLOW.md` and this project's own `zfb.config.ts`/`chrome-bindings.tsx` for what was
  added beyond the scaffold
- files: `doc/pages/docs/[[...slug]].tsx`, `doc/pages/index.tsx`, `doc/tsconfig.json`,
  `doc/src/styles/global.css` (the Wind CSS import chain; the `:root` override slot is empty
  by design), `doc/scripts/check-links.js`
- source: `packages/create-zudo-doc/templates/base/{pages/docs/[[...slug]].tsx,pages/index.tsx,tsconfig.json,src/styles/global.css,scripts/check-links.js}`
  (generated from the published CLI with `--yes --lang ja --doc-history --no-install`)
- track: releases
- pinned: 9177d6322bc32d17d0084b2e09bd60d2643245e3 (create-zudo-doc@15.0.2 npm gitHead)
- updated: 2026-12-02
- sync: run `create-zudo-doc@15.0.2` into a scratch dir and diff its project output against the
  files listed above; `/dev-bump-zudo-deps` performs the upstream-scaffold parity check (#24) the
  same way
- notes: `doc/scripts/check-links.js` is byte-identical to upstream — it resolves paths from
  `process.cwd()`, so this project's root `check:site` script invokes doc's own `check:links`
  script with pnpm's `--dir doc` flag (cwd becomes `doc/`) rather than pointing `node` at the
  script's path from the project root, to keep the vendored file unmodified.
  `doc/pages/docs/[[...slug]].tsx` carries one added line beyond the upstream docHistory-patched
  stub: `import "../lib/_circuit-doc-islands";` (ADR-016). `doc/src/styles/global.css` has one
  added `@import "@takazudo/zudo-circuit-doc/styles.css";` line after the upstream
  `@takazudo/zudo-doc/features.css` import (ADR-015). Re-apply both after any re-copy.

## zfb family (registry-pinned, not vendored)

- repo: Takazudo/zudo-front-builder
- what: `@takazudo/zfb`, `@takazudo/zfb-runtime`, `@takazudo/zfb-md-wasm` — exact-pinned
  `dependencies` in `doc/package.json` (ADR-003), not a file copy; `/dev-bump-zudo-deps`'s
  registry-dep resolver already tracks these. This entry exists only so a `ZUDO_DEPS_PINS.md`
  sweep surfaces the aligned engine family instead of silently skipping it.
- files: `doc/package.json`
- source: n/a (registry release, not a vendored file copy)
- track: releases
- pinned: 8.1.3
- updated: 2026-12-02
- sync: bump `doc/package.json` (registry dep edit), not a file sync
- notes: keep the three engine packages aligned. zudo-doc/history-server/create-zudo-doc are
  each published at 15.0.2. Circuit runtime 0.5.0 requires zudo-doc ^15.0.1 and ZFB ^8.1.2.
  The history server requires Node >=24. The project uses Node 24 LTS and pnpm 11.5.2.

## zudo-circuit-doc local patch

- repo: Takazudo/zudo-circuit-doc
- what: pnpm patch `patches/@takazudo__zudo-circuit-doc@0.5.0.patch` (registered in
  `pnpm-workspace.yaml` `patchedDependencies`): `lib/browser-smoke/chrome.js` polls `/json/list`
  until Chrome lists its page target (10 s bound) instead of reading it once, which raced on CI
  with "Chrome page target was not available"
- pinned: 0.5.0
- updated: 2026-12-02
- sync: compare the new published `lib/browser-smoke/chrome.js` before carrying the patch.
  The unpatched 0.5.0 file matches the unpatched 0.3.0 bytes and still reads the target
  list once. The unchanged patch applies to 0.5.0.
  zudo-doc 15 also emits canonical search URLs with a final slash when the host enables
  `trailingSlash`. The 0.5.0 scan and browser search assertions expect slashless paths;
  the patch compares the same record path after stripping one optional final slash.
