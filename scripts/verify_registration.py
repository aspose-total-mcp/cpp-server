"""Verify pinned plugins, workspace isolation, extraction, and Total HTTP routing."""
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
catalog_path = ROOT / 'config/product-platform-plugins.json'
os.environ['ADCS_PRODUCT_PLUGIN_CATALOG'] = str(catalog_path)
os.environ['ADCS_RETRIEVAL_PLUGIN_CATALOG'] = str(catalog_path)
os.environ['ADCS_ENV'] = 'dev'
sys.path.insert(0, str(ROOT / 'engine/src'))
from adcs.api.apiref_symbol_query import ApiRefSymbolService
from adcs.indexing.apiref_symbol_store import ApiRefScope, InMemoryApiRefSymbolStore
from adcs.plugins.catalog import PluginCatalog
from adcs.plugins.contracts import ExtractionResponse
from adcs.retrieval.profiles import load_profiles
from adcs.mcp.product_scope import TOTAL_CPP_SCOPE

catalog = PluginCatalog(catalog_path)
products = {
    'words': ('document', 'Aspose.Words.Document'),
    'tex': ('texjob', 'Aspose.TeX.TeXJob'),
    'cells': ('workbook', 'Aspose.Cells.Workbook'),
}
ids = [f'aspose.{product}' for product in products]
expected = [f'{product_id}.cpp' for product_id in ids]
assert set(catalog.plugins) == set(expected)
assert set(catalog.compositions) == {'aspose.total.cpp'}
composition = catalog.compositions['aspose.total.cpp']
assert composition.members == expected
assert composition.language == 'cpp' and not composition.owns_sources
scopes = [(product_id, 'cpp') for product_id in ids]
assert [(m.product_id, m.language) for m in TOTAL_CPP_SCOPE.members] == scopes
assert set(load_profiles(str(catalog_path))) == set(scopes)
store = InMemoryApiRefSymbolStore()
resolved_sources = []
for product, (api_fixture, expected_symbol) in products.items():
    manifest = catalog.extractor(f'aspose.{product}.cpp')
    plugin = ROOT / f'plugins/{product}-cpp'
    workspace = ROOT / ('workspaces/cells-cpp' if product == 'cells' else 'engine')
    for source in manifest.sources.values():
        resolved = (workspace / source.path).resolve()
        assert resolved.is_relative_to(workspace.resolve())
        resolved_sources.append(resolved)
    for kind in ('docs', 'apiref'):
        source = manifest.sources[kind]
        stem = 'docs' if kind == 'docs' else api_fixture
        fixture = plugin / 'tests/fixtures' / f'{stem}.md'
        folder = 'guide' if kind == 'docs' else f'aspose.{product}/{api_fixture}'
        relative = f'{source.prefix}/{folder}/_index.md'
        request = dict(contract=manifest.contract, plugin_id=manifest.plugin_id,
                       product_id=manifest.product_id, language='cpp', operation='extract',
                       source_kind=kind, repo_id=source.repo_id, product_family='aspose',
                       source_path=source.path+'/'+relative, relative_repo_path=relative,
                       source_prefix=source.prefix, layout_detection=source.layout,
                       source_revision='deployment-fixture', canonical_base_url=source.canonical_base_url,
                       raw_markdown=fixture.read_text(encoding="utf-8"))
        interpreter = plugin / '.venv' / ('Scripts/python.exe' if sys.platform == 'win32' else 'bin/python')
        if not interpreter.is_file():
            interpreter = Path(sys.executable)
        result = subprocess.run(catalog.command(manifest.plugin_id, python=str(interpreter)),
                                input=json.dumps(request), text=True, encoding="utf-8", capture_output=True, check=True)
        response = ExtractionResponse.model_validate_json(result.stdout)
        assert response.plugin_id == manifest.plugin_id
        assert response.result.chunk_records
        if kind == 'apiref':
            symbol = response.result.symbols[0]
            assert symbol.member_fqn == expected_symbol
            assert symbol.product == manifest.product_id and symbol.language == 'cpp'
            snapshot = f'{product}-fixture'
            store.upsert_symbols([replace(symbol, snapshot_id=snapshot)])
            store.flip_active_snapshot(
                scope=ApiRefScope(symbol.product, symbol.language, symbol.version, symbol.locale),
                snapshot_id=snapshot,
            )
assert len(set(resolved_sources)) == 2 * len(products), 'Product source checkouts overlap'

from fastapi import FastAPI
from fastapi.testclient import TestClient
from adcs.api.mcp_gateway import router
from adcs.mcp.tool_gateway import MCPToolGateway
app = FastAPI()
app.include_router(router)
public = Mock()
public.query_docs.return_value.model_dump.return_value = {}
public.query_docs.return_value.results = []
public.query_docs.return_value.warnings = []
app.state.apiref_symbol_service = ApiRefSymbolService(store=store)
app.state.mcp_tool_gateway = MCPToolGateway(
    public_query_service=public, apiref_symbol_service=app.state.apiref_symbol_service,
    supported_revisions=('2025-11-25',), primary_revision='2025-11-25')
with TestClient(app) as client:
    def rpc(product, method, params=None):
        response = client.post(f'/{product}/cpp/mcp/v1/streamable-http', json={
            'jsonrpc':'2.0', 'id':1, 'method':method, 'params':params or {}})
        assert response.status_code == 200, response.text
        return response.json()

    for product in (*products, 'total'):
        init = rpc(product, 'initialize')
        assert init['result']['serverInfo']['name'] == f'aspose-{product}-cpp-mcp'
        tools = rpc(product, 'tools/list')['result']['tools']
        assert tools
        for tool in tools:
            schema = tool['inputSchema']
            assert schema['properties']['language']['enum'] == ['cpp']
            assert schema['properties']['product_id']['enum'] == (
                ids if product == 'total' else [f'aspose.{product}'])
            if product == 'total':
                assert 'product_id' not in schema.get('required', [])
    for product, (_, fqn) in products.items():
        result = rpc('total', 'tools/call', {
            'name': 'get_symbol',
            'arguments': {'product_id': f'aspose.{product}', 'symbol_fqn': fqn},
        })
        symbol = result['result']['structuredContent']
        assert symbol['found'] and symbol['member_fqn'] == fqn
        assert symbol['overloads'][0]['signature']
        assert f'https://reference.aspose.com/{product}/cpp/' in json.dumps(symbol), fqn

    def query(arguments):
        return rpc('total','tools/call',{'name':'query_docs','arguments':{'query':'conversion',**arguments}})
    result = query({})
    groups = result['result']['structuredContent']['results_by_product']
    assert [g['product_id'] for g in groups] == ids
    assert [c.kwargs['request'].product_id for c in public.query_docs.call_args_list] == ids
    assert all(c.kwargs['request'].language == 'cpp' and c.kwargs['allow_language_fallback'] is False
               for c in public.query_docs.call_args_list)
    for product in products:
        public.query_docs.reset_mock()
        assert 'result' in query({'product_id':f'aspose.{product}'})
        public.query_docs.assert_called_once()
        assert public.query_docs.call_args.kwargs['request'].product_id == f'aspose.{product}'
    for invalid in ({'product_id':'aspose.slides'}, {'product_id':'aspose.total'}, {'language':'net'}, {'language':'java'}):
        public.query_docs.reset_mock()
        assert query(invalid)['error']['code'] == -32602
        public.query_docs.assert_not_called()
print('All three plugin contracts, non-overlapping source paths, retrieval policies, MCP identities, Total fan-out and scope isolation verified')
