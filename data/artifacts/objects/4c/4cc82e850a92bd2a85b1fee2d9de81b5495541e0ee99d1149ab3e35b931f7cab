def balanced_mod_l0(values):
    """Length of the longest contiguous subarray with as many values divisible by 2 (Python %) as values not divisible by 2; 0 if there is none."""
    n = len(values)
    seen_indices = [-1] * (2 * n + 1)
    offset = n
    seen_indices[offset] = -1
    curr = 0
    max_len = 0
    for i in range(n):
        if values[i] % 2 == 0:
            curr += 1
        else:
            curr -= 1
        idx = curr + offset
        if seen_indices[idx] >= -1:
            if seen_indices[idx] == -1 and idx == offset:
                length = i + 1
                if length > max_len:
                    max_len = length
            elif seen_indices[idx] != -1:
                length = i - seen_indices[idx]
                if length > max_len:
                    max_len = length
            if seen_indices[idx] == -1 and idx != offset:
                seen_indices[idx] = i
        if seen_indices[idx] == -1 and idx != offset:
            seen_indices[idx] = i
    return max_len
