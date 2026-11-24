"""Independent graph oracle retained from the verified NetLogo M1 tests."""
def graph_metrics(market, edges):
    groups = {int(r['customer_id']):int(r['community_id']) for r in market}
    adj = {i:set() for i in groups}
    within = 0
    for r in edges:
        a,b = int(r['source']),int(r['target'])
        assert a in adj and b in adj and a < b, 'Invalid or unordered endpoints'
        assert b not in adj[a], 'Duplicate edge'
        assert int(r['source_community']) == groups[a]
        assert int(r['target_community']) == groups[b]
        adj[a].add(b); adj[b].add(a)
        within += groups[a] == groups[b]
        assert 0.3 <= float(r['tie_trust']) <= 0.9
    n,m = len(adj),len(edges)
    remaining = set(adj)
    components = []
    while remaining:
        start = min(remaining); remaining.remove(start)
        stack = [start]; size = 0
        while stack:
            v=stack.pop(); size += 1
            unseen = adj[v] & remaining
            remaining -= unseen; stack.extend(unseen)
        components.append(size)
    csum=closed=possible=0
    for v, neighbors in adj.items():
        d=len(neighbors)
        if d < 2: continue
        pairs = sum(1 for a in neighbors for b in neighbors if a < b and b in adj[a])
        csum += 2*pairs/(d*(d-1))
        closed += 2*pairs; possible += d*(d-1)
    modularity=None
    if m:
        modularity=0
        for g in set(groups.values()):
            nodes={i for i in adj if groups[i]==g}
            inside=sum(len(adj[i] & nodes) for i in nodes)/2
            deg=sum(len(adj[i]) for i in nodes)
            modularity += inside/m - (deg/(2*m))**2
    return {'population':n,'edges':m,'within_edges':within,'between_edges':m-within,
            'components':len(components),'largest_component_share':max(components)/n,
            'isolates':sum(not v for v in adj.values()),'mean_degree':2*m/n,
            'mean_clustering':csum/n,'transitivity':closed/possible if possible else 0,
            'assigned_modularity':modularity}
