def mod_run_l1(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 3 (Python %); 0 for an empty list."""
    if not values:
        return 0
    runs = []
    c = 1
    for i in range(1, len(values)):
        if (values[i] % 3) == (values[i - 1] % 3):
            c += 1
        else:
            runs.append(c)
            c = 1
    runs.append(c)
    return max(runs)
