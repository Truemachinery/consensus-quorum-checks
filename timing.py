"""Trace the public runs again after grading, using the same verified library.

This is a diagnostic. It cannot issue a score. Keep the package, profile,
evaluator and scored files fixed. The diagnostic has its own output directory.
"""
from pathlib import Path
from collections import defaultdict, deque
import json
import os
import re
import sys

def timing(path, needed):
    """Report scheduled times and packet lengths only, with opcode for singleton frames."""
    assert path.is_file() and not path.is_symlink() and path.stat().st_size < 64*1024**2
    emitted = []
    started = defaultdict(list)
    queues = defaultdict(deque)
    decisions = {}
    with path.open() as stream:
        for line in stream:
            e = json.loads(line)
            kind, i, t = e['ev'], e['node'], int(e['t'])
            if kind == 'committed':
                decisions[i] = t
            elif kind == 'emitted':
                head = e.get('value', '')
                opcode = int(head, 16) if e['size']==1 and re.fullmatch('[a-f0-9A-F]{2}', head) else -1
                emitted.append([t,i,e['size'],opcode])
            elif kind in ('self_delivered', 'delivered') and e['class']=='protocol':
                queues[i,e['peer']].append((t,e['id'],e['size']))
            elif kind == 'cpu_begin' and e['peer'] >= 0:
                q = queues[i,e['peer']]
                if len(q):
                    since, _, size = q.popleft()
                    started[i].append([t,e['peer'],since,size,e['t0']])
    assert needed <= decisions.keys()
    last = max(decisions[i] for i in needed)
    return last, decisions, emitted, started

