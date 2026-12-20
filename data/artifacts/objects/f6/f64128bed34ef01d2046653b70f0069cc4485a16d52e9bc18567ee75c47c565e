def mod_run_l1(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 3 (Python %); 0 for an empty list."""
    if not values:
        return 0
    max_len = 1
    curr_len = 1
    prev = values[0] % 3
    for v in values[1:]:
        curr = v % 3
        if curr == prev:
            curr_len += 1
        else:
            if curr_len > max_len:
                max_len = curr_len
            curr_len = 1
            prev = curr
    if curr_len > max_len:
        max_len = curr_len
    return max_len
