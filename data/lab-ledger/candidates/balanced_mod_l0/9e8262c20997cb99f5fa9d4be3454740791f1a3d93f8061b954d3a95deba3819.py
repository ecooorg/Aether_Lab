def balanced_mod_l0(values):
    """Length of the longest contiguous subarray with as many values divisible by 2 (Python %) as values not divisible by 2; 0 if there is none."""
    n = len(values)
    first_occurrence = [-2] * (2 * n + 1)
    offset = n
    first_occurrence[offset] = -1
    curr = 0
    max_len = 0
    for i in range(n):
        if values[i] % 2 == 0:
            curr += 1
        else:
            curr -= 1
        idx = curr + offset
        if first_occurrence[idx] != -2:
            length = i - first_occurrence[idx]
            if length > max_len:
                max_len = length
        else:
            first_occurrence[idx] = i
    return max_len
