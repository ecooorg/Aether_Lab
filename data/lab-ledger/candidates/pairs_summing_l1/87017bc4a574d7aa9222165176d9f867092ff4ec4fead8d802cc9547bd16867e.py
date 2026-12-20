def pairs_summing_l1(values):
    """Number of index pairs i < j with values[i] + values[j] == 5."""
    seen = set()
    counts = []
    for x in values:
        counts.append(0)
    total = 0
    idx = 0
    for x in values:
        target = 5 - x
        c = 0
        for i in range(idx):
            if values[i] == target:
                c += 1
        total += c
        idx += 1
    return total
