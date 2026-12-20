def mod_run_l0(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 2 (Python %); 0 for an empty list."""
    if not values:
        return 0
    runs = []
    curr = 1
    for i, v in enumerate(values):
        if i == 0:
            continue
        if (v % 2) == (values[i - 1] % 2):
            curr += 1
        else:
            runs.append(curr)
            curr = 1
    runs.append(curr)
    return max(runs)
