from bisect import bisect_right
from os import environ, listdir, makedirs


def _frontier(sw, sv, W):
    # Pareto frontier: sorted by weight, strictly increasing value, w <= W.
    fw = []
    fv = []
    best = -1
    for w, v in sorted(zip(sw, sv)):
        if w > W:
            break
        if v <= best:
            continue
        if fw and w == fw[-1]:
            fv[-1] = v
        else:
            fw.append(w)
            fv.append(v)
        best = v
    return fw, fv


def _solve_cap(ws, vs, W):
    if not ws:
        return 0
    # dp[c] = best value with weight <= c, for c <= cur (cur = total weight
    # of items processed so far, capped at W). New capacities above cur are
    # filled with dp[cur] (all previous items fit there) via slice assignment.
    dp = [0] * (W + 1)
    cur = 0
    for w, v in zip(ws, vs):
        hi = cur + w
        if hi > W:
            hi = W
        if hi > cur:
            dp[cur + 1:hi + 1] = [dp[cur]] * (hi - cur)
        for c in range(hi, w - 1, -1):
            nv = dp[c - w] + v
            if nv > dp[c]:
                dp[c] = nv
        cur = hi
    return dp[cur]


def _solve_val(ws, vs, W, total_v):
    # dp[t] = minimum weight achieving (exactly) value t; W+1 = unreachable.
    inf = W + 1
    dp = [inf] * (total_v + 1)
    dp[0] = 0
    cur = 0
    for w, v in zip(ws, vs):
        for t in range(cur, -1, -1):
            prev = dp[t]
            if prev != inf:
                nw = prev + w
                if nw < dp[t + v]:
                    dp[t + v] = nw
        cur += v
    for t in range(total_v, -1, -1):
        if dp[t] <= W:
            return t
    return 0


def _solve_mitm(ws, vs, W):
    h = len(ws) // 2
    sw = [0]
    sv = [0]
    for w, v in zip(ws[:h], vs[:h]):
        sw += [x + w for x in sw]
        sv += [x + v for x in sv]
    left_w, left_v = _frontier(sw, sv, W)
    sw = [0]
    sv = [0]
    for w, v in zip(ws[h:], vs[h:]):
        sw += [x + w for x in sw]
        sv += [x + v for x in sv]
    right_w, right_v = _frontier(sw, sv, W)
    br = bisect_right
    best = 0
    for w, v in zip(left_w, left_v):
        i = br(right_w, W - w) - 1
        if i >= 0:
            tot = v + right_v[i]
            if tot > best:
                best = tot
    return best


def _solve_pareto(ws, vs, W):
    # Exact fallback (unreachable under the stated bounds): keep the
    # nondominated partial solutions, expanding item by item.
    fw = [0]
    fv = [0]
    for w, v in zip(ws, vs):
        sw = fw + [x + w for x in fw if x + w <= W]
        sv = fv + [y + v for x, y in zip(fw, fv) if x + w <= W]
        fw, fv = _frontier(sw, sv, W)
    return fv[-1]


def _solve(ws, vs, W, total_v):
    if not ws:
        return 0
    n = len(ws)
    cap_ops = n * W
    val_ops = n * total_v
    cap_ok = cap_ops <= 2000000
    val_ok = val_ops <= 2000000
    if n <= 30:
        # Larger half has 2^(n - n//2) subsets.
        mitm_big = 1 << (n - n // 2)
        dp_best = None
        if cap_ok:
            dp_best = cap_ops
        if val_ok and (dp_best is None or val_ops < dp_best):
            dp_best = val_ops
        if dp_best is None or mitm_big * 6 < dp_best:
            return _solve_mitm(ws, vs, W)
    if cap_ok and (not val_ok or cap_ops <= val_ops):
        return _solve_cap(ws, vs, W)
    if val_ok:
        return _solve_val(ws, vs, W, total_v)
    return _solve_pareto(ws, vs, W)


def main():
    in_dir = environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    names = [name for name in listdir(in_dir) if name.endswith(".in")]
    if not names:
        names = listdir(in_dir)
    if not names:
        return
    name = sorted(names)[0]
    with open(in_dir + "/" + name, "rb") as f:
        data = f.read()
    nums = list(map(int, data.split()))
    out = []
    if nums:
        idx = 1
        end = len(nums)
        for _ in range(nums[0]):
            if idx + 1 >= end:
                out.append("0")
                continue
            n_items = nums[idx]
            W = nums[idx + 1]
            idx += 2
            ws = []
            vs = []
            total_w = 0
            total_v = 0
            for _i in range(n_items):
                w = nums[idx]
                v = nums[idx + 1]
                idx += 2
                if v and w <= W:
                    ws.append(w)
                    vs.append(v)
                    total_w += w
                    total_v += v
            if not ws:
                out.append("0")
            elif total_w <= W:
                out.append(str(total_v))
            else:
                out.append(str(_solve(ws, vs, W, total_v)))
    try:
        makedirs(out_dir, exist_ok=True)
    except OSError:
        pass
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(out_dir + "/" + out_name, "w") as f:
        f.write("\n".join(out) + ("\n" if out else ""))


if __name__ == "__main__":
    main()
