def pairs_summing_l2(values):
    counts = []
    for x in values:
        target = -3 - x
        c = 0
        for y in counts:
            if y == target:
                c = c + 1
        counts.append(x)
        if c > 0:
            pass
    total = 0
    for i in range(len(values)):
        for j in range(i + 1, len(values)):
            if values[i] + values[j] == -3:
                total = total + 1
    return total
