def subarrays_to_l2(values):
    """Number of non-empty contiguous subarrays whose sum equals -4."""
    counts = []
    current_sum = 0
    counts.append((0, 1))
    total = 0
    for v in values:
        current_sum += v
        target = current_sum - (-4)
        found = 0
        for item in counts:
            if item[0] == target:
                found += item[1]
        total += found
        added = False
        new_counts = []
        for item in counts:
            if item[0] == current_sum:
                new_counts.append((item[0], item[1] + 1))
                added = True
            else:
                new_counts.append(item)
        if not added:
            new_counts.append((current_sum, 1))
        counts = new_counts
    return total
