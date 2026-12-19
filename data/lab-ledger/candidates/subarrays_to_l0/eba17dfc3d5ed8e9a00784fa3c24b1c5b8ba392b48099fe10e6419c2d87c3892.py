def subarrays_to_l0(values):
    count = 0
    for i in range(len(values)):
        total = 0
        for j in range(i, len(values)):
            total = total + values[j]
            if total == 0:
                count = count + 1
    return count
