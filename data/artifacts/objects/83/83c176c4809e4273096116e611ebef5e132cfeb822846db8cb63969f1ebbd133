def balanced_mod_l0(values):
    """Length of the longest contiguous subarray with as many values divisible by 2 (Python %) as values not divisible by 2; 0 if there is none."""
    n = len(values)
    mapping = [-2] * (2 * n + 1)
    shift = n
    mapping[shift] = -1
    total = 0
    longest = 0
    for idx, val in enumerate(values):
        if val % 2 == 0:
            total += 1
        else:
            total -= 1
        pos = total + shift
        if mapping[pos] != -2:
            span = idx - mapping[pos]
            if span > longest:
                longest = span
        else:
            mapping[pos] = idx
    return longest
