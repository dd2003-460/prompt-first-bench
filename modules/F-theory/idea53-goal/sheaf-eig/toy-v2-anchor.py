"""sheaf-EIG v2: does the 'hole' become an information loss ONCE a gauge anchor exists?

v1 showed: pure edge-obs -> flat cycle has 2 invisible dims (global offset/gauge),
twist collapses them, but EIG unchanged (the 2 dims are physically meaningless gauge).

v2 hypothesis: add a POINT observation (absolute anchor) to pin the gauge.
Then the residual invisible dims (if any) become REAL information loss.

Design: single cycle N=16, a point anchors at vertex 0..a-1, all N edge obs.
  - a=0: reproduce v1 (hole = gauge, no loss).
  - a=1: anchor pins 1 dim; if twist leaves a residual invisible dim, EIG(twist)<EIG(flat).
  - a=2: 2 anchors cover the 2-dim gauge -> difference vanishes.

Mechanical criteria (from formalization §7.3):
  a=0: |EIG(phi=0)-EIG(phi=0.6)| tiny  (reproduce v1)
  a=1: EIG(phi=0.6) < EIG(phi=0), gap meaningful
  a=2: gap -> 0
Counter-example: if a=1 STILL no gap -> 'hole=information ceiling' falsified.
"""
import numpy as np

SIGMA0 = 1.0
SY = 0.5
SZ = 0.5

def rot2(tau):
    c, s = np.cos(tau), np.sin(tau)
    return np.array([[c, -s], [s, c]])

def cycle_edges(N):
    return [(i, (i + 1) % N) for i in range(N)]

def point_rows(N, v):
    ra = np.zeros(2 * N); ra[2 * v] = 1.0
    rb = np.zeros(2 * N); rb[2 * v + 1] = 1.0
    return [ra, rb]

def edge_rows(N, u, v, R):
    rc = np.zeros(2 * N); rd = np.zeros(2 * N)
    rc[2 * u] = -R[0, 0]; rc[2 * u + 1] = -R[0, 1]; rc[2 * v] = 1.0
    rd[2 * u] = -R[1, 0]; rd[2 * u + 1] = -R[1, 1]; rd[2 * v + 1] = 1.0
    return [rc, rd]

def build(N, edges, anchors, phi):
    """anchors = list of vertex indices with point obs; phi = total holonomy."""
    rows, w = [], []
    wp, we = 1.0 / SY ** 2, 1.0 / SZ ** 2
    for v in anchors:
        for r in point_rows(N, v):
            rows.append(r); w.append(wp)
    te = phi / N
    R = rot2(te)
    for (u, v) in edges:
        for r in edge_rows(N, u, v, R):
            rows.append(r); w.append(we)
    return np.vstack(rows), np.array(w)

def eig(A, w, N, sigma0=SIGMA0):
    Lam = (1.0 / sigma0 ** 2) * np.eye(2 * N) + (A.T * w) @ A
    sign, ld = np.linalg.slogdet(Lam)
    return 0.5 * (2 * N * np.log(sigma0 ** 2) + ld) if sign > 0 else -1e9

def nullity_edge(N, edges, phi):
    """Invisible dims of the EDGE operator alone (the 'hole', topology-controlled)."""
    te = phi / N
    R = rot2(te)
    D = np.vstack([r for (u, v) in edges for r in edge_rows(N, u, v, R)])
    return 2 * N - np.linalg.matrix_rank(D, tol=1e-8)

def main():
    N = 16
    edges = cycle_edges(N)
    phis = [0.0, 0.6]
    anchor_counts = [0, 1, 2]

    print(f"N={N} single cycle. Edge obs (all N) + a point anchors at vertices 0..a-1.")
    print(f"sigma0={SIGMA0} sy={SY} sz={SZ}. phi in {phis}")
    print("=" * 72)
    print(f"{'a':>2} | {'phi':>5} | {'EIG':>10} | {'edge-hole(nullity)':>20}")
    results = {}
    for a in anchor_counts:
        anchors = list(range(a))
        for phi in phis:
            A, w = build(N, edges, anchors, phi)
            e = eig(A, w, N)
            eh = nullity_edge(N, edges, phi)
            results[(a, phi)] = e
            print(f"{a:>2} | {phi:>5.2f} | {e:>10.4f} | {eh:>20d}")
    print("=" * 72)

    print("GAP = EIG(phi=0) - EIG(phi=0.6)   (>0 means twist LOWERS EIG = info loss):")
    v2_pass = True
    for a in anchor_counts:
        gap = results[(a, 0.0)] - results[(a, 0.6)]
        print(f"  a={a}: gap = {gap:+.4f}")
    # criteria
    gap0 = results[(0, 0.0)] - results[(0, 0.6)]
    gap1 = results[(1, 0.0)] - results[(1, 0.6)]
    gap2 = results[(2, 0.0)] - results[(2, 0.6)]
    print("-" * 72)
    print(f"  a=0 gap {gap0:+.4f}  -> expect ~0 (hole=gauge).  {'ok' if abs(gap0) < 0.01 else 'CHECK'}")
    print(f"  a=1 gap {gap1:+.4f}  -> expect >0 (anchor exposes residual hole).  "
          f"{'PASS' if gap1 > 0.01 else 'FAIL/weak' if a>=1 else ''}")
    print(f"  a=2 gap {gap2:+.4f}  -> expect ~0 (2 anchors cover gauge).  {'ok' if abs(gap2) < 0.01 else 'CHECK'}")
    print("=" * 72)
    print("Interpretation:")
    print("  If a=1 gap is meaningfully positive while a=0,a=2 ~ 0 -> the 'hole'")
    print("  converts to real information loss exactly when a gauge anchor pins the")
    print("  offset but leaves a residual topologically-invisible direction. This is")
    print("  the falsifiable 'sheaf-EIG ceiling' statement (v2).")
    print("  If a=1 gap ~ 0 too -> the 2 invisible dims are PURE gauge (both killed by")
    print("  any single anchor's transverse component), 'hole=ceiling' falsified.")

if __name__ == "__main__":
    main()
