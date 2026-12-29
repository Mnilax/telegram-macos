from pathlib import Path
import json
import re
import subprocess
import sys

app = Path(sys.argv[2]).resolve(strict=True)
print('Using', app,flush=True)
base = Path(sys.argv[1]).resolve()
base.mkdir(parents=True, exist_ok=True)
media = base / 'sample'
media.mkdir(exist_ok=True)
out = base / 'proof'
out.mkdir(exist_ok=True)

def visit(step, *actions):
    file = out / (step + '.json')
    cmd = ['xvfb-run', '-a', '-s', '-screen 0 1400x1700x24', str(app), '--sample', str(media),
           '--root', str(base / 'profile'), '--open', 'settings.root', '--day', '--size', '1100x1500',
           '--wait', '5', '--tap', 'search', '--wait', '2', *actions, '--wait', '2',
           '--tree', str(file), '--shot', str(file.with_suffix('.png'))]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=130)
    if result.returncode or not file.exists():
        print(result.stdout.decode(errors='replace')[-1550:])
        raise RuntimeError(f'{step} failed, exit {result.returncode}')
    elements = json.loads(file.read_text())
    ids = {str(e["id"]) for e in elements if e.get("id")}
    print(step, 'clear' in ids, 'search_hint' in ids, sorted(ids)[:26], flush=True)
    assert elements, 'Empty screen tree'
    return elements, ids

query = ['--commit', 'Auto-Night', '--wait', '2']
_, empty = visit('empty')
assert 'clear' not in empty and ('search_hint' in empty or 'search' in empty)
tree, _ = visit('results', *query)
keys = [str(x['id']) for x in tree if x.get('tappable') and re.fullmatch(r'(?:.*[:.])?-?\d{5,}(?::\d+)?', str(x.get('id', ''))) and not str(x['id']).startswith(('cp','avatar'))]
if not keys:
    keys = [str(x['id']) for x in tree if re.fullmatch(r'-?\d{5,}',str(x.get('id','')))]
assert keys, 'No settings results'
key = keys[0]
print('Selected settings result', key)
visit('open-1', *query, '--tap', key, '--wait', '2')
_, recent = visit('recent')
assert 'clear' in recent and key in recent
_, cleared = visit('clear', '--tap', 'clear')
assert 'clear' not in cleared and key not in cleared and ('search_hint' in cleared or 'search' in cleared)
_, restarted = visit('restart')
assert 'clear' not in restarted and key not in restarted and ('search_hint' in restarted or 'search' in restarted)
visit('open-2', *query, '--tap', key, '--wait', '2')
_, added = visit('added-again')
assert 'clear' in added and key in added
print("PASS: empty, add, restart, clear, restart, add again")
