def subarrays_to_l0(values):
    """Number of non-empty contiguous subarrays whose sum equals 0."""
    seen = []
    prefix = 0
    total = 0
    for x in values:
        seen.append(prefix)
        prefix += x
        target = prefix
        for prev in seen:
            if prev == target:
                total += 1
    return total
