# Licenses of what we ship

Scanned 1 December 2026 from `main` at `0829cd9`: every Python package installed from
`requirements.txt` (70, direct and transitive), every npm package in
`frontend/package-lock.json` (123, of which 115 install on Linux), the fonts, icons and images
in the repository, and a search for code copied from elsewhere. Not legal advice.

**Bottom line.** Nothing we ship is under GPL, AGPL, LGPL or SSPL, and every package has a
license. Two need a note: `certifi` (MPL-2.0, used unmodified) and `caniuse-lite` (CC-BY-4.0,
data used at build time). Both fonts are under the SIL Open Font License; Figtree's license
text wasn't served with the font, and now is. CI fails on any new package whose license isn't on
the allowed list.

## The rule CI enforces

`scripts/check_licenses.py` runs in both CI jobs, after `pip install` and after `npm ci`.

- **Allowed:** MIT, MIT-0, ISC, 0BSD, BSD-2-Clause, BSD-3-Clause, Apache-2.0, PSF-2.0,
  Python-2.0, BlueOak-1.0.0, Unlicense, CC0-1.0, Zlib. For "A OR B", one side on the list is
  enough; for "A AND B", both must be.
- **Fails:** anything else, including copyleft (GPL, AGPL, LGPL, MPL, SSPL, EUPL), no license, or
  "see license file".
- **Exceptions** are named in the script with the license we agreed to. If an excepted package
  changes license, CI fails again.

To accept a new package that fails, add it to `EXCEPTIONS` with the reason, and add a row here.

| Exception | License | Why it's fine |
| --- | --- | --- |
| `certifi` (Python, via `httpx`) | MPL-2.0 | Mozilla's list of trusted certificate authorities. MPL obligations attach only to files we change and distribute. We change none, and the API runs on our server; nothing is distributed |
| `caniuse-lite` (npm, via Next.js and the CSS build) | CC-BY-4.0 | Browser-support data read at build time. CC-BY asks for credit: "Browser data from caniuse.com by Alexis Deveria, CC BY 4.0." This line is that credit |

Python packages aren't pinned (`requirements.txt` uses `>=`), so the exact versions change
with each install. The gate runs on every install CI does, which is what keeps that safe.

## Fonts

| Font | Files | License | Notice |
| --- | --- | --- | --- |
| Figtree | `frontend/app/fonts/figtree-latin.woff2`, Latin subset from Google Fonts v9 | SIL OFL 1.1, no reserved font name | The subset keeps the copyright and the license's address but not its text. OFL section 2 asks for the text with every copy, so it is now served at `/fonts/Figtree-OFL.txt` (moved from `app/fonts/OFL.txt`, which the site never served) |
| Atkinson Hyperlegible Next | `frontend/public/fonts/*.woff2`, six files from Fontsource 5.3.0 | SIL OFL 1.1, no reserved font name | Served at `/fonts/AtkinsonHyperlegibleNext-OFL.txt` |

With no reserved font name, subsetting and renaming the files is allowed. The OFL lets us use
the fonts on a commercial site; it forbids selling the font files on their own.

## Icons, images and code

| What | Where | Source | Status |
| --- | --- | --- | --- |
| Interface icons | `frontend/components/ui/Icon.tsx`, `Form.tsx` | Drawn in this repository on a 16px grid; no icon library in either lockfile | Ours |
| Logo, mark and app icons | `frontend/public/brand/`, `frontend/app/icon.svg`, `apple-icon.png`, `favicon.ico`, `frontend/public/icon.png`, `campfinder/static/`, `assistant-apps/chatgpt/assets/` | The Bunkcheck brand, made for PromptBridge | Ours. Confirm whoever drew them assigned the rights to PromptBridge LLC |
| App store screenshots | `assistant-apps/screenshots/` | Our own product | Ours |
| Copied code | Whole repository | Searched for "copied from", "adapted from", Stack Overflow links, license headers and SPDX tags outside `node_modules`: none | None found |

## Used on our servers, not shipped

These run as services or tools. We don't distribute them, so their licenses put nothing on us:
PostgreSQL (PostgreSQL License) and PostGIS (GPL-2.0), run by Supabase; Chromium, which the
listing fetcher drives through Playwright; and the Supabase CLI, used only in CI.

## Every package

The tables below are the script's own output (`--markdown`).

### Python

