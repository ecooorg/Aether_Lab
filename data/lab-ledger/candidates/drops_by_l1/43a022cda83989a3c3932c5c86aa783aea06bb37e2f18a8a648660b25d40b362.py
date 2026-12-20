def drops_by_l1(values):
    count = 0
    for i in range(len(values)):
        for j in range(i + 1, len(values)):
            if values[i] - values[j] >= 3:
                count = count + 1
    return count
