def subarrays_to_l0(values):
    """Number of non-empty contiguous subarrays whose sum equals 0."""
    history = []
    accum = 0
    total = 0
    for val in values:
        history.append(accum)
        accum += val
    history.append(accum)
    history.sort()
    idx = 0
    limit = len(history)
    while idx < limit:
        next_idx = idx
        while next_idx < limit and history[next_idx] == history[idx]:
            next_idx += 1
        span = next_idx - idx
        total += span * (span - 1) // 2
        idx = next_idx
    return total
