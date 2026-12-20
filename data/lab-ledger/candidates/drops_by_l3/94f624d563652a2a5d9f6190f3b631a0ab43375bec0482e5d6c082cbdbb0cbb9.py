def drops_by_l3(values):
    count = 0
    n = len(values)
    for i in range(n):
        for j in range(i + 1, n):
            if values[i] - values[j] >= 10:
                count += 1
    return count
