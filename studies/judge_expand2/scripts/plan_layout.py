"""Layout of the second supports set (mechanics): per writer module, the sound-item ids, hard flags and fault-type
triples. Triples A = (t2, t4, t6), B = (t3, t5, t7), C = (t2, t5, t7), D = (t3, t4, t6), in cycles A B C D with A and
B hard, C and D ordinary, so that every fault type falls on 2 hard and 2 ordinary sound items per cycle (the first set
alternated hard flags, which put t2 and t5 on hard items more often). A writer with a remainder of two gets one extra
A and B, one hard and one ordinary; the remainders are arranged so that the whole set has 50 of each type, 25 on hard
and 25 on ordinary sound items, and 50 hard and 50 ordinary sound items.
"""
A, B, C, D = ("t2", "t4", "t6"), ("t3", "t5", "t7"), ("t2", "t5", "t7"), ("t3", "t4", "t6")
CYCLE = ((A, True), (B, True), (C, False), (D, False))

# module: (reference, matter, id prefix, number of sound items, hard flags of the remainder (A, B))
LAYOUT = {
    "src_strempke": ("strempke", "real_19082775", "sz", 24, None),
    "src_friedebach": ("friedebach", "real_19082775", "fz", 6, (True, False)),
    "src_vladimirova": ("vladimirova", "real_19658292", "vz", 18, (False, True)),
    "src_denton": ("denton", "real_19658292", "dz", 30, (True, False)),
    "src_shinde": ("shinde", "real_19658292", "hz", 22, (False, True)),
}


def triples_for(module):
    ref, mid, prefix, n, rem = LAYOUT[module]
    out = []
    for i in range(n - (n % 4)):
        t, h = CYCLE[i % 4]
        out.append((f"{prefix}{i + 1}", h, t))
    if n % 4:
        assert n % 4 == 2 and rem
        out.append((f"{prefix}{n - 1}", rem[0], A))
        out.append((f"{prefix}{n}", rem[1], B))
    return out


if __name__ == "__main__":
    from collections import Counter
    c, h = Counter(), Counter()
    for m in LAYOUT:
        for gid, hard, ts in triples_for(m):
            h[hard] += 1
            for t in ts:
                c[(t, "hard" if hard else "ordinary")] += 1
        print(m, [(g, hd, "".join(x[1] for x in ts)) for g, hd, ts in triples_for(m)])
    print(sorted(c.items()), h)
