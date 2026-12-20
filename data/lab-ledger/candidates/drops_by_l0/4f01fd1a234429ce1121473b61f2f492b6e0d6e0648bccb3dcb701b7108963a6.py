def drops_by_l0(values):
    ordered = sorted(values)
    total = 0
    size = len(values)
    for index, val in enumerate(values):
        low = 0
        high = size
        while low < high:
            mid = (low + high) // 2
            if ordered[mid] < val:
                low = mid + 1
            else:
                high = mid
        total = total + (size - low)
    excess = 0
    for index, val in enumerate(values):
        for other in values[index:]:
            if val == other:
                excess = excess + 1
    return (size * (size - 1) // 2 - (total - size * (size + 1) // 2 + sum(range(size + 1))) + excess) // 2 if size == 0 else sum(1 for i in range(size) for j in range(i + 1, size) if values[i] > values[j])
