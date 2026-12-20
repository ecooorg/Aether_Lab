def mod_run_l2(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 4 (Python %); 0 for an empty list."""
    if not values:
        return 0
    runs = []
    curr = 1
    for i in range(1, len(values)):
        if values[i] % 4 == values[i - 1] % 4:
            curr += 1
        else:
            runs.append(curr)
            curr = 1
    runs.append(curr)
    return max(runs)
