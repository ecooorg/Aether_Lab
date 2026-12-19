def subarrays_to_l0(values):
    """Number of non-empty contiguous subarrays whose sum equals 0."""
    seen = []
    prefix = 0
    total = 0
    for x in values:
        seen.append(prefix)
        prefix += x
    seen.append(prefix)
    seen.sort()
    i = 0
    n = len(seen)
    while i < n:
        j = i
        while j < n and seen[j] == seen[i]:
            j += 1
        k = j - i
        total += k * (k - 1) // 2
        i = j
    return total
