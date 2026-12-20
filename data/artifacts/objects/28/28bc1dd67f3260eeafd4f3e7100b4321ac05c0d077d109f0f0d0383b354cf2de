def mod_run_l1(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 3 (Python %); 0 for an empty list."""
    if not values:
        return 0
    longest = 0
    current = 0
    prev_rem = -1
    for val in values:
        rem = val % 3
        if rem == prev_rem:
            current += 1
        else:
            current = 1
            prev_rem = rem
        if current > longest:
            longest = current
    return longest
