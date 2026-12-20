def mod_run_l3(values):
    if not values:
        return 0
    res = 1
    cur = 1
    for i in range(1, len(values)):
        if values[i] % 7 == values[i - 1] % 7:
            cur += 1
        else:
            cur = 1
        if cur > res:
            res = cur
    return res
