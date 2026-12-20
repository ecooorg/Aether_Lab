def subarrays_to_l0(values):
    """Number of non-empty contiguous subarrays whose sum equals 0."""
    history = []
    prefix = 0
    total = 0
    for x in values:
        history.append(prefix)
        prefix += x
    history.append(prefix)
    history.sort()
    i = 0
    length = len(history)
    while i < length:
        j = i
        while j < length and history[j] == history[i]:
            j += 1
        count = j - i
        total += count * (count - 1) // 2
        i = j
    return total