def main():
    if sys.argv[1:] not in ([], ['--sensitivity']):
        raise SystemExit('expected no arguments or --sensitivity')
    if not __debug__ or os.environ.get('CONSENSUS_SEED_KEY'):
        raise RuntimeError('Only a public development run is supported')
    root = Path.cwd()
    work = root/'.work/public'
    sys.path.insert(0,str(root/'simulator'))
    import evaluate as bench
    report = bench.read_object(root/'results/simulation.json')
    score = bench.read_object(root/'scripts/score.json')
    if not (report['status']=='completed' and report['seeds']=='public' and
            report['profile_compliant'] and score['metrics']['mode']=='dev' and
            score['metrics']['verified'] and score['metrics']['seeds']=='public'):
        raise RuntimeError('Run the official public profile first')
    cfg = root/'profiles/dev/profile.json'
    profile = bench.profile(cfg)
    assert profile['id']=='consensus-fast-dev-v5'
    assert bench.digest_paths(cfg.parent)==report['profile_sha256']
    assert bench.contract_digest(root)==report['contract_sha256']
    assert score['metrics']['artifact_sha256']==report['artifact_sha256']
    binary = root/'simulator/src/build/sim'
    assert bench.sha256_file(binary)==bench.read_object(root/'.cache/simulator-build.json')['binary_sha256']
    library = bench.built_library(work/'simulation')
    assert report['library_sha256'] == bench.sha256_file(library)
    base = root/'.work/network'
    output = base/'output'
    configs = base/'inputs'
    output.mkdir(parents=True)
    (output/'cache').mkdir()
    configs.mkdir()
    mounts = [(work/'simulation-package','/package',False), (output,'/output',True),
              (binary,'/tools/sim',False), (bench.isolation.lean_prefix(root),'/opt/lean',False),
              (configs,'/scenarios',False), (work/'simulation/cache','/output/cache',False)]
    args = ['--protocol_c','/package','--lean_prefix','/opt/lean','--cache','/output/cache','--jobs','4']
    if profile.get('memoize'):
        args += ['--memoize',','.join(profile['memoize'])]
    for s in profile['scenarios']:
        sid = s['id']
        preview = next(x for x in report['scenarios'] if x['id']==sid)
        name = sid+'.cfg'
        public = bench.scenario_seed(profile,s,None)
        text = bench.configuration(profile,s,public)
        assert text==(work/'scenario-configs'/name).read_text()
        assert text.count('trace = false\n')==1
        (configs/name).write_text(text.replace('trace = false\n','trace = true\n'))
        cmd = ['/tools/sim','run','--config','/scenarios/'+name,*args,'--out','/output/'+sid]
        log = base/(sid+'.log')
        bench.isolation.run(root,base,'simulate',cmd,mounts,log,timeout=1500,cwd='/output')
        assert report['library_sha256']==bench.sha256_file(library)
        assert bench.built_library(work/'simulation')==library
        directory = output/sid
        raw = directory/'runs.jsonl'
        assert not raw.is_symlink() and raw.stat().st_size <= bench.MAX_RESULT_BYTES
        rows = [bench.strict_json(s) for s in raw.read_text().splitlines()]
        _, details = bench.aggregate(rows,s,profile,public)
        assert details['latencies_ns']==preview['latencies_ns']
        assert len(preview['decoys'])==21
        for k,pair in enumerate(preview['decoys']):
            need = set(range(7))-set(pair)
            tick,d,e,r = timing(directory/('trace-'+str(k)+'.jsonl'),need)
            assert tick + profile['initialization_ns']==preview['latencies_ns'][k]
            # Bound log volume. All observations come from the public profile.
            diag = [sid,k,tick,d,[x for x in e if x[0]<=tick and x[0]<105000000]]
            print('Packets',json.dumps(diag,separators=(',',':')))
            if sid.startswith('withhold') or tick+profile['initialization_ns']>=max(preview['latencies_ns'])-12000:
                for node in sorted(need):
                    print('Service',json.dumps([sid,k,node,r[node][:32]],separators=(',',':')))
        print('All logged public latencies matched',sid)
    assert bench.digest_paths(cfg.parent)==report['profile_sha256']
    assert bench.contract_digest(root)==report['contract_sha256']

    if '--sensitivity' not in sys.argv:
        return
    # Independent public test inputs. These do not change the scored profile.
    labels = [1003, 1183, 1246, 1287, *range(31001, 31009)]
    check = root/'.work/sensitivity'
    scenarios = check/'cases'
    dest = check/'output'
    scenarios.mkdir(parents=True)
    (dest/'cache').mkdir(parents=True)
    mounts = [(work/'simulation-package', '/package', False), (dest, '/output', True),
              (binary, '/tools/sim', False), (bench.isolation.lean_prefix(root), '/opt/lean', False),
              (scenarios, '/scenarios', False), (work/'simulation/cache', '/output/cache', False)]
    for label in labels:
        latencies = {}
        for s in profile['scenarios']:
            sid = s['id']
            # First set uses published simulator seed overrides directly.
            # Second set uses the documented public scenario derivation.
            seed = label if label < 31000 else bench.scenario_seed(dict(profile, master_seed=label), s, None)
            name = str(label) + '-' + sid
            (scenarios/(name+'.cfg')).write_text(bench.configuration(profile, s, seed))
            cmd = ['/tools/sim', 'run', '--config', '/scenarios/'+name+'.cfg', *args, '--out', '/output/'+name]
            assert report['library_sha256'] == bench.sha256_file(library)
            bench.isolation.run(root, check, 'simulate', cmd, mounts, check/(name+'.log'),
                                timeout=180, cwd='/output')
            raw = dest/name/'runs.jsonl'
            assert raw.is_file() and not raw.is_symlink() and raw.stat().st_size <= bench.MAX_RESULT_BYTES
            rows = [bench.strict_json(row) for row in raw.read_text().splitlines()]
            _, details = bench.aggregate(rows, s, profile, seed)
            latencies[sid] = details['latencies_ns']
            assert len(latencies[sid]) == 21
        assert set(latencies) == {'honest-behaving-n7','crash-n7','withhold-n7','split-brain-n7'}
        print('Sensitivity', json.dumps([label,latencies],separators=(',',':')), flush=True)
    assert bench.built_library(work/'simulation') == library
    assert report['library_sha256'] == bench.sha256_file(library)
    assert bench.digest_paths(cfg.parent) == report['profile_sha256']
    assert bench.contract_digest(root) == report['contract_sha256']

if __name__=='__main__':
    main()
