# Setup and runtime configuration

Run `sh scripts/setup.sh` from the repository root. Set `PYTHON=/path/to/python3.12` to choose an interpreter. It initializes `engine`, `plugins/words-cpp`, `plugins/tex-cpp` and `plugins/cells-cpp` without nested source submodules. The engine uses `.venv`; each standard-library plugin has its own `.venv`.

## Registration

All three plugins are already registered in the deployment catalog. `total-cpp.json` defines a C++ composition with Words, TeX and Cells and `owns_sources: false`. No shared context-engine repository change or extra registration is required.

Each C++ manifest supplies a retrieval profile. `scripts/run-engine.sh` sets `ADCS_PRODUCT_PLUGIN_CATALOG` and `ADCS_RETRIEVAL_PLUGIN_CATALOG` to the deployment catalog and runs commands from `engine/`.

## Runtime stores

Follow the pinned engine's deployment guidance for PostgreSQL, Valkey, RabbitMQ, Qdrant, OpenSearch, authentication, and embeddings. Review `engine/.env.example` and create `engine/.env.local` with your settings. Use matching stores and embedding settings for API and ingestion workers. API symbol publication requires the structured symbol store to be enabled.

The engine's `make infra-up` provides development backing services. Review its environment and ports first. These host-Python helpers do not provision production infrastructure or include a product-specific Compose/Helm composition.

## Ingestion workspace

Words and TeX use `engine/`. Cells uses `workspaces/cells-cpp/` because its manifest uses the same relative checkout names as Words. The [ingestion wrappers](ingestion.md) select the correct workspace and interpreter. Registration checks that all six source paths are distinct. Keep each Gist cache in its own plugin directory.

Queued workers must see the same absolute plugin, source, cache, catalog and interpreter paths. Keep revisions stable while jobs are pending. Container deployments must mount those paths explicitly.

On Windows run `scripts/setup.ps1` (optionally `-Python 'C:/path/to/python.exe'`) and use the PowerShell wrappers. The C++ local Compose file maps PostgreSQL to port 15432; align the engine settings with the selected backing services.

## Expose the API

Use TLS, authentication, and suitable ingress configuration for external clients. Preserve MCP headers and streaming behavior. The README launch binds to loopback. Check `/healthz`, authenticated MCP initialization, and real product-specific retrieval after publication; health and fixture checks alone do not prove a corpus is live.
