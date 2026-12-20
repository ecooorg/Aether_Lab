def subarrays_to_l0(values):
    """Number of non-empty contiguous subarrays whose sum equals 0."""
    history = [0]
    accumulated = 0
    result = 0
    for value in values:
        accumulated += value
        for item in history:
            if item == accumulated:
                result += 1
        history.append(accumulated)
    return result
