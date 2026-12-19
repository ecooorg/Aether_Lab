def mod_run_l3(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 7 (Python %); 0 for an empty list."""
    if not values:
        return 0
    curr_len = 1
    max_len = 1
    rem = values[0] % 7
    for v in values[1:]:
        r = v % 7
        curr_len = curr_len + 1 if r == rem else 1
        rem = r
        if curr_len > max_len:
            max_len = curr_len
    return max_len
