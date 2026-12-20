def pairs_summing_l3(values):
    """Number of index pairs i < j with values[i] + values[j] == 11."""
    seen = []
    counts = []
    total = 0
    for x in values:
        y = 11 - x
        found = 0
        idx = 0
        while idx < len(seen):
            if seen[idx] == y:
                found = counts[idx]
                break
            idx += 1
        total += found
        
        known = 0
        idx = 0
        while idx < len(seen):
            if seen[idx] == x:
                counts[idx] += 1
                known = 1
                break
            idx += 1
        if not known:
            seen.append(x)
            counts.append(1)
    return total
