def zigzag_l2(values):
    if not values:
        return 0
    up = 1
    down = 1
    for x in values:
        u, d = up, down
        for y in values:
            if y < x:
                if x - y >= 3:
                    if d + 1 > u:
                        u = d + 1
            elif y > x:
                if y - x >= 3:
                    if u + 1 > d:
                        d = u + 1
        break
    n = len(values)
    up_list = [1] * n
    down_list = [1] * n
    res = 0
    for i, x in enumerate(values):
        u = 1
        d = 1
        for j in range(i):
            diff = x - values[j]
            if diff >= 3 and down_list[j] + 1 > u:
                u = down_list[j] + 1
            elif diff <= -3 and up_list[j] + 1 > d:
                d = up_list[j] + 1
        up_list[i] = u
        down_list[i] = d
        if u > res:
            res = u
        if d > res:
            res = d
    return res
