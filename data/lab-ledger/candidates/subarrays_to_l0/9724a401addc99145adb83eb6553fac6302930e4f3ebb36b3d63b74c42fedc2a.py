def subarrays_to_l0(values):
    """Number of non-empty contiguous subarrays whose sum equals 0."""
    history = []
    current = 0
    result = 0
    for number in values:
        history.append(current)
        current += number
        for past in history:
            if past == current:
                result += 1
    return result
