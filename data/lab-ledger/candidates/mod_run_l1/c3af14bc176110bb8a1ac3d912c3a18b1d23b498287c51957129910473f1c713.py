def mod_run_l1(values):
    if not values:
        return 0
    longest = 0
    current_run = 0
    last_remainder = -1
    for value in values:
        remainder = value % 3
        if remainder == last_remainder:
            current_run += 1
        else:
            if current_run > longest:
                longest = current_run
            current_run = 1
            last_remainder = remainder
    if current_run > longest:
        longest = current_run
    return longest
