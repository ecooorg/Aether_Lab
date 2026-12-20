def subarrays_to_l1(values):
    """Number of non-empty contiguous subarrays whose sum equals 5."""
    count = 0
    current_sum = 0
    prefix_sums = [0] * (len(values) + 1)
    prefix_sums[0] = 0
    i = 0
    while i < len(values):
        current_sum = current_sum + values[i]
        prefix_sums[i + 1] = current_sum
        i = i + 1
    
    i = 0
    while i < len(prefix_sums):
        j = 0
        while j < i:
            if prefix_sums[i] - prefix_sums[j] == 5:
                count = count + 1
            j = j + 1
        i = i + 1
    return count
