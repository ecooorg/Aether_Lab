def longest_increasing_run(values):
    best = 0
    run = 0
    for i in range(len(values)):
        if i > 0 and values[i] - values[i - 1] >= 1:
            run = run + 1
        else:
            run = 1
        if run > best:
            best = run
    return best
