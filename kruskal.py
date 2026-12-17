"""
Kruskal's Minimum Spanning Tree — slot assignment algorithm.

How it works:
  1. Build weighted edge list: each gate connects to zone slots.
       entry1 -> slots  1-10  weights 1-10  (= slot_id)
       entry2 -> slots 11-20  weights 1-10  (= slot_id - 10)
       Cross-zone fallback edges carry +20 penalty.
  2. Sort edges by weight ascending  (Kruskal greedy step).
  3. Union-Find: first edge whose slot endpoint is FREE gives
     the minimum-weight (nearest) slot assignment.
"""


class UnionFind:
    """Path-compressed, union-by-rank Union-Find."""

    def __init__(self, nodes):
        self.parent = {n: n for n in nodes}
        self.rank   = {n: 0 for n in nodes}

    def find(self, x):
        if self.parent[x] != x:
            self.parent[x] = self.find(self.parent[x])
        return self.parent[x]

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        return True


def _build_edges():
    """Build and return all gate-slot edges sorted by weight."""
    edges = []
    # Primary zone edges
    for i in range(1, 11):
        edges.append((i,        "entry1", "slot%d" % i))
    for i in range(11, 21):
        edges.append((i - 10,   "entry2", "slot%d" % i))
    # Cross-zone fallback with +20 penalty
    for i in range(1, 11):
        edges.append((i + 20,   "entry2", "slot%d" % i))
    for i in range(11, 21):
        edges.append((i - 10 + 20, "entry1", "slot%d" % i))
    edges.sort(key=lambda e: e[0])
    return edges


# Pre-built once at module import
_ALL_EDGES = _build_edges()


def kruskal_best_slot(gate, free_slot_ids):
    """
    Use Kruskal's MST to find the nearest free slot from *gate*.

    Parameters
    ----------
    gate          : str   'entry1' or 'entry2'
    free_slot_ids : list  integers of currently free slot IDs

    Returns
    -------
    dict  {"slot_id": int, "weight": int}  on success
    None  if no free slot is reachable
    """
    if not free_slot_ids:
        return None

    free_set = set("slot%d" % sid for sid in free_slot_ids)
    nodes    = set([gate]) | free_set
    uf       = UnionFind(nodes)

    for weight, a, b in _ALL_EDGES:
        if a != gate and b != gate:
            continue
        slot_node = b if a == gate else a
        if slot_node not in free_set:
            continue
        if uf.union(gate, slot_node):
            slot_id = int(slot_node.replace("slot", ""))
            return {"slot_id": slot_id, "weight": weight}

    return None
