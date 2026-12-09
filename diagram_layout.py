"""Tata letak diagram AON berlapis (atas -> bawah).

Modul ini murni Python (tanpa Streamlit/Plotly) agar mudah diuji.

Aturan:
- Level aktivitas = rantai predecessor terpanjang (aktivitas awal di level 0).
- Hubungan yang melompati level disambung lewat node maya (virtual) agar garis
  tidak menembus kotak aktivitas lain.
- Urutan kiri-kanan dalam satu level ditentukan rata-rata posisi induknya
  (barycenter) supaya garis saling silang sesedikit mungkin.
"""


def layered_layout(order, pred):
    order = [str(i) for i in order]
    pred = {str(k): [str(p) for p in v] for k, v in pred.items()}

    level = {}
    for i in order:
        level[i] = max((level[p] + 1 for p in pred.get(i, []) if p in level), default=0)

    parents = {i: [] for i in order}
    chains = {}          # (u, v) -> [u, (node maya...), v]
    virtual = []         # daftar node maya, urutan deterministik

    for v in order:
        for u in pred.get(v, []):
            if u not in level:
                continue
            chain = [u]
            for k in range(1, level[v] - level[u]):
                vid = f"{u}->{v}#{k}"
                level[vid] = level[u] + k
                parents[vid] = [chain[-1]]
                virtual.append(vid)
                chain.append(vid)
            chain.append(v)
            parents[v].append(chain[-2])
            chains[(u, v)] = chain

    groups = {}
    for i in order:
        groups.setdefault(level[i], []).append(i)
    for vid in virtual:
        groups.setdefault(level[vid], []).append(vid)

    x = {}   # posisi lajur (satuan lajur, 0 = tengah)
    for lv in sorted(groups):
        nodes = groups[lv]
        if lv > 0:
            def bary(n):
                xs = [x[q] for q in parents.get(n, []) if q in x]
                return sum(xs) / len(xs) if xs else 0.0
            nodes = sorted(nodes, key=bary)
            groups[lv] = nodes
        n = len(nodes)
        for idx, node in enumerate(nodes):
            x[node] = idx - (n - 1) / 2

    return dict(
        level=level,
        x=x,
        chains=chains,
        virtual=set(virtual),
        groups=groups,
        max_level=max(level.values(), default=0),
        max_cols=max((len(g) for g in groups.values()), default=1),
    )
