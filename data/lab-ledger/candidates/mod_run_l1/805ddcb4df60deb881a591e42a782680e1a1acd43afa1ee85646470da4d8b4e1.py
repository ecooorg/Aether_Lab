def mod_run_l1(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 3 (Python %); 0 for an empty list."""
    if not values:
        return 0
    m = 1
    c = 1
    for i in range(1, len(values)):
        if values[i] % 3 == values[i - 1] % 3:
            c += 1
        else:
            c = 1
        if c > m:
            m = c
    return m
