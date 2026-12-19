def mod_run_l1(values):
    best = 0
    run = 0
    for i in range(len(values)):
        if i > 0 and values[i - 1] % 3 == values[i] % 3:
            run = run + 1
        else:
            run = 1
        if run > best:
            best = run
    return best
