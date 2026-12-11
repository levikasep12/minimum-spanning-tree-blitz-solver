#!/usr/bin/env python3
"""Minimum Spanning Tree Blitz solver.

Reads one graph from the only file in /input (``<id>.in``) and writes
the answer to /output/<id>.out. Falls back to stdin/stdout when /input
holds no test file (local use).

Case format: first line ``n m``, then ``m`` lines ``u v w`` with
0-based endpoints and an integer weight. The answer is the exact
total weight of the minimum spanning tree, or -1 when the graph is
not connected. All arithmetic stays in exact Python integers, so
totals past 2^53 stay exact.

Method: Kruskal, revised from a tuple-sort baseline after timing
the benchmark shapes (sparse, dense, many equal weights, chains):

  * Each edge is packed into one integer -- weight offset above the
    minimum weight, then the two endpoints in fixed-width fields --
    so the sort compares plain integers instead of tuples. On the
    dense shape this halves the sort-and-sweep time.
  * When the weight range is small (at most 262144 distinct values
    and no more buckets than edges), a counting sort replaces the
    comparison sort entirely: edges land in weight buckets and the
    sweep walks the buckets in order, which is where the
    many-equal-weights shape wins.
  * The union-find sweep (path halving, union by size, inlined
    finds) stops the moment the tree holds n-1 edges, so dense
    inputs never pay to examine the heavy tail of the sorted list.

Standard library only, deterministic: two runs write the same bytes.
"""

import os
import sys

COUNTING_MAX_RANGE = 262144


def solve(data: bytes) -> bytes:
    nums = list(map(int, data.split()))
    if len(nums) < 2:
        return b""
    n = nums[0]
    m = nums[1]
    if n <= 1:
        return b"0\n"
    # Guard against a declared edge count that disagrees with the
    # token stream: trust the tokens that are actually present.
    if len(nums) - 2 != 3 * m:
        m = (len(nums) - 2) // 3
    if m < n - 1:
        return b"-1\n"

    us = nums[2::3]
    vs = nums[3::3]
    ws = nums[4::3]
    del nums

    wmin = min(ws)
    wmax = max(ws)
    wrange = wmax - wmin
    nb = n.bit_length()
    mask = (1 << nb) - 1

    parent = list(range(n))
    size = [1] * n
    total = 0
    taken = 0
    need = n - 1

    if wrange <= COUNTING_MAX_RANGE and wrange <= m:
        buckets = [[] for _ in range(wrange + 1)]
        for u, v, w in zip(us, vs, ws):
            buckets[w - wmin].append((u << nb) | v)
        del us, vs, ws
        for bi, bucket in enumerate(buckets):
            w = bi + wmin
            for p in bucket:
                u = p >> nb
                v = p & mask
                if u == v:
                    continue
                ru = u
                while parent[ru] != ru:
                    parent[ru] = parent[parent[ru]]
                    ru = parent[ru]
                rv = v
                while parent[rv] != rv:
                    parent[rv] = parent[parent[rv]]
                    rv = parent[rv]
                if ru == rv:
                    continue
                if size[ru] < size[rv]:
                    ru, rv = rv, ru
                parent[rv] = ru
                size[ru] += size[rv]
                total += w
                taken += 1
                if taken == need:
                    break
            if taken == need:
                break
    else:
        sh = 2 * nb
        packed = [((w - wmin) << sh) | (u << nb) | v for w, u, v in zip(ws, us, vs)]
        del us, vs, ws
        packed.sort()
        for p in packed:
            v = p & mask
            u = (p >> nb) & mask
            if u == v:
                continue
            ru = u
            while parent[ru] != ru:
                parent[ru] = parent[parent[ru]]
                ru = parent[ru]
            rv = v
            while parent[rv] != rv:
                parent[rv] = parent[parent[rv]]
                rv = parent[rv]
            if ru == rv:
                continue
            if size[ru] < size[rv]:
                ru, rv = rv, ru
            parent[rv] = ru
            size[ru] += size[rv]
            total += (p >> sh) + wmin
            taken += 1
            if taken == need:
                break

    if taken != need:
        return b"-1\n"
    return (str(total) + "\n").encode()


def main() -> None:
    in_dir = "/input"
    case_path = None
    if os.path.isdir(in_dir):
        names = sorted(os.listdir(in_dir))
        for name in names:
            if name.endswith(".in"):
                case_path = os.path.join(in_dir, name)
                break
        if case_path is None and names:
            case_path = os.path.join(in_dir, names[0])
    if case_path is not None:
        with open(case_path, "rb") as f:
            data = f.read()
        out = solve(data)
        stem = os.path.basename(case_path)
        if stem.endswith(".in"):
            stem = stem[:-3]
        os.makedirs("/output", exist_ok=True)
        with open(os.path.join("/output", stem + ".out"), "wb") as f:
            f.write(out)
    else:
        sys.stdout.buffer.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
