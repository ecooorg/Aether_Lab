def subarrays_to_l3(values):
    """Number of non-empty contiguous subarrays whose sum equals 10."""
    count = 0
    current_sum = 0
    prefix_sums = [0]
    for v in values:
        current_sum += v
        target = current_sum - 10
        for p in prefix_sums:
            if p == target:
                count += 1
        prefix_sums.append(current_sum)
    return count
