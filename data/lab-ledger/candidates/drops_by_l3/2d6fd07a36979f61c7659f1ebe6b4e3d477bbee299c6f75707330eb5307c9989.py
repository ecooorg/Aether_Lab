def drops_by_l3(values):
    count = 0
    length = len(values)
    for i in range(length):
        val_i = values[i]
        for j in range(i + 1, length):
            if val_i - values[j] >= 10:
                count += 1
    return count
