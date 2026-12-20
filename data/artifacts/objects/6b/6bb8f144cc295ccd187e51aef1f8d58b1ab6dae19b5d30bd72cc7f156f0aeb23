def lis_gap_l0(values):
    if len(values) == 0:
        return 0
    best = [1] * len(values)
    for i in range(len(values)):
        for j in range(i):
            if values[i] - values[j] >= 2 and best[j] + 1 > best[i]:
                best[i] = best[j] + 1
    return max(best)
