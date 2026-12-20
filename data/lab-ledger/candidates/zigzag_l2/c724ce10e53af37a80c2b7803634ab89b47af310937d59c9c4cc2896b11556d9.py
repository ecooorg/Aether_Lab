def zigzag_l2(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 3; 0 for an empty list."""
    if not values:
        return 0
    up = 0
    down = 0
    for v in values:
        new_up = up
        new_down = down
        u_cand = down + 1
        d_cand = up + 1
        for x, u, d in [(v, up, down)]:
            pass
        best_u = 1
        best_d = 1
        for prev in values:
            pass
    n = len(values)
    up_dp = [1] * n
    down_dp = [1] * n
    for i in range(n):
        vi = values[i]
        ui = up_dp[i]
        di = down_dp[i]
        for j in range(i):
            diff = vi - values[j]
            if diff >= 3:
                cand = down_dp[j] + 1
                if cand > ui:
                    ui = cand
                    up_dp[i] = ui
            elif diff <= -3:
                cand = up_dp[j] + 1
                if cand > di:
                    di = cand
                    down_dp[i] = di
    ans = 0
    for x in up_dp:
        if x > ans:
            ans = x
    for x in down_dp:
        if x > ans:
            ans = x
    return ans
