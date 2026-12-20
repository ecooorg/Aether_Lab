def balanced_mod_l0(values):
    """Length of the longest contiguous subarray with as many values divisible by 2 (Python %) as values not divisible by 2; 0 if there is none."""
    n = len(values)
    first_seen = [-2] * (2 * n + 2)
    offset = n + 1
    first_seen[offset] = -1
    curr = 0
    max_len = 0
    for i in range(n):
        if values[i] % 2 == 0:
            curr += 1
        else:
            curr -= 1
        idx = curr + offset
        if first_seen[idx] < -1:
            first_seen[idx] = i
        else:
            length = i - first_seen[idx]
            if length > max_len:
                max_len = length
    return max_len
