"""Count backend source and static API dependencies without importing the app."""
import ast
import io
import json
from pathlib import Path
import tokenize


def measure(path):
    text=path.read_text(encoding='utf-8-sig');lines=text.splitlines()
    tree=ast.parse(text);docstrings=set()
    for node in ast.walk(tree):
        if isinstance(node,(ast.Module,ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef)) and node.body:
            first=node.body[0]
            if isinstance(first,ast.Expr) and isinstance(first.value,ast.Constant) and isinstance(first.value.value,str):
                docstrings.add((first.value.lineno,first.value.col_offset))
    code=set();ignored={tokenize.COMMENT,tokenize.NL,tokenize.NEWLINE,tokenize.INDENT,tokenize.DEDENT,tokenize.ENDMARKER,tokenize.ENCODING}
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type in ignored or (token.type==tokenize.STRING and token.start in docstrings):continue
        code.update(range(token.start[0],token.end[0]+1))
    return {'path':path.as_posix(),'physical_lines':len(lines),'code_lines':len(code),'bytes':path.stat().st_size}


def main():
    root=Path('src/gst_rag');modules={p.stem:p for p in root.glob('*.py')};graph={}
    for name,path in modules.items():
        dependencies=set()
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8-sig'))):
            if isinstance(node,ast.ImportFrom) and node.level==1 and node.module:dependencies.add(node.module.split('.')[0])
            elif isinstance(node,ast.ImportFrom) and node.module and node.module.startswith('gst_rag.'):
                dependencies.add(node.module.split('.')[1])
            elif isinstance(node,ast.Import):
                dependencies.update(a.name.split('.')[1] for a in node.names if a.name.startswith('gst_rag.'))
        graph[name]=dependencies
    reachable=set();queue=['api']
    while queue:
        name=queue.pop()
        if name in reachable or name not in modules:continue
        reachable.add(name);queue.extend(graph[name])
    def group(paths):
        records=[measure(p) for p in sorted(paths)]
        return {'files':len(records),**{key:sum(r[key] for r in records) for key in ('physical_lines','code_lines','bytes')},'members':records}
    result={'serving_admin_dependency_modules':group([modules[n] for n in reachable]),
            'full_backend_package':group(list(modules.values())),
            'operator_and_evaluation_modules':group([modules[n] for n in set(modules)-reachable]),
            'optional_hosting_entrypoints':group([Path('app.py'),Path('hosting/gateway/app.py')]),
            'rails_files':[{'path':p.as_posix(),'lines':len(p.read_text(encoding='utf-8').splitlines()),'bytes':p.stat().st_size} for p in sorted((root/'rails').glob('*')) if p.is_file()],
            'method':'Physical lines include blanks/comments/docstrings. Code lines exclude blank, comment-only and docstring-only tokens. Executable prompt/schema string literals count as code. Static module reachability includes conditional/lazy imports and whole shared modules, not dynamic per-request executed-line coverage. Tests/docs/scripts/frontend/data/dependencies excluded.'}
    Path('tmp/backend_inventory.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    lines=['# Backend cleanup and source size','', '## Removed code','',
      '- Removed the unreferenced `privacy.require_sanitized` helper. Actual `redact_sensitive` and recursive `sanitize_payload` controls remain in use.',
      '- Removed unused `sqlite3` import from uploads.',
      '- Removed unused local NumPy import from the offline run_benchmark function.', '',
      'No maintained API route, provider baseline, ingestion flow, admin feature, CLI command or evaluation entry point was removed. Framework callbacks such as FastAPI handlers, Docling serializer hooks, HTMLParser handlers and RAGAS async adapters remain active even without direct Python call references. The unrelated dirty evaluation script and local outputs were preserved.','',
      '## Counts after cleanup','', '| Boundary | Python files | Physical lines | Code lines | Source bytes |', '|---|---:|---:|---:|---:|']
    for key in ('serving_admin_dependency_modules','full_backend_package','operator_and_evaluation_modules','optional_hosting_entrypoints'):
        g=result[key];lines.append(f"| {key.replace('_',' ')} | {g['files']} | {g['physical_lines']} | {g['code_lines']} | {g['bytes']} |")
    lines += ['',result['method'],'', 'The serving/admin dependency files are a subset of the full backend package. Do not add those rows together. The full package adds operator/evaluation modules. Optional hosting entrypoints are outside the package. NeMo rail configuration/Colang files are additional non-Python source. Installed environments, models, documents and vectors are excluded from the source-size figures. Byte counts reflect local line endings.','',
      '## Per-file package inventory','', '| File | Physical lines | Code lines | Bytes |', '|---|---:|---:|---:|']
    for r in result['full_backend_package']['members']:lines.append(f"| {r['path']} | {r['physical_lines']} | {r['code_lines']} | {r['bytes']} |")
    lines += ['', 'Reproduce using `python newbharatgst/backend_inventory.py`. Machine-readable inventory is written to `tmp/backend_inventory.json`.']
    Path('newbharatgst/BACKEND_CLEANUP_AND_SIZE.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    for key in ('serving_admin_dependency_modules','full_backend_package','operator_and_evaluation_modules','optional_hosting_entrypoints'):
        print(key,{k:v for k,v in result[key].items() if k!='members'})


if __name__=='__main__':main()
