def balanced_mod_l0(values):
    """Length of the longest contiguous subarray with as many values divisible by 2 (Python %) as values not divisible by 2; 0 if there is none."""
    n = len(values)
    first_seen = [-2] * (2 * n + 1)
    offset = n
    first_seen[offset] = -1
    balance = 0
    max_len = 0
    for i in range(n):
        if values[i] % 2 == 0:
            balance += 1
        else:
            balance -= 1
        idx = balance + offset
        if first_seen[idx] != -2:
            length = i - first_seen[idx]
            if length > max_len:
                max_len = length
        else:
            first_seen[idx] = i
    return max_len
