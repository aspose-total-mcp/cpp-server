# Source preparation and ingestion

Run all commands from the server root. Words and TeX use the engine workspace. Cells has a separate workspace under `workspaces/cells-cpp/`. Gist caches stay with each plugin. No Total corpus is ingested.

## Download sources

From the server root, use normal clones only when the destinations do not exist:

```powershell
$env:GIT_LFS_SKIP_SMUDGE = '1'
New-Item -ItemType Directory -Force engine/sources,workspaces/cells-cpp/sources | Out-Null
git clone --branch master https://github.com/aspose-words-mcp/docs.git engine/sources/documentation-current
git clone --branch main https://github.com/aspose-words-mcp/reference.git engine/sources/api-reference
git clone --branch main https://github.com/aspose-tex-mcp/docs.git engine/sources/tex-documentation
git clone --branch master https://github.com/aspose-tex-mcp/reference.git engine/sources/tex-api-reference
git clone --branch master https://github.com/aspose-cells-mcp/docs.git workspaces/cells-cpp/sources/documentation-current
git clone --branch main https://github.com/aspose-cells-mcp/reference.git workspaces/cells-cpp/sources/api-reference
```

Stop if any clone fails. On Linux use `export GIT_LFS_SKIP_SMUDGE=1` and `mkdir -p engine/sources workspaces/cells-cpp/sources` before the same Git commands. Cells uses `english/cpp` for both sources. Words and TeX use `en/cpp` for documentation and `english/cpp` for API references. Existing checkouts must match the manifest repositories; preserve their local work before migration.

## Prepare Gists

PowerShell, from the server root:

```powershell
$env:PYTHONPATH = Join-Path $PWD 'plugins/words-cpp/src'
& .\plugins\words-cpp\.venv\Scripts\python.exe -m adcs_words_cpp.gist_examples --source-root engine/sources/documentation-current/en/cpp --cache plugins/words-cpp/sources/gist-examples.json --resolve-history
if ($LASTEXITCODE -ne 0) { throw 'Words Gist preparation failed.' }
$env:PYTHONPATH = Join-Path $PWD 'plugins/tex-cpp/src'
& .\plugins\tex-cpp\.venv\Scripts\python.exe -m adcs_tex_cpp.gist_examples --source-root engine/sources/tex-documentation/en/cpp --cache plugins/tex-cpp/sources/gist-examples.json --resolve-history
if ($LASTEXITCODE -ne 0) { throw 'TeX Gist preparation failed.' }
$env:PYTHONPATH = Join-Path $PWD 'plugins/cells-cpp/src'
& .\plugins\cells-cpp\.venv\Scripts\python.exe -m adcs_cells_cpp.gist_examples --source-root workspaces/cells-cpp/sources/documentation-current/english/cpp --cache plugins/cells-cpp/sources/gist-examples.json --resolve-history
if ($LASTEXITCODE -ne 0) { throw 'Cells Gist preparation failed.' }

```

Linux, from the server root:

```sh
PYTHONPATH=plugins/words-cpp/src plugins/words-cpp/.venv/bin/python -m adcs_words_cpp.gist_examples --source-root engine/sources/documentation-current/en/cpp --cache plugins/words-cpp/sources/gist-examples.json --resolve-history

PYTHONPATH=plugins/tex-cpp/src plugins/tex-cpp/.venv/bin/python -m adcs_tex_cpp.gist_examples --source-root engine/sources/tex-documentation/en/cpp --cache plugins/tex-cpp/sources/gist-examples.json --resolve-history

PYTHONPATH=plugins/cells-cpp/src plugins/cells-cpp/.venv/bin/python -m adcs_cells_cpp.gist_examples --source-root workspaces/cells-cpp/sources/documentation-current/english/cpp --cache plugins/cells-cpp/sources/gist-examples.json --resolve-history
```

Preparation requires internet access. Run each command separately and stop if it fails. Prepare caches before validation, and repeat after documentation updates to resolve newly referenced examples. Setup and ingestion do not automatically prepare the Gist caches.

## Validate, then publish

After preparing sources and Gist caches, validate each product. Without `--publish`, these commands validate only.

PowerShell:

```powershell
# Validate all three products separately:
.\scripts\ingest.ps1 words --source-kind both --timeout 300
.\scripts\ingest.ps1 tex --source-kind both --timeout 300
.\scripts\ingest.ps1 cells --source-kind both --timeout 300
# Continue only after successful validation:
.\scripts\ingest.ps1 words --source-kind docs --publish --timeout 300
.\scripts\ingest.ps1 words --source-kind apiref --publish --timeout 300
.\scripts\ingest.ps1 tex --source-kind docs --publish --timeout 300
.\scripts\ingest.ps1 tex --source-kind apiref --publish --timeout 300
.\scripts\ingest.ps1 cells --source-kind docs --publish --timeout 300
.\scripts\ingest.ps1 cells --source-kind apiref --publish --timeout 300
```

