def balanced_mod_l0(values):
    """Length of the longest contiguous subarray with as many values divisible by 2 (Python %) as values not divisible by 2; 0 if there is none."""
    seen = [0] * (2 * len(values) + 1)
    offset = len(values)
    seen[offset] = 1
    curr = 0
    max_len = 0
    for i, v in enumerate(values):
        if v % 2 == 0:
            curr += 1
        else:
            curr -= 1
        idx = curr + offset
        if seen[idx] != 0:
            length = (i + 1) - (seen[idx] - 1)
            if length > max_len:
                max_len = length
        else:
            seen[idx] = i + 2
    return max_len
