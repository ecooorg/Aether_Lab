def distinct_windows_l1(values):
    count = 0
    for i in range(len(values) - 3 + 1):
        if len(set(values[i:i + 3])) == 3:
            count = count + 1
    return count