| Package | Version | Where | License | Status |
| --- | --- | --- | --- | --- |
| annotated-doc | 0.0.7 | python | MIT | OK |
| annotated-types | 0.8.0 | python | MIT | OK |
| anthropic | 2.15.0 | python | Apache-2.0 | OK |
| anyio | 4.16.0 | python | MIT | OK |
| asyncpg | 0.32.0 | python | Apache-2.0 | OK |
| attrs | 26.1.0 | python | MIT | OK |
| certifi | 2026.11.20 | python | MPL-2.0 | Exception |
| cffi | 2.1.1 | python | MIT-0 | OK |
| click | 8.5.1 | python | BSD-3-Clause | OK |
| cryptography | 50.0.2 | python | Apache-2.0 OR BSD-3-Clause | OK |
| deprecation | 2.1.0 | python | Apache-2.0 | OK |
| docstring_parser | 0.18.0 | python | MIT | OK |
| eval_type_backport | 0.4.0 | python | MIT | OK |
| fastapi | 0.165.0 | python | MIT | OK |
| greenlet | 3.5.6 | python | MIT AND PSF-2.0 | OK |
| h11 | 0.16.0 | python | MIT | OK |
| h2 | 4.4.1 | python | MIT | OK |
| hpack | 4.2.0 | python | MIT | OK |
| httpcore | 1.0.9 | python | BSD-3-Clause | OK |
| httpcore2 | 2.17.0 | python | BSD-3-Clause | OK |
| httptools | 0.9.0 | python | MIT | OK |
| httpx | 0.28.1 | python | BSD-3-Clause | OK |
| httpx2 | 2.17.0 | python | BSD-3-Clause | OK |
| hyperframe | 6.1.0 | python | MIT | OK |
| idna | 3.20 | python | BSD-3-Clause | OK |
| iniconfig | 2.3.1 | python | MIT | OK |
| jiter | 0.19.0 | python | MIT | OK |
| jsonschema | 4.26.0 | python | MIT | OK |
| jsonschema-specifications | 2025.9.1 | python | MIT | OK |
| mcp | 2.3.0 | python | MIT | OK |
| mcp-types | 2.3.0 | python | MIT | OK |
| multidict | 7.2.1 | python | Apache-2.0 | OK |
| opentelemetry-api | 1.45.3 | python | Apache-2.0 | OK |
| packaging | 26.4 | python | Apache-2.0 OR BSD-2-Clause | OK |
| pip | 26.2.2 | python | MIT | OK |
| playwright | 1.65.2 | python | Apache-2.0 | OK |
| pluggy | 1.7.0 | python | MIT | OK |
| postgrest | 2.34.1 | python | MIT | OK |
| propcache | 0.5.4 | python | Apache-2.0 | OK |
| pycparser | 3.12 | python | BSD-3-Clause | OK |
| pydantic | 2.14.4 | python | MIT | OK |
| pydantic_core | 2.50.5 | python | MIT | OK |
| Pygments | 2.21.0 | python | BSD-2-Clause | OK |
| PyJWT | 2.15.1 | python | MIT | OK |
| pypdf | 7.2.0 | python | BSD-3-Clause | OK |
| pytest | 9.2.0 | python | MIT | OK |
| pytest-asyncio | 1.5.0 | python | Apache-2.0 | OK |
| python-dateutil | 4.0.0 | python | BSD-3-Clause | OK |
| python-dotenv | 1.2.4 | python | BSD-3-Clause | OK |
| python-multipart | 0.0.34 | python | Apache-2.0 | OK |
| PyYAML | 6.0.4 | python | MIT | OK |
| realtime | 2.34.1 | python | MIT | OK |
| referencing | 0.37.0 | python | MIT | OK |
| rpds-py | 2026.9.1 | python | MIT | OK |
| sniffio | 1.3.1 | python | MIT OR Apache-2.0 | OK |
| sse-starlette | 3.7.1 | python | BSD-3-Clause | OK |
| starlette | 1.10.0 | python | BSD-3-Clause | OK |
| storage3 | 2.34.1 | python | MIT | OK |
| supabase | 2.34.1 | python | MIT | OK |
| supabase-auth | 2.34.1 | python | MIT | OK |
| supabase-functions | 2.34.1 | python | MIT | OK |
| truststore | 0.10.5 | python | MIT | OK |
| typing-inspection | 0.4.5 | python | MIT | OK |
| typing_extensions | 4.16.0 | python | PSF-2.0 | OK |
| tzdata | 2026.6 | python | Apache-2.0 | OK |
| uvicorn | 0.55.0 | python | BSD-3-Clause | OK |
| uvloop | 0.23.0 | python | MIT | OK |
| watchfiles | 1.3.0 | python | MIT | OK |
| websockets | 15.0.1 | python | BSD-3-Clause | OK |
| yarl | 1.25.1 | python | Apache-2.0 | OK |

