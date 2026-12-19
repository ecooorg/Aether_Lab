def mod_run_l0(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 2 (Python %); 0 for an empty list."""
    if not values:
        return 0
    p = [x % 2 for x in values]
    m = 1
    c = 1
    for i in range(1, len(p)):
        if p[i] == p[i - 1]:
            c += 1
        else:
            if c > m:
                m = c
            c = 1
    return m if c < m else c
