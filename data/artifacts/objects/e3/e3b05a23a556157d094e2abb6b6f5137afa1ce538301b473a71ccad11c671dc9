def balanced_mod_l0(values):
    best = 0
    for i in range(len(values)):
        balance = 0
        for j in range(i, len(values)):
            if values[j] % 2 == 0:
                balance = balance + 1
            else:
                balance = balance - 1
            if balance == 0:
                best = max(best, j - i + 1)
    return best
