"""CPM/PERT: dependency graph uses finish-to-start, zero lag."""
import math
from collections import deque
from statistics import NormalDist

EPS = 1e-8

def validate(rows):
    if not rows:
        raise ValueError('Tambahkan setidaknya satu aktivitas.')
    clean = []
    ids = set()
    for r in rows:
        i = str(r.get('id', '')).strip()
        name = str(r.get('nama', '')).strip()
        if not i or not name or i.lower() == 'nan' or name.lower() == 'nan':
            raise ValueError('ID dan nama wajib diisi.')
        if ',' in i:
            raise ValueError('ID tidak boleh mengandung koma.')
        if i in ids:
            raise ValueError(f'ID duplikat: {i}')
        ids.add(i)
        p = r.get('predecessor', '')
        if p is None or str(p).lower() == 'nan':
            p = ''
        preds = list(dict.fromkeys(x.strip() for x in str(p).split(',') if x.strip()))
        vals = {}
        for key in ['durasi_cpm', 'a', 'm', 'b']:
            try:
                v = float(r[key])
            except (KeyError, TypeError, ValueError):
                raise ValueError(f'{i}: {key} harus berupa angka.')
            if not math.isfinite(v) or v < 0:
                raise ValueError(f'{i}: {key} harus berhingga dan tidak negatif.')
            vals[key] = v
        if not vals['a'] <= vals['m'] <= vals['b']:
            raise ValueError(f'{i}: harus memenuhi a ≤ m ≤ b.')
        clean.append(dict(id=i, nama=name, predecessor=','.join(preds), **vals))
    pred = {r['id']: r['predecessor'].split(',') if r['predecessor'] else [] for r in clean}
    succ = {i: [] for i in pred}
    degree = {i: len(p) for i, p in pred.items()}
    for i, ps in pred.items():
        for p in ps:
            if p not in ids:
                raise ValueError(f'{i}: predecessor {p} tidak ditemukan.')
            if p == i:
                raise ValueError(f'{i}: tidak boleh bergantung pada dirinya sendiri.')
            succ[p].append(i)
    queue = deque(i for i in pred if degree[i] == 0)
    order = []
    while queue:
        i = queue.popleft()
        order.append(i)
        for s in succ[i]:
            degree[s] -= 1
            if degree[s] == 0:
                queue.append(s)
    if len(order) != len(clean):
        raise ValueError('Hubungan predecessor membentuk siklus.')
    return clean, pred, succ, order

def schedule(rows, field='durasi_cpm', max_paths=10000):
    clean, pred, succ, order = validate(rows)
    if field not in ('durasi_cpm', 'te'):
        raise ValueError('Jenis durasi tidak dikenal.')
    durations = {r['id']: (r['a']+4*r['m']+r['b'])/6 if field == 'te' else r[field] for r in clean}
    es, ef, ls, lf = {}, {}, {}, {}
    for i in order:
        es[i] = max((ef[p] for p in pred[i]), default=0)
        ef[i] = es[i]+durations[i]
    total = max(ef.values())
    for i in reversed(order):
        lf[i] = min((ls[s] for s in succ[i]), default=total)
        ls[i] = lf[i]-durations[i]
    slack = {i: ls[i]-es[i] for i in order}
    critical = {i for i in order if abs(slack[i]) < EPS}
    paths = []
    def walk(i, path):
        if not succ[i]:
            paths.append(path)
            if len(paths) > max_paths:
                raise ValueError('Lebih dari 10.000 jalur kritis: sederhanakan jaringan untuk menampilkan seluruh jalur.')
            return
        for s in succ[i]:
            if s in critical and abs(ef[i]-es[s]) < EPS:
                walk(s, path+[s])
    for i in order:
        if not pred[i] and i in critical:
            walk(i, [i])
    for path in paths:
        assert abs(sum(durations[i] for i in path)-total) < EPS
    names = {r['id']: r['nama'] for r in clean}
    table = [dict(id=i, nama=names[i], durasi=durations[i], ES=es[i], EF=ef[i], LS=ls[i], LF=lf[i], slack=0.0 if abs(slack[i]) < EPS else slack[i], kritis=i in critical) for i in order]
    return dict(duration=total, paths=paths, table=table, order=order, pred=pred, succ=succ)

def pert(rows, target):
    if not math.isfinite(target) or target < 0:
        raise ValueError('Target harus berhingga dan tidak negatif.')
    clean, _, _, _ = validate(rows)
    result = schedule(clean, 'te')
    variances = {r['id']: ((r['b']-r['a'])/6)**2 for r in clean}
    stats = []
    for path in result['paths']:
        variance = sum(variances[i] for i in path)
        sd = math.sqrt(variance)
        z = (target-result['duration'])/sd if sd > 0 else None
        prob = NormalDist().cdf(z) if z is not None else float(target >= result['duration']-EPS)
        stats.append(dict(jalur=' → '.join(path), varians=variance, standar_deviasi=sd, Z=z, probabilitas=prob))
    activity = [dict(id=r['id'], TE=(r['a']+4*r['m']+r['b'])/6, varians=variances[r['id']], standar_deviasi=math.sqrt(variances[r['id']])) for r in clean]
    return dict(schedule=result, activity=activity, path_stats=stats)
