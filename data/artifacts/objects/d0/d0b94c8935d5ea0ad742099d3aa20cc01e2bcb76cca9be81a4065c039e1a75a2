def subarrays_to_l2(values):
    count = 0
    prefix_sums = [0] * (len(values) + 1)
    for i in range(len(values)):
        prefix_sums[i + 1] = prefix_sums[i] + values[i]
    for i in range(len(prefix_sums)):
        for j in range(i + 1, len(prefix_sums)):
            if prefix_sums[j] - prefix_sums[i] == -4:
                count = count + 1
    return count
