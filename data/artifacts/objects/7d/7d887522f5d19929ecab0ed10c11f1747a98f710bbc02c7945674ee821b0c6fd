def drops_by_l3(values):
    count = 0
    sorted_seen = []
    for x in values:
        target = x + 10
        low = 0
        high = len(sorted_seen)
        while low < high:
            mid = (low + high) // 2
            if sorted_seen[mid] < target:
                low = mid + 1
            else:
                high = mid
        count = count + (len(sorted_seen) - low)
        sorted_seen.append(x)
        sorted_seen.sort()
    return count
