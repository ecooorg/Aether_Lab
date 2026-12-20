def subarrays_to_l0(values):
    """Number of non-empty contiguous subarrays whose sum equals 0."""
    history = []
    total = 0
    prefix = 0
    for v in values:
        history.append(prefix)
        prefix += v
    history.append(prefix)
    history.sort()
    n = len(history)
    idx = 0
    while idx < n:
        start = idx
        while idx < n and history[idx] == history[start]:
            idx += 1
        count = idx - start
        total += count * (count - 1) // 2
    return total
