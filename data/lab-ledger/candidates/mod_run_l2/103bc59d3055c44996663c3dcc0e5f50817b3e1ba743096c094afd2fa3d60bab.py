def mod_run_l2(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 4 (Python %); 0 for an empty list."""
    if not values:
        return 0
    max_run = 0
    current_run = 0
    last_remainder = None
    for val in values:
        remainder = val % 4
        if remainder == last_remainder:
            current_run += 1
        else:
            current_run = 1
            last_remainder = remainder
        if current_run > max_run:
            max_run = current_run
    return max_run