Linux, after the source and Gist preparation above succeeds:

```sh
# Validate each product:
sh scripts/ingest.sh words --source-kind both --timeout 300
sh scripts/ingest.sh tex --source-kind both --timeout 300
sh scripts/ingest.sh cells --source-kind both --timeout 300

# Continue only after successful validation:
sh scripts/ingest.sh words --source-kind docs --publish --timeout 300
sh scripts/ingest.sh words --source-kind apiref --publish --timeout 300
sh scripts/ingest.sh tex --source-kind docs --publish --timeout 300
sh scripts/ingest.sh tex --source-kind apiref --publish --timeout 300
sh scripts/ingest.sh cells --source-kind docs --publish --timeout 300
sh scripts/ingest.sh cells --source-kind apiref --publish --timeout 300
```

Stop on failures and do not run overlapping ingestion. There is no separate Total ingestion. `sh` runs the wrapper without requiring executable permission.

Choose `words`, `tex` or `cells`. Omitting the selector targets Words. The wrappers set the catalog, interpreter and workspace for each product. Use `workspaces/cells-cpp` as the workspace when inspecting queued Cells jobs.

<a id="complete-words-examples"></a>

## Complete Words C++ source examples

The optional example source is `https://github.com/aspose-words/Aspose.Words-for-C.git` (`master`). Configuration lives in `config/words-cpp-examples.json`. It selects `Examples/DocsExamples/source` and `Examples/ApiExamples/source`, excluding vendored gtest/SQLite sources and binary input documents. The checkout keeps upstream build files and dependency declarations for reference. No examples are compiled or executed.

Preparation preserves full `.cpp`, `.h`, `.hpp`, `.cxx`, and `.cc` source files. Large files become numbered retrieval parts with original line ranges; every part carries copied include context from the file and resolvable local headers. It does not invent headers, translate nested include paths into flat paths, or fabricate main(). Test-harness dependencies remain explicit. Source citations pin the upstream commit, and the inventory records file checksums, dependency paths, SDK versions in generated pages, and part counts.

Generated Markdown lives under `engine/sources/documentation-current/en/cpp/complete-cpp-examples`. It is supplemental local source content, not a change to the upstream documentation repository. Its manifest protects edited/unmanaged files and tracks stale generated pages. Do not manually edit generated pages or commit them to the upstream docs repository. Reprepare after replacing the docs checkout. Existing example checkouts are preserved; `--update` explicitly fast-forwards the examples branch.

First ensure the normal Words documentation checkout and Gist cache are prepared, and the same database/embedding configuration used by serving is available. To prepare only:

```powershell
.\.venv\Scripts\python.exe scripts/prepare_cpp_examples.py
# Optional explicit source update:
# .\.venv\Scripts\python.exe scripts/prepare_cpp_examples.py --update
```

Validate and then publish **Words documentation plus complete source examples together**:

```powershell
.\scripts\ingest-words-examples.ps1 --timeout 300
# Continue only after validation completes successfully:
.\scripts\ingest-words-examples.ps1 --publish --timeout 300
```

Linux:

```sh
sh scripts/ingest-words-examples.sh --timeout 300
sh scripts/ingest-words-examples.sh --publish --timeout 300
```

These commands prepare the examples before invoking the existing Words docs pipeline. They do not publish an examples-only replacement snapshot, re-ingest API references, or touch TeX or Cells. Once prepared, ordinary Words `--source-kind docs` or `both` ingestion also includes these pages. The TeX and Cells source configurations are unchanged.

After publication, test `query_docs` on the Words C++ endpoint with focused queries such as `DocumentBuilder heading table complete C++ source includes` or `ExDocumentBuilder source includes`. The new source is documentation retrieval content; `get_symbol` still reads the separate structured API-reference store. Retrieval ranking and Copilot header accuracy are not guaranteed by ingestion alone. A complete source file from the upstream test suite may require its project, helpers and data; compile generated programs against the intended SDK separately.

Initial local verification: 375 source files generated 375 Markdown pages / 692 source parts at revision `14d73190ae38a2e45166286271f49ffc10467c5a`. The real Words extractor produced 1,264 chunks and 692 code snippets with C++ scope and pinned GitHub citations. This check did not publish to the databases.
