def pairs_summing_l1(values):
    """Number of index pairs i < j with values[i] + values[j] == 5."""
    seen_values = []
    seen_counts = []
    total_pairs = 0
    for x in values:
        target = 5 - x
        for i in range(len(seen_values)):
            if seen_values[i] == target:
                total_pairs = total_pairs + seen_counts[i]
        
        found = False
        for i in range(len(seen_values)):
            if seen_values[i] == x:
                seen_counts[i] = seen_counts[i] + 1
                found = True
        if not found:
            seen_values.append(x)
            seen_counts.append(1)
    return total_pairs
