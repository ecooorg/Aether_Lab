def subarrays_to_l1(values):
    """Number of non-empty contiguous subarrays whose sum equals 5."""
    count = 0
    running_sum = 0
    sums_seen = [0]
    for x in values:
        running_sum = running_sum + x
        target = running_sum - 5
        k = 0
        while k < len(sums_seen):
            if sums_seen[k] == target:
                count = count + 1
            k = k + 1
        sums_seen.append(running_sum)
    return count
