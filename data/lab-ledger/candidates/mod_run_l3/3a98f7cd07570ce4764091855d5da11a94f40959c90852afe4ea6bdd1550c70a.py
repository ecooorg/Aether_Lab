def mod_run_l3(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 7 (Python %); 0 for an empty list."""
    if not values:
        return 0
    longest = 0
    current = 0
    previous = None
    for item in values:
        remainder = item % 7
        if remainder == previous:
            current += 1
        else:
            current = 1
            previous = remainder
        if current > longest:
            longest = current
    return longest
