def pairs_summing_l1(values):
    """Number of index pairs i < j with values[i] + values[j] == 5."""
    count = 0
    seen = []
    for x in values:
        target = 5 - x
        for prev in seen:
            if prev == target:
                count += 1
        seen.append(x)
    return count
