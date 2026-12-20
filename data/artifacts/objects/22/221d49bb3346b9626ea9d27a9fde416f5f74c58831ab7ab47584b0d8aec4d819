def subarrays_to_l2(values):
    """Number of non-empty contiguous subarrays whose sum equals -4."""
    count = 0
    running_sum = 0
    seen_sums = []
    seen_sums.append(0)
    for v in values:
        running_sum = running_sum + v
        target = running_sum - (-4)
        for s in seen_sums:
            if s == target:
                count = count + 1
        seen_sums.append(running_sum)
    return count
