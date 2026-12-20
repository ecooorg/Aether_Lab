def mod_run_l2(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 4 (Python %); 0 for an empty list."""
    if not values:
        return 0
    max_count = 0
    current_count = 0
    previous_remainder = None
    for number in values:
        remainder = number % 4
        if remainder == previous_remainder:
            current_count += 1
        else:
            previous_remainder = remainder
            current_count = 1
        if current_count > max_count:
            max_count = current_count
    return max_count
