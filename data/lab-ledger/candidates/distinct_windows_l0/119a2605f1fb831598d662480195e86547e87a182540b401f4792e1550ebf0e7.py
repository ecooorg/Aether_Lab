def distinct_windows_l0(values):
    count = 0
    for i in range(len(values) - 2 + 1):
        if len(set(values[i:i + 2])) == 2:
            count = count + 1
    return count
