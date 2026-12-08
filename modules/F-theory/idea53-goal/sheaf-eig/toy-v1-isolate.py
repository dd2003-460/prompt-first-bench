"""sheaf-EIG v1: ISOLATE the pure topology (holonomy) effect.

Fix: v0 confounded 'adding a loop' with 'adding an edge-observation', and point
sensors masked the twist. v1 removes both confounds:

  - SINGLE CYCLE: N edges forming one loop (fixed edge count = N, fixed obs count).
  - Vary ONLY the total holonomy phi = sum of per-edge twists around the loop
    (uniform: each edge twist = phi/N). Same A-shape, same #rows, only R coeffs change.
  - EDGE OBSERVATIONS ONLY (no point sensors) -> the 'invisible subspace' ker(D)
    is the binding constraint, nothing masks it.

Measured:
  - nullity(D) = dim of signal directions NO edge observation can see
                (= the 'holes' = the structural information ceiling's complement).
  - EIG_edge   = information the edge network extracts (its ceiling).

Prediction (clean, defensible):
  - phi=0 (flat cycle): nullity(D)=2  -> 2 invisible dims -> lower ceiling.
  - phi!=0 (twisted):   nullity(D)=0  -> 0 invisible dims -> higher ceiling.
  - The ceiling is set by TOPOLOGY (holonomy), not by sensor count.
"""
import numpy as np

SIGMA0 = 1.0
SZ = 0.5   # edge obs noise

def rot2(tau):
    c, s = np.cos(tau), np.sin(tau)
    return np.array([[c, -s], [s, c]])

def cycle_edges(N):
    return [(i, (i + 1) % N) for i in range(N)]   # N edges, one loop

def edge_rows(N, u, v, R):
    rc = np.zeros(2 * N); rd = np.zeros(2 * N)
    rc[2 * u] = -R[0, 0]; rc[2 * u + 1] = -R[0, 1]; rc[2 * v] = 1.0
    rd[2 * u] = -R[1, 0]; rd[2 * u + 1] = -R[1, 1]; rd[2 * v + 1] = 1.0
    return [rc, rd]

def build_D(N, edges, tau_per_edge):
    rows = []
    for (u, v), te in zip(edges, tau_per_edge):
        R = rot2(te)
        rows.extend(edge_rows(N, u, v, R))
    return np.vstack(rows)

def eig_from_D(D, N, sigma0=SIGMA0, sz=SZ):
    w = 1.0 / sz ** 2
    Lam = (1.0 / sigma0 ** 2) * np.eye(2 * N) + (D.T * w) @ D
    sign, ld = np.linalg.slogdet(Lam)
    if sign <= 0:
        return -1e9
    return 0.5 * (2 * N * np.log(sigma0 ** 2) + ld)

def main():
    N = 16
    # total holonomy phi swept; per-edge twist = phi/N (uniform)
    phis = [0.0, 0.1, 0.3, 0.6, 1.0, 1.57, 3.0, 6.0]
    edges = cycle_edges(N)

    print(f"N={N} single cycle, edge-obs only, sigma0={SIGMA0}, sz={SZ}")
    print("=" * 70)
    print(f"{'phi':>6} {'phi mod2pi':>11} | {'nullity(D)':>11} {'EIG_edge':>10} | invisible dims")
    for phi in phis:
        te = [phi / N] * N
        D = build_D(N, edges, te)
        nullity = 2 * N - np.linalg.matrix_rank(D, tol=1e-8)
        eig = eig_from_D(D, N)
        print(f"{phi:>6.2f} {(phi % (2*np.pi)):>11.3f} | {nullity:>11d} {eig:>10.4f} | {nullity}")
    print("=" * 70)

    # Quantify the ceiling gap: flat (phi=0) vs minimal-twist (phi=0.1)
    D0 = build_D(N, edges, [0.0] * N)
    n0 = 2 * N - np.linalg.matrix_rank(D0, tol=1e-8)
    e0 = eig_from_D(D0, N)
    Dt = build_D(N, edges, [0.1 / N] * N)
    nt = 2 * N - np.linalg.matrix_rank(Dt, tol=1e-8)
    et = eig_from_D(Dt, N)
    print(f"CEILING GAP (flat vs twisted):")
    print(f"  flat  phi=0  : nullity={n0}, EIG={e0:.4f}")
    print(f"  twist phi=0.1: nullity={nt}, EIG={et:.4f}")
    print(f"  dEIG = {et - e0:+.4f}  (twist RAISES ceiling by removing {n0-nt} invisible dims)")
    print("=" * 70)

    # The 'information value of the hole': how much info is structurally UNREACHABLE
    # = the prior entropy along ker(D) directions (edge obs give 0 info there).
    # Per invisible dim, residual posterior var = prior var = sigma0^2.
    # Info ceiling from edges = total possible - (invisible dims)*(per-dim prior info).
    print("Structural ceiling interpretation:")
    print(f"  total signal dims = {2*N}; edge-obs reachable = {2*N - n0} (flat), "
          f"{2*N - nt} (twisted).")
    print(f"  The {n0} invisible dims (flat) are a HARD ceiling: no number of edge")
    print(f"  sensors resolves them. Twisting the connection (nontrivial holonomy)")
    print(f"  COLLAPSES the hole -> raises the ceiling. This is the computable")
    print(f"  version of 'matrix with holes': hole dim = nullity(D) = f(holonomy).")

if __name__ == "__main__":
    main()
