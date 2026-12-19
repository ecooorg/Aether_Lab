def subarrays_to_l1(values):
    """Number of non-empty contiguous subarrays whose sum equals 5."""
    count = 0
    current_sum = 0
    seen = []
    seen.append(0)
    i = 0
    while i < len(values):
        current_sum = current_sum + values[i]
        target = current_sum - 5
        j = 0
        while j < len(seen):
            if seen[j] == target:
                count = count + 1
            j = j + 1
        seen.append(current_sum)
        i = i + 1
    return count
