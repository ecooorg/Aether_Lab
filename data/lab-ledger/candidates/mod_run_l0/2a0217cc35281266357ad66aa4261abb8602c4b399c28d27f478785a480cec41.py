def mod_run_l0(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 2 (Python %); 0 for an empty list."""
    if not values:
        return 0
    max_len = 1
    curr_len = 1
    prev = values[0] % 2
    for x in values[1:]:
        rem = x % 2
        if rem == prev:
            curr_len += 1
        else:
            curr_len = 1
            prev = rem
        if curr_len > max_len:
            max_len = curr_len
    return max_len
