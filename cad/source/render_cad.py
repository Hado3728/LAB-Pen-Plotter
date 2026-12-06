"""Software z-buffer renderer for the CadQuery assembly (no OpenGL needed)."""
import sys, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def tess(parts, tol=0.25):
    tris, cols, alph, ids = [], [], [], []
    for k, p in enumerate(parts):
        vs, fs = p["shape"].tessellate(tol, 0.35)
        if not fs:
            continue
        V = np.array([[v.x, v.y, v.z] for v in vs])
        F = np.array(fs)
        tris.append(V[F]); n = len(F)
        cols.append(np.tile(np.array(p["color"][:3]), (n, 1)))
        alph.append(np.full(n, p["color"][3]))
        ids.append(np.full(n, k + 1))
    return np.concatenate(tris), np.concatenate(cols), np.concatenate(alph), np.concatenate(ids)

def render(parts, out, view=(0.62, -0.80, 0.60), W=2400, H=1700, ss=2, light=(-0.45, -0.35, 1.0),
           bg=(0.955, 0.955, 0.945), margin=0.05, title=None, crop=None, labels=None):
    T, C, A, I = tess(parts)
    V = np.array(view, float); V /= np.linalg.norm(V)
    Fw = -V
    R = np.cross(Fw, [0, 0, 1.0]); R /= np.linalg.norm(R)
    U = np.cross(R, Fw)
    L = np.array(light, float); L /= np.linalg.norm(L)
    Hh = (L + V) / np.linalg.norm(L + V)
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    nl = np.linalg.norm(N, axis=1); good = nl > 1e-12
    T, C, A, I, N = T[good], C[good], A[good], I[good], N[good] / nl[good, None]
    # two-sided: flip normals facing away
    flip = (N @ V) < 0
    N[flip] *= -1
    scr = np.stack([T @ R, T @ U], -1)
    dep = T @ V
    Wp, Hp = W * ss, H * ss
    pts = scr.reshape(-1, 2) if crop is None else np.array([[c @ R, c @ U] for c in crop])
    mn, mx = pts.min(0), pts.max(0)
    span = mx - mn
    scale = min(Wp * (1 - 2 * margin) / span[0], Hp * (1 - 2 * margin) / span[1])
    off = np.array([Wp / 2, Hp / 2]) - (mn + mx) / 2 * scale
    px = scr * scale + off
    px[..., 1] = Hp - px[..., 1]
    shade = 0.58 + 0.42 * np.clip(N @ L, 0, 1)
    spec = np.clip(N @ Hh, 0, 1) ** 30 * 0.25
    col = np.clip(C * shade[:, None] + spec[:, None], 0, 1)
    zb = np.full((Hp, Wp), -1e9, np.float32)
    img = np.empty((Hp, Wp, 3), np.float32); img[:] = bg
    idb = np.zeros((Hp, Wp), np.int32)
    nb = np.zeros((Hp, Wp, 3), np.float32)

    def raster(i, write_depth=True, alpha=1.0):
        p = px[i]
        x0 = max(int(p[:, 0].min()), 0); x1 = min(int(p[:, 0].max()) + 1, Wp - 1)
        y0 = max(int(p[:, 1].min()), 0); y1 = min(int(p[:, 1].max()) + 1, Hp - 1)
        if x1 < x0 or y1 < y0:
            return
        ys, xs = np.mgrid[y0:y1 + 1, x0:x1 + 1]
        xs = xs + 0.5; ys = ys + 0.5
        (ax, ay), (bx, by), (cx, cy) = p
        area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if abs(area) < 1e-9:
            return
        w0 = ((bx - xs) * (cy - ys) - (by - ys) * (cx - xs)) / area
        w1 = ((cx - xs) * (ay - ys) - (cy - ys) * (ax - xs)) / area
        w2 = 1 - w0 - w1
        m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not m.any():
            return
        d = w0 * dep[i, 0] + w1 * dep[i, 1] + w2 * dep[i, 2]
        sub = zb[y0:y1 + 1, x0:x1 + 1]
        m &= d > sub
        if not m.any():
            return
        blk = img[y0:y1 + 1, x0:x1 + 1]
        if write_depth:
            sub[m] = d[m]
            blk[m] = col[i]
            idb[y0:y1 + 1, x0:x1 + 1][m] = I[i]
            nb[y0:y1 + 1, x0:x1 + 1][m] = N[i]
        else:
            blk[m] = blk[m] * (1 - alpha) + col[i] * alpha

    opaque = np.nonzero(A > 0.99)[0]
    trans = np.nonzero(A <= 0.99)[0]
    for i in opaque:
        raster(i)
    # edges: part boundaries and creases (normal change)
    e = np.zeros((Hp, Wp), bool)
    dI = idb[:, 1:] != idb[:, :-1]; e[:, 1:] |= dI
    dI = idb[1:, :] != idb[:-1, :]; e[1:, :] |= dI
    dn = np.einsum("ijk,ijk->ij", nb[:, 1:], nb[:, :-1]) < 0.80; e[:, 1:] |= dn & (idb[:, 1:] > 0)
    dn = np.einsum("ijk,ijk->ij", nb[1:, :], nb[:-1, :]) < 0.80; e[1:, :] |= dn & (idb[1:, :] > 0)
    img[e] = img[e] * 0.45 + np.array([0.13, 0.14, 0.15]) * 0.55
    # transparent parts (lid): blend over, with their own crease lines
    if len(trans):
        tz = zb.copy()
        for i in trans:
            raster(i, write_depth=False, alpha=0.16)
        zb[:] = tz
    img = img.reshape(H, ss, W, ss, 3).mean((1, 3))
    fig = plt.figure(figsize=(W / 200, H / 200), dpi=200)
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off"); ax.imshow(img)
    if title:
        ax.text(40, 60, title, fontsize=13, color="#24282c", va="center")
    if labels:
        for (p3, text, tx, ty) in labels:
            p3 = np.array(p3, float)
            q = np.array([p3 @ R, p3 @ U]) * scale + off
            q = np.array([q[0], Hp - q[1]]) / ss
            ax.annotate(text, xy=q, xytext=(tx, ty), fontsize=9.5, color="#24282c",
                        ha="left" if tx < q[0] else "right", va="center",
                        arrowprops=dict(arrowstyle="-", color="#7a8086", lw=0.7, shrinkA=4, shrinkB=0))
            ax.plot(*q, "o", ms=3, color="#24282c")
    ax.set_xlim(0, W); ax.set_ylim(H, 0)
    fig.savefig(out, dpi=200)
    plt.close(fig)
