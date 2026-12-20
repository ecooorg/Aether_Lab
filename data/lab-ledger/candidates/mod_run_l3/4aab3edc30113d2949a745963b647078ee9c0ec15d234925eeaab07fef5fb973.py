def mod_run_l3(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 7 (Python %); 0 for an empty list."""
    if not values:
        return 0
    longest = 0
    current = 0
    last_remainder = None
    for item in values:
        rem = item % 7
        if rem == last_remainder:
            current += 1
        else:
            current = 1
            last_remainder = rem
        if current > longest:
            longest = current
    return longest
