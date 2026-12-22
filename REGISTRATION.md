# Total C++ registration and verification

## GitHub components

| Component | Branch | Commit |
| --- | --- | --- |
| `engine` | `main` | `accc73694b645d067bd8cded6ef508a575012938` |
| `plugins/words-cpp` | `main` | `2987d7792fe09a5a346ea1c17ba0ee772ce177fd` |
| `plugins/tex-cpp` | `main` | `13e0d67214558c4711338937a3dc8d7b40429889` |
| `plugins/cells-cpp` | `main` | `bc93465bc1ac7e46d70d8bccb32bbe615ac0e322` |

## Verification

[Setup](docs/setup.md) runs `scripts/verify_registration.py`. It loads the deployment catalog, checks six distinct source paths and validates documentation and API fixtures for Words, TeX and Cells. Expected API symbols include `Aspose.Words.Document`, `Aspose.TeX.TeXJob` and `Aspose.Cells.Workbook`.

The HTTP tests check the four endpoint identities and tool schemas. A Total query without a product filter must return separate groups for all three members. A request with `product_id=aspose.cells` must query only Cells. Unsupported products and languages must fail before retrieval.

These checks use mocked retrieval. After [publishing each product](docs/ingestion.md), verify indexed results with a [client](docs/clients.md). Follow [component maintenance](docs/public-release.md) when changing pins.
