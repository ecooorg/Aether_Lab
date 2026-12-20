def mod_run_l2(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 4 (Python %); 0 for an empty list."""
    if not values:
        return 0
    longest = 1
    current = 1
    for i in range(1, len(values)):
        if values[i] % 4 == values[i - 1] % 4:
            current += 1
        else:
            current = 1
        if current > longest:
            longest = current
    return longest
