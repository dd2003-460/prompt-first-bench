"""sheaf-EIG toy model v0: test P1 (twist ceiling) and P2 (loops -> ceiling offset).

Model:
  - N vertices, each a 2D signal theta_v. Prior theta ~ N(0, sigma0^2 I_{2N}).
  - Graph = path tree + L chords (cyclomatic number = L independent loops).
  - Twist: every edge e=(u,v) has restriction rho(u->v) = R(tau) (2D rotation).
  - Observations (linear, Gaussian). Each is a 2-vector -> 2 rows of A:
      * point at sensor v:  y_v = theta_v + N(0, sy^2 I)
      * edge  on (u,v):     z_e = theta_v - R(tau) theta_u + N(0, sz^2 I)
  - EIG (expected info gain) = 0.5 * log det(Sigma_prior / Sigma_post)
        = 0.5 * (logdet Sigma_prior + logdet Lambda_post)
    where Lambda_post = Sigma_prior^{-1} + A^T Sigma_noise^{-1} A. Closed form.

Hypotheses:
  P1: at fixed k (sub-saturated), a twisted loop (L>=1, tau>0) has LOWER EIG than
      a tree (L=0): the twist creates a null "rotating" mode of the edge operator
      that point sensors must pin down, so equal sensor budget buys less info.
  P2: ceiling offset grows with number of loops L (more holes -> lower ceiling),
      tracking sheaf cohomology dim H1.
"""
import numpy as np

SIGMA0 = 1.0
SY = 0.5   # point obs noise
SZ = 0.5   # edge obs noise

def rot2(tau):
    c, s = np.cos(tau), np.sin(tau)
    return np.array([[c, -s], [s, c]])

def make_edges(N, L):
    edges = [(i, i + 1) for i in range(N - 1)]          # path spanning tree
    for l in range(L):
        j = N - 1 - l
        edges.append((0, j))                            # chord -> independent loop
    return edges                                        # E = (N-1)+L, loops = L

def point_rows(N, v):
    ra = np.zeros(2 * N); ra[2 * v] = 1.0
    rb = np.zeros(2 * N); rb[2 * v + 1] = 1.0
    return [ra, rb]

def edge_rows(N, u, v, R):
    rc = np.zeros(2 * N); rd = np.zeros(2 * N)
    rc[2 * u] = -R[0, 0]; rc[2 * u + 1] = -R[0, 1]; rc[2 * v] = 1.0
    rd[2 * u] = -R[1, 0]; rd[2 * u + 1] = -R[1, 1]; rd[2 * v + 1] = 1.0
    return [rc, rd]

def build_A(N, edges, sensors, tau):
    R = rot2(tau)
    rows, w = [], []
    wp, we = 1.0 / SY ** 2, 1.0 / SZ ** 2
    for v in sensors:
        for r in point_rows(N, v):
            rows.append(r); w.append(wp)
    for (u, v) in edges:
        for r in edge_rows(N, u, v, R):
            rows.append(r); w.append(we)
    return np.vstack(rows), np.array(w)

def eig_gain(A, w, N, sigma0=SIGMA0):
    Lam = (1.0 / sigma0 ** 2) * np.eye(2 * N) + (A.T * w) @ A
    sign, ld = np.linalg.slogdet(Lam)
    if sign <= 0:
        return -1e9
    return 0.5 * (2 * N * np.log(sigma0 ** 2) + ld)

def edge_operator(N, edges, tau):
    R = rot2(tau)
    return np.vstack([r for (u, v) in edges for r in edge_rows(N, u, v, R)])

def cohomology(N, edges, tau):
    D = edge_operator(N, edges, tau)
    rank = np.linalg.matrix_rank(D, tol=1e-8)
    dimC1 = 2 * len(edges)
    return (2 * N - rank), (dimC1 - rank), rank   # dimH0, dimH1, rank

def main():
    N = 16
    taus = [0.0, 0.3, 0.6]
    Ls = [0, 1, 2, 3]
    ks = [1, 2, 4, 8, 16]

    print(f"N={N}  sigma0={SIGMA0}  sy={SY}  sz={SZ}")
    print("=" * 78)

    print("STRUCTURE (dimH0, dimH1) per (L, tau):")
    print(f"{'L':>2} {'tau':>5} | {'dimH0':>5} {'dimH1':>5} | holonomy N*tau mod 2pi")
    for L in Ls:
        for tau in taus:
            edges = make_edges(N, L)
            h0, h1, _ = cohomology(N, edges, tau)
            hol = (N * tau) % (2 * np.pi)
            print(f"{L:>2} {tau:>5.2f} | {h0:>5} {h1:>5} | {hol:.3f}")
    print("=" * 78)

    eig = {}
    for L in Ls:
        edges = make_edges(N, L)
        eig[L] = {}
        for tau in taus:
            curve = {}
            for k in ks:
                sensors = list(range(k))
                A, w = build_A(N, edges, sensors, tau)
                curve[k] = eig_gain(A, w, N)
            eig[L][tau] = curve

    print("EIG(k)  [rows=k sensors, cols=(L,tau)]")
    print(f"{'k':>3} |" + "".join([f"{f'L{L}_t{t}':>9}" for L in Ls for t in taus]))
    for k in ks:
        row = f"{k:>3} |"
        for L in Ls:
            for t in taus:
                row += f"{eig[L][t][k]:>9.3f}"
        print(row)
    print("=" * 78)

    k_half = N // 2
    base = eig[0][0.0][k_half]
    print(f"P1 @ k={k_half}: baseline tree(L0,tau0) EIG = {base:.3f}")
    p1_pass = False
    for L in [1, 2, 3]:
        for t in [0.3, 0.6]:
            val = eig[L][t][k_half]
            gap = base - val
            flag = "LOWER" if val < base else "higher/equal"
            print(f"   L={L} tau={t}: EIG={val:.3f}  gap={gap:+.3f}  ({flag})")
            if val < base - 0.05:
                p1_pass = True
    print(f"P1 verdict: twisted-loop EIG below tree at k={k_half}? {'PASS' if p1_pass else 'FAIL (no significant gap)'}")
    print("=" * 78)

    print("P2: EIG vs L (tau=0.3), offset from L=0:")
    for k in [k_half, N]:
        b = eig[0][0.3][k]
        print(f"  k={k}: ", end="")
        prev = None
        mono = True
        for L in Ls:
            v = eig[L][0.3][k]
            off = v - b
            print(f"L{L}:{off:+.3f}  ", end="")
            if prev is not None and v > prev + 1e-6:
                mono = False
            prev = v
        print(f"| monotone-decreasing-in-L: {mono}")
    print("=" * 78)

    print("P2 correlation: dimH1 vs EIG-offset (tau=0.3, k=N/2):")
    pts = []
    b = eig[0][0.3][k_half]
    for L in Ls:
        edges = make_edges(N, L)
        _, h1, _ = cohomology(N, edges, 0.3)
        off = eig[L][0.3][k_half] - b
        pts.append((h1, off))
    for h1, off in pts:
        print(f"   dimH1={h1}  offset={off:+.3f}")
    if len(set(p[0] for p in pts)) >= 2:
        xs = np.array([p[0] for p in pts], float)
        ys = np.array([p[1] for p in pts], float)
        if np.std(xs) > 0:
            r = np.corrcoef(xs, ys)[0, 1]
            print(f"   corr(dimH1, offset) = {r:.3f}")
    print("=" * 78)
    print("NOTE: EIG at k=N (all sensors) is twist-independent (point obs saturate);")
    print("      the twist/loop effect lives in the sub-saturated regime (k<N).")

if __name__ == "__main__":
    main()
