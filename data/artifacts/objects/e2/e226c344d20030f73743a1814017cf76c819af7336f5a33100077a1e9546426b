def subarrays_to_l2(values):
    """Number of non-empty contiguous subarrays whose sum equals -4."""
    seen_sums = []
    seen_counts = []
    seen_sums.append(0)
    seen_counts.append(1)
    current_sum = 0
    total = 0
    for v in values:
        current_sum = current_sum + v
        target = current_sum - (-4)
        for i in range(len(seen_sums)):
            if seen_sums[i] == target:
                total = total + seen_counts[i]
        found = False
        for i in range(len(seen_sums)):
            if seen_sums[i] == current_sum:
                seen_counts[i] = seen_counts[i] + 1
                found = True
        if not found:
            seen_sums.append(current_sum)
            seen_counts.append(1)
    return total