### npm

Not installed on Linux, so not checked: the seven optional platform builds of Next.js's compiler
(`@next/swc-*`, MIT like Next.js) and `fsevents` (macOS only).

| Package | Version | Where | License | Status |
| --- | --- | --- | --- | --- |
| @alloc/quick-lru | 5.2.0 | npm dev | MIT | OK |
| @jridgewell/gen-mapping | 0.3.13 | npm dev | MIT | OK |
| @jridgewell/resolve-uri | 3.1.2 | npm dev | MIT | OK |
| @jridgewell/sourcemap-codec | 1.5.5 | npm dev | MIT | OK |
| @jridgewell/trace-mapping | 0.3.31 | npm dev | MIT | OK |
| @nodelib/fs.scandir | 2.1.5 | npm dev | MIT | OK |
| @nodelib/fs.stat | 2.0.5 | npm dev | MIT | OK |
| @nodelib/fs.walk | 1.2.8 | npm dev | MIT | OK |
| @types/node | 20.19.39 | npm dev | MIT | OK |
| @types/prop-types | 15.7.15 | npm dev | MIT | OK |
| @types/react | 18.3.28 | npm dev | MIT | OK |
| @types/react-dom | 18.3.7 | npm dev | MIT | OK |
| any-promise | 1.3.0 | npm dev | MIT | OK |
| anymatch | 3.1.3 | npm dev | ISC | OK |
| arg | 5.0.2 | npm dev | MIT | OK |
| autoprefixer | 10.4.27 | npm dev | MIT | OK |
| baseline-browser-mapping | 2.10.18 | npm dev | Apache-2.0 | OK |
| binary-extensions | 2.3.0 | npm dev | MIT | OK |
| braces | 3.0.3 | npm dev | MIT | OK |
| browserslist | 4.28.2 | npm dev | MIT | OK |
| camelcase-css | 2.0.1 | npm dev | MIT | OK |
| chokidar | 3.6.0 | npm dev | MIT | OK |
| commander | 4.1.1 | npm dev | MIT | OK |
| cssesc | 3.0.0 | npm dev | MIT | OK |
| csstype | 3.2.3 | npm dev | MIT | OK |
| didyoumean | 1.2.2 | npm dev | Apache-2.0 | OK |
| dlv | 1.1.3 | npm dev | MIT | OK |
| electron-to-chromium | 1.5.335 | npm dev | ISC | OK |
| es-errors | 1.3.0 | npm dev | MIT | OK |
| escalade | 3.2.0 | npm dev | MIT | OK |
| fast-glob | 3.3.3 | npm dev | MIT | OK |
| fastq | 1.20.1 | npm dev | ISC | OK |
| fdir | 6.5.0 | npm dev | MIT | OK |
| fill-range | 7.1.1 | npm dev | MIT | OK |
| fraction.js | 5.3.4 | npm dev | MIT | OK |
| function-bind | 1.1.2 | npm dev | MIT | OK |
| glob-parent | 5.1.2 | npm dev | ISC | OK |
| glob-parent | 5.1.2 | npm dev | ISC | OK |
| glob-parent | 6.0.2 | npm dev | ISC | OK |
| hasown | 2.0.2 | npm dev | MIT | OK |
| is-binary-path | 2.1.0 | npm dev | MIT | OK |
| is-core-module | 2.16.1 | npm dev | MIT | OK |
| is-extglob | 2.1.1 | npm dev | MIT | OK |
| is-glob | 4.0.3 | npm dev | MIT | OK |
| is-number | 7.0.0 | npm dev | MIT | OK |
| jiti | 1.21.7 | npm dev | MIT | OK |
| lilconfig | 3.1.3 | npm dev | MIT | OK |
| lines-and-columns | 1.2.4 | npm dev | MIT | OK |
| merge2 | 1.4.1 | npm dev | MIT | OK |
| micromatch | 4.0.8 | npm dev | MIT | OK |
| mz | 2.7.0 | npm dev | MIT | OK |
| node-releases | 2.0.37 | npm dev | MIT | OK |
| normalize-path | 3.0.0 | npm dev | MIT | OK |
| object-assign | 4.1.1 | npm dev | MIT | OK |
| object-hash | 3.0.0 | npm dev | MIT | OK |
| path-parse | 1.0.7 | npm dev | MIT | OK |
| picomatch | 2.3.2 | npm dev | MIT | OK |
| picomatch | 4.0.4 | npm dev | MIT | OK |
| pify | 2.3.0 | npm dev | MIT | OK |
| pirates | 4.0.7 | npm dev | MIT | OK |
| postcss | 8.5.9 | npm dev | MIT | OK |
| postcss-import | 15.1.0 | npm dev | MIT | OK |
| postcss-js | 4.1.0 | npm dev | MIT | OK |
| postcss-load-config | 6.0.1 | npm dev | MIT | OK |
| postcss-nested | 6.2.0 | npm dev | MIT | OK |
| postcss-selector-parser | 6.1.2 | npm dev | MIT | OK |
| postcss-value-parser | 4.2.0 | npm dev | MIT | OK |
| queue-microtask | 1.2.3 | npm dev | MIT | OK |
| read-cache | 1.0.0 | npm dev | MIT | OK |
| readdirp | 3.6.0 | npm dev | MIT | OK |
| resolve | 1.22.12 | npm dev | MIT | OK |
| reusify | 1.1.0 | npm dev | MIT | OK |
| run-parallel | 1.2.0 | npm dev | MIT | OK |
| sucrase | 3.35.1 | npm dev | MIT | OK |
| supports-preserve-symlinks-flag | 1.0.0 | npm dev | MIT | OK |
| tailwindcss | 3.4.19 | npm dev | MIT | OK |
| thenify | 3.3.1 | npm dev | MIT | OK |
| thenify-all | 1.6.0 | npm dev | MIT | OK |
| tinyglobby | 0.2.16 | npm dev | MIT | OK |
| to-regex-range | 5.0.1 | npm dev | MIT | OK |
| ts-interface-checker | 0.1.13 | npm dev | Apache-2.0 | OK |
| typescript | 5.9.3 | npm dev | Apache-2.0 | OK |
| undici-types | 6.21.0 | npm dev | MIT | OK |
| update-browserslist-db | 1.2.3 | npm dev | MIT | OK |
| util-deprecate | 1.0.2 | npm dev | MIT | OK |
| @next/env | 14.2.3 | npm prod | MIT | OK |
| @next/swc-linux-x64-gnu | 14.2.3 | npm prod | MIT | OK |
| @next/swc-linux-x64-musl | 14.2.3 | npm prod | MIT | OK |
| @supabase/auth-js | 2.117.2 | npm prod | MIT | OK |
| @supabase/functions-js | 2.117.2 | npm prod | MIT | OK |
| @supabase/phoenix | 0.4.5 | npm prod | MIT | OK |
| @supabase/postgrest-js | 2.117.2 | npm prod | MIT | OK |
| @supabase/realtime-js | 2.117.2 | npm prod | MIT | OK |
| @supabase/storage-js | 2.117.2 | npm prod | MIT | OK |
| @supabase/supabase-js | 2.117.2 | npm prod | MIT | OK |
| @swc/counter | 0.1.3 | npm prod | Apache-2.0 | OK |
| @swc/helpers | 0.5.5 | npm prod | Apache-2.0 | OK |
| busboy | 1.6.0 | npm prod | MIT | OK |
| caniuse-lite | 1.0.30001787 | npm prod | CC-BY-4.0 | Exception |
| client-only | 0.0.1 | npm prod | MIT | OK |
| graceful-fs | 4.2.11 | npm prod | ISC | OK |
| iceberg-js | 0.8.1 | npm prod | MIT | OK |
| js-tokens | 4.0.0 | npm prod | MIT | OK |
| loose-envify | 1.4.0 | npm prod | MIT | OK |
| nanoid | 3.3.11 | npm prod | MIT | OK |
| next | 14.2.3 | npm prod | MIT | OK |
| picocolors | 1.1.1 | npm prod | ISC | OK |
| postcss | 8.4.31 | npm prod | MIT | OK |
| react | 18.3.1 | npm prod | MIT | OK |
| react-dom | 18.3.1 | npm prod | MIT | OK |
| scheduler | 0.23.2 | npm prod | MIT | OK |
| source-map-js | 1.2.1 | npm prod | BSD-3-Clause | OK |
| streamsearch | 1.1.0 | npm prod | MIT | OK |
| styled-jsx | 5.1.1 | npm prod | MIT | OK |
| tslib | 2.8.1 | npm prod | 0BSD | OK |
