def subarrays_to_l0(values):
    """Number of non-empty contiguous subarrays whose sum equals 0."""
    history = [0]
    current = 0
    result = 0
    for number in values:
        current += number
        for past in history:
            if past == current:
                result += 1
        history.append(current)
    return result
