import os
import sys

BIT = [1 << i for i in range(40)]

# Deterministic permutation orders for multi-seed greedy independent set.
PERMS = []
_seed = 1234567
for _ in range(8):
    _p = list(range(40))
    for _i in range(39, 0, -1):
        _seed = (_seed * 1103515245 + 12345) & 0x7FFFFFFF
        _j = _seed % (_i + 1)
        _p[_i], _p[_j] = _p[_j], _p[_i]
    PERMS.append(tuple(_p))
del _seed, _p, _i, _j


def _alpha(verts, adj, comp):
    """Exact independence number of one connected component.

    Max clique (MCS / BBMC style) on the complement graph: greedy coloring
    of the complement bounds any clique, branch from the highest color down.
    Vertices keep their original ids (no remap); adjacency is int bitmasks.
    """
    n = len(verts)
    if n == 1:
        return 1
    # Degree scan: cheap exact exits for paths/cycles/cliques, leaf reduction.
    maxdeg = 0
    mindeg = 99
    degsum = 0
    for v in verts:
        d = (adj[v] & comp).bit_count()
        degsum += d
        if d > maxdeg:
            maxdeg = d
        if d < mindeg:
            mindeg = d
    if maxdeg <= 2:
        # Connected path (has a leaf) or cycle.
        return (n + 1) // 2 if mindeg == 1 else n // 2
    if degsum == n * (n - 1):
        return 1
    if mindeg == 1:
        # Leaf reduction: alpha(G) = 1 + alpha(G - {leaf, parent}).
        mask = comp
        offset = 0
        while mask:
            leaf = 0
            parent = 0
            iso = 0
            m = mask
            while m:
                lsb = m & -m
                nb = adj[lsb.bit_length() - 1] & mask
                if not nb:
                    iso |= lsb
                elif not nb & (nb - 1):
                    leaf = lsb
                    parent = nb
                    break
                m ^= lsb
            if iso:
                offset += iso.bit_count()
                mask &= ~iso
                continue
            if not leaf:
                break
            offset += 1
            mask &= ~(leaf | parent)
        if not mask:
            return offset
        # Remaining graph may be disconnected; solve each component.
        total = offset
        unseen = mask
        while unseen:
            seed = unseen & -unseen
            sub = seed
            frontier = seed
            while frontier:
                nxt = 0
                f = frontier
                while f:
                    lsb = f & -f
                    nxt |= adj[lsb.bit_length() - 1]
                    f ^= lsb
                frontier = nxt & mask & ~sub
                sub |= frontier
            unseen &= ~sub
            sub_verts = []
            c = sub
            while c:
                lsb = c & -c
                sub_verts.append(lsb.bit_length() - 1)
                c ^= lsb
            total += _alpha(sub_verts, adj, sub)
        return total
    cadj = [0] * 40
    for v in verts:
        cadj[v] = comp ^ BIT[v] ^ (adj[v] & comp)

    # Lower bound: multi-seed greedy independent set (original graph).
    best = 0
    seeds = 6 if n >= 24 else 3
    in_comp = comp
    for s in range(seeds):
        blocked = 0
        cnt = 0
        for v in PERMS[s]:
            if in_comp & BIT[v] and not blocked & BIT[v]:
                cnt += 1
                blocked |= BIT[v] | adj[v]
        if cnt > best:
            best = cnt

    # Upper bound: greedy maximal matching -> alpha <= n - matching.
    matched = 0
    matching = 0
    for v in verts:
        if not matched & BIT[v]:
            nb = adj[v] & comp & ~matched
            if nb:
                matched |= BIT[v] | (nb & -nb)
                matching += 1
    if best >= n - matching:
        return best

    # Color-cutoff numbering: exact colors 1..cutoff, remaining vertices
    # capped at cutoff+1 (their exact color cannot prune anything, since
    # cutoff = best - rsize; capped vertices are never used to prune).
    def numbering(p_mask, cutoff):
        vs = []
        cs = []
        color = 0
        rem = p_mask
        while rem and color < cutoff:
            color += 1
            avail = rem
            while avail:
                lsb = avail & -avail
                u = lsb.bit_length() - 1
                vs.append(u)
                cs.append(color)
                rem ^= lsb
                avail &= ~(lsb | cadj[u])
        cap = cutoff + 1
        while rem:
            lsb = rem & -rem
            vs.append(lsb.bit_length() - 1)
            cs.append(cap)
            rem ^= lsb
        return vs, cs

    def expand(rsize, vs, cs, mask, cutoff):
        nonlocal best
        cur = mask
        i = len(vs) - 1
        while i >= 0:
            if cs[i] <= cutoff and rsize + cs[i] <= best:
                return
            v = vs[i]
            cur ^= BIT[v]
            new_p = cur & cadj[v]
            if new_p:
                child_cutoff = best - rsize - 1
                nvs, ncs = numbering(new_p, child_cutoff)
                if ncs[-1] > child_cutoff or rsize + 1 + ncs[-1] > best:
                    expand(rsize + 1, nvs, ncs, new_p, child_cutoff)
            elif rsize + 1 > best:
                best = rsize + 1
            i -= 1

    vs, cs = numbering(comp, best)
    expand(0, vs, cs, comp, best)
    return best


def _mvc(n, adj):
    mask = 0
    for v in range(n):
        if adj[v]:
            mask |= BIT[v]
    if not mask:
        return 0
    total = 0
    unseen = mask
    while unseen:
        seed = unseen & -unseen
        comp = seed
        frontier = seed
        while frontier:
            nxt = 0
            f = frontier
            while f:
                lsb = f & -f
                nxt |= adj[lsb.bit_length() - 1]
                f ^= lsb
            frontier = nxt & mask & ~comp
            comp |= frontier
        unseen &= ~comp
        verts = []
        c = comp
        while c:
            lsb = c & -c
            verts.append(lsb.bit_length() - 1)
            c ^= lsb
        total += len(verts) - _alpha(verts, adj, comp)
    return total


def solve_bytes(data):
    nums = list(map(int, data.split()))
    if not nums:
        return ""
    t = nums[0]
    p = 1
    out = []
    for _ in range(t):
        n = nums[p]
        m = nums[p + 1]
        p += 2
        adj = [0] * n
        end = p + 2 * m
        it = iter(nums[p:end])
        for u, v in zip(it, it):
            adj[u] |= BIT[v]
            adj[v] |= BIT[u]
        p = end
        out.append(str(_mvc(n, adj)))
    return "\n".join(out) + "\n"


def main():
    in_dir = os.environ.get("VC_INPUT_DIR", "/input")
    out_dir = os.environ.get("VC_OUTPUT_DIR", "/output")
    try:
        names = os.listdir(in_dir)
    except OSError:
        names = []
    if names:
        name = names[0]
        with open(os.path.join(in_dir, name), "rb") as f:
            data = f.read()
        result = solve_bytes(data)
        out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
        with open(os.path.join(out_dir, out_name), "w") as f:
            f.write(result)
    else:
        sys.stdout.write(solve_bytes(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
