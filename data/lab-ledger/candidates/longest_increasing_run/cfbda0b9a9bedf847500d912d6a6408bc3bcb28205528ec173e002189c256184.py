def longest_increasing_run(values):
    best = 0
    run = 0
    for i in range(len(values)):
        if i > 0 and values[i - 1] < values[i]:
            run = run + 1
        else:
            run = 1
        if run > best:
            best = run
    return best
