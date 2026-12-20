def subarrays_to_l2(values):
    """Number of non-empty contiguous subarrays whose sum equals -4."""
    seen = []
    seen.append(0)
    current_sum = 0
    total = 0
    for v in values:
        current_sum = current_sum + v
        target = current_sum - (-4)
        for s in seen:
            if s == target:
                total = total + 1
        seen.append(current_sum)
    return total
