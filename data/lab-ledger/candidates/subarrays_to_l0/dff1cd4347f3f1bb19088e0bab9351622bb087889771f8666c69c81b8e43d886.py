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
    length = len(history)
    while idx < length:
        next_idx = idx
        while next_idx < length and history[next_idx] == history[idx]:
            next_idx += 1
        count = next_idx - idx
        total += count * (count - 1) // 2
        idx = next_idx
    return total
