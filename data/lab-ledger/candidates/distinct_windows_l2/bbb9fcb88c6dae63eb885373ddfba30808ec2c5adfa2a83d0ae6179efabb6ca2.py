def distinct_windows_l2(values):
    count = 0
    for i in range(len(values) - 4 + 1):
        if len(set(values[i:i + 4])) == 4:
            count = count + 1
    return count
