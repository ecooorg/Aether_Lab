def subarrays_to_l0(values):
    """Number of non-empty contiguous subarrays whose sum equals 0."""
    history = [0]
    current = 0
    count = 0
    for val in values:
        current += val
        for past in history:
            if past == current:
                count += 1
        history.append(current)
    return count
