def mod_run_l2(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 4 (Python %); 0 for an empty list."""
    if not values:
        return 0
    reminders = [v % 4 for v in values]
    groups = []
    idx = 0
    while idx < len(reminders):
        start = idx
        while idx < len(reminders) and reminders[idx] == reminders[start]:
            idx += 1
        groups.append(idx - start)
    return max(groups)
