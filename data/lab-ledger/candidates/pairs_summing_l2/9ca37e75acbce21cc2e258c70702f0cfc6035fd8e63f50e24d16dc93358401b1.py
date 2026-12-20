def pairs_summing_l2(values):
    """Number of index pairs i < j with values[i] + values[j] == -3."""
    counts = []
    seen = []
    total = 0
    for x in values:
        target = -3 - x
        idx = 0
        found = 0
        while idx < len(seen):
            if seen[idx] == target:
                found = counts[idx]
                idx = len(seen)
            else:
                idx += 1
        total += found
        
        match_idx = 0
        added = 0
        while match_idx < len(seen):
            if seen[match_idx] == x:
                counts[match_idx] += 1
                added = 1
                match_idx = len(seen)
            else:
                match_idx += 1
        if added == 0:
            seen.append(x)
            counts.append(1)
    return total
