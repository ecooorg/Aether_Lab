def subarrays_to_l1(values):
    """Number of non-empty contiguous subarrays whose sum equals 5."""
    count = 0
    s = 0
    seen = []
    seen.append(0)
    for x in values:
        s = s + x
        target = s - 5
        for p in seen:
            if p == target:
                count = count + 1
        seen.append(s)
    return count
