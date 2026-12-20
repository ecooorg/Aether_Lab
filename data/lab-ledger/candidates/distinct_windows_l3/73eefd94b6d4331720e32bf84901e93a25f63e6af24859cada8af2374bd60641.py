def distinct_windows_l3(values):
    count = 0
    for i in range(len(values) - 6 + 1):
        if len(set(values[i:i + 6])) == 6:
            count = count + 1
    return count
