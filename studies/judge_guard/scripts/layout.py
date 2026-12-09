"""Layout of the guard set (mechanics): per writer module, the sound-item (base) ids, hard flags and the two rubric
points planted on each base (one bad item per point). Points: P1 claim scope, P2 interview, P3 conventional, P4 own
document (GUARD_RUBRIC order). Pairs (P1,P2) (P1,P3) (P1,P4) (P2,P3) (P2,P4) (P3,P4) in cycles; hard = (block + pair
index + module parity) even, so hard bases spread evenly over pairs and points. 150 bases x 2 faults = 300 bad items, 75 per point.
"""
PAIRS = ((1, 2), (1, 3), (1, 4), (2, 3), (2, 4), (3, 4))
# module: (matter, id prefix, number of bases (multiple of 6), minimum owner flips, minimum own-document controls)
LAYOUT = {
    "src_saw_a": ("real_19082775", "sa", 30, 5, 5),
    "src_saw_b": ("real_19082775", "sb", 30, 5, 5),
    "src_bio_a": ("real_19658292", "ba", 30, 5, 5),
    "src_bio_b": ("real_19658292", "bb", 30, 5, 5),
    "src_cam": ("real_18411942", "c", 30, 5, 5),
}


def bases_for(module):
    matter, prefix, n, _, _ = LAYOUT[module]
    off = list(LAYOUT).index(module) % 2  # alternate the parity per module, so hard bases spread over the points
    out = []
    for pos in range(n):
        block, i = divmod(pos, 6)
        out.append((f"{prefix}{pos + 1}", (block + i + off) % 2 == 0, PAIRS[i]))
    return out


if __name__ == "__main__":
    from collections import Counter
    c, h = Counter(), Counter()
    for m in LAYOUT:
        for bid, hard, pair in bases_for(m):
            h[hard] += 1
            for p in pair:
                c[(p, hard)] += 1
        print(m, [(b, hd, pr) for b, hd, pr in bases_for(m)][:8], "...")
    print(sorted(c.items()), h)
