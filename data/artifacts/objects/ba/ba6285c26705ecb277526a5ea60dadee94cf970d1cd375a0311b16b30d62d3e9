def longest_increasing_run(values):
    """Length of the longest strictly increasing contiguous run; 0 for an empty list."""
    if not values:
        return 0
    m = 1
    k = 1
    for i in range(len(values) - 1):
        if values[i + 1] > values[i]:
            k += 1
        else:
            if k > m:
                m = k
            k = 1
    if k > m:
        m = k
    return m
