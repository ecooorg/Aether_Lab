def subarrays_to_l2(values):
    """Number of non-empty contiguous subarrays whose sum equals -4."""
    count = 0
    current_sum = 0
    seen_sums = []
    seen_sums.append(0)
    for x in values:
        current_sum = current_sum + x
        target = current_sum - (-4)
        for s in seen_sums:
            if s == target:
                count = count + 1
        seen_sums.append(current_sum)
    return count
