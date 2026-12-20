def subarrays_to_l2(values):
    prefix_counts = []
    current_sum = 0
    prefix_counts = [(0, 1)]
    total = 0
    for v in values:
        current_sum = current_sum + v
        target = current_sum - (-4)
        for pair in prefix_counts:
            if pair[0] == target:
                total = total + pair[1]
        found = 0
        for i in range(len(prefix_counts)):
            if prefix_counts[i][0] == current_sum:
                prefix_counts[i] = (current_sum, prefix_counts[i][1] + 1)
                found = 1
        if found == 0:
            prefix_counts.append((current_sum, 1))
    return total
