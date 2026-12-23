"""Check four public scenario reports and recompute the exact weighted ceiling."""
import json
import sys
from pathlib import Path
from itertools import combinations

def read(p):
    return json.loads(Path(p).read_text())

if '--diagnose' in sys.argv:
    for name in ['readiness', 'verification', 'simulation', 'evaluation']:
        p = Path('results') / (name + '.json')
        if p.is_file():
            r = read(p)
            print(name, {k: str(r[k])[:380] for k in ('status', 'stage', 'reason', 'blockers') if k in r})
    for f in sorted(Path('.work/public').glob('*.log')):
        print(f.name, f.stat().st_size)
        if f.name.startswith(('proof-build', 'proof-audit')):
            errors = [s[:230] for s in f.read_text(errors='replace').splitlines() if 'error:' in s]
            for line in errors[:12]:
                print('Lean diagnostic', repr(line))
    sys.exit(0)
assert __debug__
ev = read('results/evaluation.json')
sc = read('scripts/score.json')
sim = read('results/simulation.json')
cfg = read('profiles/dev/profile.json')
assert ev['mode'] == 'dev' and ev['status'] == 'completed'
m = sc['metrics']
assert m['verified'] and m['profile_compliant'] and m['seeds'] == 'public'
assert m['profile_id'] == cfg['id'] == 'consensus-fast-dev-v5'
for key in ['submission_sha256', 'profile_sha256', 'artifact_sha256', 'contract_sha256']:
    assert m[key] == ev[key]
    print(key, m[key])
weights = {'honest-behaving-n7': 2, 'withhold-n7': 1, 'crash-n7': 1, 'split-brain-n7': 1}
rows = sim['scenarios']
assert len(rows) == 4 and {r['id'] for r in rows} == set(weights)
tot = 0
for row in rows:
    latencies = row['latencies_ns']
    assert len(latencies) == len(row['decoys']) == 21
    assert all(type(v) is int and v > 0 for v in latencies)
    assert {tuple(pair) for pair in row['decoys']} == set(combinations(range(7), 2))
    worst = max(latencies)
    tot += worst * weights[row['id']]
    print('Public latency in ns', row['id'], 'worst', worst, 'all', latencies)
score = (tot + 4) // 5
assert score == ev['score'] == sc['score']
print('Public development score', score, 'ns')
