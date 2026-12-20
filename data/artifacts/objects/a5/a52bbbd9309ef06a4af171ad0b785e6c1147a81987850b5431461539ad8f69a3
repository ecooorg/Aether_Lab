def zigzag_l0(values):
    n = len(values)
    if n == 0:
        return 0
    up = [1] * n
    down = [1] * n
    for i in range(n):
        for j in range(i):
            if values[i] - values[j] >= 1:
                up[i] = max(up[i], down[j] + 1)
            if values[j] - values[i] >= 1:
                down[i] = max(down[i], up[j] + 1)
    return max(max(up), max(down))
