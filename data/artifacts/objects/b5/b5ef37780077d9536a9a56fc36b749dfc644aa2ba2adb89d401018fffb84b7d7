def subarrays_to_l1(values):
    """Number of non-empty contiguous subarrays whose sum equals 5."""
    count = 0
    current_sum = 0
    prefix_sums = [0]
    for x in values:
        current_sum = current_sum + x
        prefix_sums = prefix_sums + [current_sum]
    
    i = 0
    while i < len(prefix_sums):
        j = 0
        while j < i:
            if prefix_sums[i] - prefix_sums[j] == 5:
                count = count + 1
            j = j + 1
        i = i + 1
    return count
