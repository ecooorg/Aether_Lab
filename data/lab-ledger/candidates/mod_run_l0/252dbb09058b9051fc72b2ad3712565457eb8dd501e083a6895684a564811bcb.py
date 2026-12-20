def mod_run_l0(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 2 (Python %); 0 for an empty list."""
    if not values:
        return 0
    runs = []
    c = 1
    for i in range(1, len(values)):
        if (values[i] % 2) != (values[i - 1] % 2):
            runs.append(c)
            c = 0
        c += 1
    runs.append(c)
    return max(runs)
