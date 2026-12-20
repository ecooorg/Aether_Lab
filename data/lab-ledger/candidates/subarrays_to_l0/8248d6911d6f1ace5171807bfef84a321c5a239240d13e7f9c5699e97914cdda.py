def subarrays_to_l0(values):
    """Number of non-empty contiguous subarrays whose sum equals 0."""
    counts = []
    prefix = 0
    count = 0
    for x in values:
        counts.append(prefix)
        prefix += x
    counts.append(prefix)
    counts.sort()
    total = 0
    i = 0
    n = len(counts)
    while i < n:
        j = i
        while j < n and counts[j] == counts[i]:
            j += 1
        k = j - i
        total += k * (k - 1) // 2
        i = j
    return total
