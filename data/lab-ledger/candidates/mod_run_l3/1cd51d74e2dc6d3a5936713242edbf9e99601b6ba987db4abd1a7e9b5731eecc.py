def mod_run_l3(values):
    best = 0
    run = 0
    for i in range(len(values)):
        if i > 0 and values[i - 1] % 7 == values[i] % 7:
            run = run + 1
        else:
            run = 1
        if run > best:
            best = run
    return best
