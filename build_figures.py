#!/usr/bin/env python3
"""Computes and draws the six research figures of the home page.

Every curve and field is a result of a model in this file; nothing is taken from a published figure.
The line art is written into index.html between the <!-- fig:NAME:start/end --> marks, and the coloured
fields are saved in figures/. Takes about a minute.

    python build_figures.py              all figures
    python build_figures.py rotating     one figure

Needs numpy, scipy, scikit-learn and Pillow.

Checks made when the models were written:
  blade      thin square cantilever plate: first five frequencies within 0.6 % of Leissa's values
  resonance  harmonic balance amplitudes agree with direct time integration within 0.1 %
  band gaps  wavenumber of a uniform thin beam and first cantilever resonance match beam theory
  nanotube   divergence velocity equals pi / sqrt(1 + (pi e0a/L)^2)
"""
import os
import re
import sys

for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):      # the blade samples already run in parallel
    os.environ.setdefault(_v, '1')
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from numpy.polynomial.legendre import leggauss
from PIL import Image, ImageDraw
from scipy.linalg import eigh, expm


# ---------- 3D spectral element model of a pre-twisted rotating blade ----------
def gll(p):
    c = np.zeros(p + 1); c[p] = 1
    x = np.sort(np.r_[-1, np.polynomial.legendre.legroots(np.polynomial.legendre.legder(c)).real, 1])
    return x


def lagrange(xn, x):
    """Values and derivatives of the Lagrange polynomials on nodes xn at points x."""
    V = np.polynomial.legendre.legvander(xn, len(xn) - 1)
    P = np.polynomial.legendre.legvander(x, len(xn) - 1)
    dP = np.stack([np.polynomial.legendre.legval(x, np.polynomial.legendre.legder(np.eye(len(xn))[k]))
                   if k else np.zeros(len(x)) for k in range(len(xn))], 1)
    Vi = np.linalg.inv(V)
    return P @ Vi, dP @ Vi


class Blade:
    E, nu, rho = 113.8e9, 0.342, 4430.0        # Ti-6Al-4V

    def __init__(s, L=0.15, b=0.06, h=0.003, twist=45.0, stagger=0.0, hub=0.15, p=(12, 7, 2)):
        s.L, s.b, s.h, s.hub, s.p = L, b, h, hub, p
        s.tw, s.st = np.radians(twist), np.radians(stagger)
        s.n = [gll(k) for k in p]
        q = [leggauss(k + 1) for k in p]
        N, D = zip(*[lagrange(s.n[i], q[i][0]) for i in range(3)])
        kr = lambda a, b_, c: np.einsum('ai,bj,ck->abcijk', a, b_, c).reshape(len(a) * len(b_) * len(c), -1)
        S = kr(N[0], N[1], N[2])
        dS = np.stack([kr(D[0], N[1], N[2]), kr(N[0], D[1], N[2]), kr(N[0], N[1], D[2])])
        w = np.einsum('i,j,k->ijk', q[0][1], q[1][1], q[2][1]).ravel()
        s.X = s.map(*np.meshgrid(*s.n, indexing='ij')).reshape(3, -1)
        J = np.einsum('dqn,cn->qdc', dS, s.X)
        s.w = w * np.linalg.det(J)
        s.G = np.einsum('qcd,dqn->qcn', np.linalg.inv(J), dS)       # dN/dx_c
        s.S, nn = S, S.shape[1]
        s.nn = nn
        B = np.zeros((len(w), 6, 3 * nn)); G = s.G
        for c in range(3): B[:, c, c * nn:(c + 1) * nn] = G[:, c]
        for r, (a, c) in enumerate([(0, 1), (1, 2), (0, 2)]):
            B[:, 3 + r, a * nn:(a + 1) * nn] = G[:, c]; B[:, 3 + r, c * nn:(c + 1) * nn] = G[:, a]
        lam, mu = s.E * s.nu / (1 + s.nu) / (1 - 2 * s.nu), s.E / 2 / (1 + s.nu)
        s.C = np.diag([2 * mu] * 3 + [mu] * 3); s.C[:3, :3] += lam
        s.B = B
        Bw = (np.einsum('qrs,rt->qts', B, s.C) * s.w[:, None, None]).reshape(-1, 3 * nn)
        s.K = Bw.T @ B.reshape(-1, 3 * nn)
        s.m = (S * s.w[:, None] * s.rho).T @ S
        s.M = np.kron(np.eye(3), s.m)
        s.free = np.tile(s.X[0] > 1e-12, 3)

    def map(s, a, c, t):
        x = s.L * (a + 1) / 2; y0, z0 = s.b / 2 * c, s.h / 2 * t
        th = s.st + s.tw * x / s.L
        return np.stack([x, y0 * np.sin(th) - z0 * np.cos(th), y0 * np.cos(th) + z0 * np.sin(th)])

    def modes(s, Om=0.0, k=8, coriolis=True):
        """Rotation about z. Centrifugal stiffening, spin softening and Coriolis effects are included."""
        f = np.ix_(s.free, s.free); K, M, n = s.K, s.M, s.nn
        if Om:
            r = s.X.copy(); r[0] += s.hub; r[2] = 0
            F = Om**2 * np.concatenate([s.m @ r[i] for i in range(3)])
            soft = Om**2 * np.kron(np.diag([1., 1., 0.]), s.m)
            u = np.zeros(3 * n); u[s.free] = np.linalg.solve((K - soft)[f], F[s.free])
            sg = np.einsum('rt,qtn,n->qr', s.C, s.B, u) * s.w[:, None]
            T = np.stack([sg[:, [0, 3, 5]], sg[:, [3, 1, 4]], sg[:, [5, 4, 2]]], 1)
            TG = np.einsum('qab,qbn->qan', T, s.G).reshape(-1, n)
            K = K + np.kron(np.eye(3), s.G.reshape(-1, n).T @ TG) - soft
        m = 30 if Om and coriolis else k
        w2, V = eigh(K[f], M[f], subset_by_index=[0, m - 1])
        if Om and coriolis:
            G = 2 * Om * np.kron(np.array([[0, -1., 0], [1, 0, 0], [0, 0, 0]]), s.m)[f]
            g = V.T @ G @ V; I, Z = np.eye(m), np.zeros((m, m))
            ev = np.linalg.eigvals(np.block([[Z, I], [-np.diag(w2), -g]]))
            w = np.sort(ev.imag[ev.imag > 1e-6])[:k]
        else:
            w = np.sqrt(np.abs(w2[:k]))
        U = np.zeros((3 * n, min(k, m))); U[s.free] = V[:, :k]
        return w / 2 / np.pi, U.T.reshape(k, 3, n)

    def at(s, a, c, t):
        """Interpolation matrix at local points."""
        A, C, T = (lagrange(s.n[i], np.atleast_1d(v))[0] for i, v in enumerate((a, c, t)))
        return np.einsum('ai,aj,ak->aijk', A, C, T).reshape(len(A), -1)

    def strain(s, a, c, t, U):
        (A, dA), (C, dC), (T, dT) = (lagrange(s.n[i], np.atleast_1d(v)) for i, v in enumerate((a, c, t)))
        e = lambda x, y, z: np.einsum('ai,aj,ak->aijk', x, y, z).reshape(len(A), -1)
        d = np.stack([e(dA, C, T), e(A, dC, T), e(A, C, dT)])
        J = np.einsum('dqn,cn->qdc', d, s.X)
        G = np.einsum('qcd,dqn->qcn', np.linalg.inv(J), d)
        return np.einsum('qcn,...en->...qec', G, U)        # du_e/dx_c


# ---------- hinged-clamped beam, 3:1 internal resonance ----------
class Beam31:
    """w_tt + 2 zeta w_n w_t + w'''' - (P + 1/2 int w'^2) w'' = F(x) cos(Om t); three modes."""
    def __init__(s, P, zeta=0.0015, F=0.0, nm=3):
        x, w = leggauss(60); x = (x + 1) / 2; w = w / 2
        n = np.arange(12)                       # x(1-x)^2 x^k: hinged at 0 (w''=0 is natural), clamped at 1
        Pn = lambda k, d: np.polynomial.Polynomial([0, 1]) * np.polynomial.Polynomial([1, -1])**2 * np.polynomial.Legendre.basis(k, domain=[0, 1]).convert(kind=np.polynomial.Polynomial)
        f = [Pn(k, 0) for k in n]
        v = [np.array([g.deriv(d)(x) if d else g(x) for g in f]) for d in range(3)]
        M, K1, K2 = [(a * w) @ a.T for a in v]
        w2, V = eigh(K2 + P * K1, M)
        V = V[:, :nm]; s.w = np.sqrt(w2[:nm]); s.k = V.T @ K1 @ V
        s.phi = V.T @ v[0]; s.x = x; s.zeta = zeta
        s.f = F * (s.phi @ w); s.nm = nm

    def fnl(s, q):
        kq = s.k @ q
        return 0.5 * np.sum(q * kq, 0) * kq

    def rhs(s, t, y, Om):
        q, v = y[:s.nm], y[s.nm:]
        return np.r_[v, -2 * s.zeta * s.w * v - s.w**2 * q - s.fnl(q) + s.f * np.cos(Om * t)]

    def hb(s, lo, hi, H=(1, 3, 5, 7), nt=64, ds=0.02, nmax=6000):
        t = np.arange(nt) * 2 * np.pi / nt; nm, nh = s.nm, len(H)
        E = np.concatenate([[np.cos(h * t), np.sin(h * t)] for h in H])    # 2nh x nt
        Ei = E.T * 2 / nt; I = np.eye(nm)
        def lin(Om):
            A = np.zeros((nm, 2 * nh, 2 * nh))
            for i, h in enumerate(H):
                j = slice(2 * i, 2 * i + 2); d = s.w**2 - (h * Om)**2; c = 2 * s.zeta * s.w * h * Om
                A[:, 2 * i, 2 * i] = A[:, 2 * i + 1, 2 * i + 1] = d; A[:, 2 * i, 2 * i + 1] = c; A[:, 2 * i + 1, 2 * i] = -c
            return A
        def R(z, Om):
            Q = z.reshape(nm, -1); q = Q @ E
            r = np.einsum('nij,nj->ni', lin(Om), Q) + s.fnl(q) @ Ei
            r[:, 0] -= s.f
            kq = s.k @ q; N = 0.5 * np.sum(q * kq, 0)
            dF = N[None, None] * s.k[:, :, None] + kq[:, None] * kq[None]          # n m t
            J = np.einsum('nmt,jt,ti->nimj', dF, E, Ei)
            L = lin(Om)
            for n in range(nm): J[n, :, n, :] += L[n]
            e = 1e-6; rO = np.einsum('nij,nj->ni', (lin(Om + e) - lin(Om - e)) / 2 / e, Q)
            return r.ravel(), J.reshape(len(z), -1), rO.ravel()
        z = np.zeros(nm * 2 * nh); Om = lo
        for _ in range(30):
            r, J, _o = R(z, Om); z = z - np.linalg.solve(J, r)
        sc = 0.02 * np.ones(len(z) + 1); sc[-1] = 0.2
        y = np.r_[z, Om] ; tan = np.zeros(len(y)); tan[-1] = 1; out = []
        while len(out) < nmax:
            r, J, o = R(y[:-1], y[-1]); A = np.c_[J, o] * sc
            T = np.linalg.svd(A)[2][-1]; T *= np.sign(T @ tan) or 1; tan = T
            out.append(np.r_[y, s.stable(y[:-1], y[-1], E)])
            if y[-1] > hi: break
            step = ds
            while True:
                yn = y + sc * T * step
                for it in range(8):
                    r, J, o = R(yn[:-1], yn[-1])
                    d = np.linalg.solve(np.r_[np.c_[J, o] * sc, T[None]], np.r_[r, T @ ((yn - y) / sc) - step])
                    yn = yn - sc * d
                    if np.abs(d).max() < 1e-9: break
                if np.abs(d).max() < 1e-7: break
                step /= 2
            ds = min(step * (1.3 if it < 4 else 0.8), 0.25); y = yn
        return np.array(out)

    def stable(s, z, Om, E):
        """Floquet multipliers from the monodromy matrix (piecewise exponential over the period)."""
        q = z.reshape(s.nm, -1) @ E; nt = q.shape[1]; h = 2 * np.pi / Om / nt; nm = s.nm
        kq = s.k @ q; N = 0.5 * np.sum(q * kq, 0); Phi = np.eye(2 * nm)
        A = np.zeros((nt, 2 * nm, 2 * nm)); A[:, :nm, nm:] = np.eye(nm); A[:, nm:, nm:] = -np.diag(2 * s.zeta * s.w)
        A[:, nm:, :nm] = -np.diag(s.w**2) - (N[None, None] * s.k[:, :, None] + kq[:, None] * kq[None]).transpose(2, 0, 1)
        for X in expm(A * h): Phi = X @ Phi
        return float(np.abs(np.linalg.eigvals(Phi)).max() < 1 + 1e-6)


# ---------- periodic Timoshenko beam ----------
class Periodic:
    """Unit cell of two segments: (E, rho, nu, length). Rectangular section of height h, unit width."""
    def __init__(s, segs, h, eta=0.0):
        s.segs, s.h, s.eta = segs, h, eta; s.a = sum(g[3] for g in segs)

    def A(s, g, w):
        E, rho, nu, _ = g; E = E * (1 + 1j * s.eta); G = E / 2 / (1 + nu); k = 5 / 6; A, I = s.h, s.h**3 / 12
        # state: w, theta, M, V    w' = theta + V/kGA, theta' = M/EI, M' = -V - rho I w^2 theta, V' = -rho A w^2 w
        return np.array([[0, 1, 0, 1 / (k * G * A)], [0, 0, 1 / (E * I), 0], [0, -rho * I * w**2, 0, -1], [-rho * A * w**2, 0, 0, 0]], complex)

    def T(s, w):
        T = np.eye(4)
        for g in s.segs: T = expm(s.A(g, w) * g[3]) @ T
        return T

    def kappa(s, w):
        return np.log(np.linalg.eigvals(s.Ts(w))) / 1j

    def Ts(s, w):
        """Transfer matrix of the cell in scaled units."""
        EI = s.segs[0][0] * s.h**3 / 12
        S = np.diag([s.a, 1, EI / s.a, EI / s.a**2]); return np.linalg.solve(S, s.T(w) @ S)

    def frf(s, w, n):
        """Tip displacement over base displacement, base clamped to a moving support, free end."""
        seg = []
        for g in s.segs:                        # dynamic stiffness of each segment: spectral elements
            T = expm(s.A(g, w) * g[3]); X = np.linalg.inv(T[:2, 2:])
            seg.append((-X @ T[:2, :2], X, T[2:, :2] - T[2:, 2:] @ X @ T[:2, :2], T[2:, 2:] @ X))
        seg = seg * n; N = len(seg); K = np.zeros((2 * N + 2,) * 2, complex)
        for i, (a, b, c, d) in enumerate(seg):
            p, q = slice(2 * i, 2 * i + 2), slice(2 * i + 2, 2 * i + 4)
            K[p, p] -= a; K[p, q] -= b; K[q, p] += c; K[q, q] += d
        return np.linalg.solve(K[2:, 2:], -K[2:, 0])[-2]


# ---------- nanotube conveying fluid, nonlocal beam ----------
def cnt(u, e, beta=0.3, N=10):
    """Hinged-hinged nonlocal beam: EI w'''' + (1 - e^2 d2)[u^2 w'' + 2 sqrt(beta) u w'_t + w_tt] = 0."""
    n = np.arange(1, N + 1); L = n * np.pi
    m, r = np.meshgrid(n, n)                        # r: test, m: trial
    with np.errstate(divide='ignore', invalid='ignore'):
        D = np.where((m + r) % 2 == 1, 4 * r * m / (r**2 - m**2 + (r == m)), 0.0)    # 2 int sin(r) (sin m)' dx
    g = 1 + e**2 * L**2
    M = np.diag(g); C = 2 * np.sqrt(beta) * u * D * g[None, :]; K = np.diag(L**4 - u**2 * L**2 * g)
    Mi = np.linalg.inv(M); I, Z = np.eye(N), np.zeros((N, N))
    return np.linalg.eigvals(np.block([[Z, I], [-Mi @ K, -Mi @ C]]))


# ---------- drawing ----------
W, H = 480, 300
FIGDIR = 'figures'


class Fig:
    """A small SVG writer. Colours come from CSS classes, so the figures follow the light and dark themes."""
    def __init__(s, label): s.o = [f'<svg class="theme-fig" viewBox="0 0 {W} {H}" role="img" aria-label="{label}">']

    def add(s, t): s.o.append(t)

    def text(s, x, y, t, c='', a='middle', rot=None):
        r = f' transform="rotate({rot} {x:.0f} {y:.0f})"' if rot else ''
        s.add(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{a}"{f" class={chr(34)}{c}{chr(34)}" if c else ""}{r}>{t}</text>')

    def path(s, x, y, c, close=False):
        x, y = np.asarray(x, float), np.asarray(y, float); k = simplify(x, y)
        s.add(f'<path class="{c}" d="M' + 'L'.join(f'{a:.1f} {b:.1f}' for a, b in zip(x[k], y[k])) + ('Z' if close else '') + '"/>')

    def dots(s, x, y, c, r=3.4):
        for a, b in zip(x, y): s.add(f'<circle class="{c}" cx="{a:.1f}" cy="{b:.1f}" r="{r}"/>')

    def svg(s): return ''.join(s.o) + '</svg>'


def simplify(x, y, tol=0.12):
    """Douglas-Peucker: drop points that do not change the drawn curve."""
    keep = np.zeros(len(x), bool); keep[[0, -1]] = True; todo = [(0, len(x) - 1)]
    while todo:
        i, j = todo.pop()
        if j - i < 2: continue
        dx, dy = x[j] - x[i], y[j] - y[i]; n = np.hypot(dx, dy)
        u, v = x[i + 1:j] - x[i], y[i + 1:j] - y[i]
        d = np.abs(u * dy - v * dx) / n if n > 1e-9 else np.hypot(u, v)
        k = int(d.argmax())
        if d[k] > tol: keep[i + 1 + k] = True; todo += [(i, i + 1 + k), (i + 1 + k, j)]
    return keep


class Axes:
    def __init__(s, fig, box, xl, yl, xt, yt, xlabel='', ylabel='', fmt=('{:g}', '{:g}'), xticks=True, yticks=True, lx=38):
        s.f, (s.x0, s.y0, s.x1, s.y1), s.xl, s.yl = fig, box, xl, yl
        for v in xt:
            p = s.X(v); fig.add(f'<path class="f-axis" d="M{p:.1f} {s.y1}v4"/>')
            if xticks: fig.text(p, s.y1 + 17, fmt[0].format(v).replace('-', '−'), 'f-tick')
        for v in yt:
            p = s.Y(v); fig.add(f'<path class="f-axis" d="M{s.x0} {p:.1f}h-4"/>')
            if yticks: fig.text(s.x0 - 7, p + 4, fmt[1].format(v), 'f-tick', 'end')
        fig.add(f'<path class="f-axis" d="M{s.x0} {s.y0}V{s.y1}H{s.x1}"/>')
        if xlabel: fig.text((s.x0 + s.x1) / 2, s.y1 + 35, xlabel)
        if ylabel: fig.text(s.x0 - lx, (s.y0 + s.y1) / 2, ylabel, rot=-90)

    def X(s, v): return s.x0 + (np.asarray(v) - s.xl[0]) / (s.xl[1] - s.xl[0]) * (s.x1 - s.x0)

    def Y(s, v): return s.y1 - (np.asarray(v) - s.yl[0]) / (s.yl[1] - s.yl[0]) * (s.y1 - s.y0)

    def line(s, x, y, c):
        """Draw a curve, cut at the limits of the axes."""
        x, y = np.asarray(x, float), np.asarray(y, float)
        ok = (x >= s.xl[0]) & (x <= s.xl[1]) & (y >= s.yl[0] - 1e-9) & (y <= s.yl[1]) & np.isfinite(y)
        for r in runs(ok):
            if len(r) > 1: s.f.path(s.X(x[r]), s.Y(y[r]), c)

    def text(s, x, y, t, c='', a='start', dx=0, dy=0): s.f.text(s.X(x) + dx, s.Y(y) + dy, t, c, a)


def runs(m): return [r for r in np.split(np.arange(len(m)), np.where(np.diff(m.astype(int)))[0] + 1) if m[r[0]]]


VIRIDIS = np.array([[68, 1, 84], [71, 44, 122], [59, 81, 139], [44, 113, 142], [33, 144, 141], [39, 173, 129], [92, 200, 99], [170, 220, 50], [253, 231, 37]], float)
DIVERGE = np.array([[15, 52, 104], [47, 105, 173], [120, 168, 214], [198, 219, 238], [246, 246, 244], [247, 219, 180], [232, 171, 98], [190, 113, 28], [120, 64, 8]], float)


def cmap(v, m):
    v = np.clip(v, 0, 1) * (len(m) - 1); return np.stack([np.interp(v, np.arange(len(m)), m[:, k]) for k in range(3)], -1)


def save(img, name):
    os.makedirs(FIGDIR, exist_ok=True); img.save(f'{FIGDIR}/{name}.webp', quality=88, method=6)
    return f'{FIGDIR}/{name}.webp'


# 1. Internal resonance -------------------------------------------------------
def fig_nonlinear():
    B = Beam31(4.5, zeta=.001, F=1); w1 = B.w[0]; r = B.hb(.98 * w1, 1.16 * w1, nmax=2500)
    Q = r[:, :-2].reshape(len(r), 3, -1); O = r[:, -2] / w1; st = r[:, -1] > 0
    pk = np.abs(B.phi).max(1)
    a1, a2 = pk[0] * np.hypot(Q[:, 0, 0], Q[:, 0, 1]), pk[1] * np.hypot(Q[:, 1, 2], Q[:, 1, 3])
    print(f'nonlinear: w2/w1 = {B.w[1] / w1:.3f}, peaks {a1.max():.2f} {a2.max():.3f}')
    f = Fig('Computed frequency response of a hinged-clamped beam near a 3:1 internal resonance, with stable and unstable branches')
    tx = [1, 1.05, 1.1, 1.15]
    A = Axes(f, (62, 14, 468, 146), (.98, 1.16), (0, 2.1), tx, [0, .5, 1, 1.5, 2], xticks=False, ylabel='Mode 1')
    C = Axes(f, (62, 166, 468, 252), (.98, 1.16), (0, .21), tx, [0, .1, .2], 'Excitation frequency, Ω/ω₁', 'Mode 2')
    for ax, a, c in ((A, a1, 'f-c1'), (C, a2, 'f-c2')):
        for m, d in ((st, ''), (~st, ' f-dash')):
            for k in runs(m):
                k = np.arange(max(k[0] - 1, 0), min(k[-1] + 2, len(O))) if d else k
                ax.line(O[k], a[k], c + d)
    f.add('<path class="f-c1" d="M354 100h26"/><path class="f-c1 f-dash" d="M354 118h26"/>')
    f.text(387, 104, 'stable', 'f-tick', 'start'); f.text(387, 122, 'unstable', 'f-tick', 'start')
    return f.svg()


# 2. Rotating pre-twisted blade ------------------------------------------------
def fig_rotating():
    b = Blade(stagger=30, twist=45); rpm = np.linspace(0, 20000, 41)
    fr = np.array([b.modes(n * np.pi / 30, 5)[0] for n in rpm])
    print('rotating: rest', fr[0].round(1), 'at 20000 rpm', fr[-1].round(1))
    f = Fig('Computed Campbell diagram and first three mode shapes of a rotating pre-twisted blade')
    A = Axes(f, (52, 14, 256, 252), (0, 20), (0, 2.5), [0, 5, 10, 15, 20], [0, .5, 1, 1.5, 2, 2.5], 'Speed (10³ rpm)', 'Frequency (kHz)')
    for k in (2, 4, 6):
        y = k * rpm / 60e3; A.line(rpm / 1e3, y, 'f-ghost')
        f.text(A.X(20) + 3, A.Y(y[-1]) + 4, f'{k}×', 'f-tick', 'start')
        for m in range(4):
            g = y - fr[:, m] / 1e3; i = np.where(g[:-1] * g[1:] < 0)[0]
            for i in i:
                t = g[i] / (g[i] - g[i + 1]); x = rpm[i] + t * (rpm[i + 1] - rpm[i]); f.dots([A.X(x / 1e3)], [A.Y(k * x / 60e3)], 'f-open', 3.6)
    dots = [o for o in f.o if 'f-open' in o]; f.o = [o for o in f.o if 'f-open' not in o]
    for m in range(4): A.line(rpm / 1e3, fr[:, m] / 1e3, 'f-c1')
    f.o += dots
    for m in range(3): A.text(0, fr[0, m] / 1e3, str(m + 1), 'f-lab', dx=7, dy=-6)
    # mode shapes
    na, nc = 90, 36; ga, gc = np.linspace(-1, 1, na + 1), np.linspace(-1, 1, nc + 1)
    P = b.at(*[v.ravel() for v in np.meshgrid(ga, gc, [0.], indexing='ij')]); _, U = b.modes(0, 3)
    X0 = P @ b.X.T; S = 3 * 2; w, h, x0, y0 = 192, 262, 284, 6
    img = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0)); dr = ImageDraw.Draw(img)
    el, az = np.radians(16), np.radians(-14)
    ex = np.array([0, np.cos(az), np.sin(az)]); ez = np.array([np.cos(el), np.sin(el) * np.sin(az), -np.sin(el) * np.cos(az)]); ey = np.cross(ez, ex)
    sc = 1010
    for m in range(3):
        u = P @ U[m].T; mag = np.linalg.norm(u, axis=1); u = u / mag.max() * .017; mag /= mag.max()
        if m == 0 and u[-1, 1] < 0: u = -u
        cx = 34 + 63 * m
        def pr(X): return np.stack([cx + sc * (X @ ex), h - 58 - sc * (X @ ez)], -1)
        g = pr(X0).reshape(na + 1, nc + 1, 2); rim = np.r_[g[:, 0], g[-1], g[::-1, -1], g[0, ::-1]]
        f.path(rim[:, 0] + x0, rim[:, 1] + y0, 'f-ghost', True)
        X = X0 + u; p = pr(X).reshape(na + 1, nc + 1, 2) * S; dep = (X @ ey).reshape(na + 1, nc + 1); G = X.reshape(na + 1, nc + 1, 3)
        n = np.cross(G[1:, 1:] - G[:-1, :-1], G[1:, :-1] - G[:-1, 1:]); n /= np.linalg.norm(n, axis=-1, keepdims=True)
        lt = np.array([.35, .55, -.75]); lt = lt / np.linalg.norm(lt); sh = .74 + .32 * np.abs(n @ lt)
        mc = mag.reshape(na + 1, nc + 1); mc = (mc[1:, 1:] + mc[:-1, :-1]) / 2
        col = np.clip(cmap(.08 + .92 * mc, VIRIDIS) * sh[..., None], 0, 255).astype(int)
        for i, j in zip(*np.unravel_index(np.argsort(dep[:-1, :-1].ravel()), (na, nc))):
            q = [tuple(p[i, j]), tuple(p[i + 1, j]), tuple(p[i + 1, j + 1]), tuple(p[i, j + 1])]
            dr.polygon(q, fill=tuple(col[i, j]) + (255,), outline=tuple(col[i, j]) + (255,))
        f.text(x0 + cx, 284, f'Mode {m + 1}', 'f-tick')
    src = save(img.resize((w * 3, h * 3), Image.LANCZOS), 'blade-modes')
    f.add(f'<image href="{src}" x="{x0}" y="{y0}" width="{w}" height="{h}"/>')
    return f.svg()


# 3. Band gaps -----------------------------------------------------------------
def fig_spectral():
    al, ep = (70e9, 2700, .33), (3.5e9, 1180, .37)
    p = Periodic([(*al, .03), (*ep, .03)], .01); fq = np.linspace(20, 20000, 1600)
    k = np.array([p.kappa(2 * np.pi * v) for v in fq]); j = np.abs(k.imag).argmin(1)
    kr, ki = np.abs(k.real[np.arange(len(fq)), j]) / np.pi, np.abs(k.imag).min(1); ok = ki < 1e-6
    p.eta = .01; H = 20 * np.log10([abs(p.frf(2 * np.pi * v, 6)) for v in fq])
    f = Fig('Computed dispersion curves of a periodic beam and the transmission through six unit cells, with two band gaps')
    yl, yt = (0, 20), [0, 5, 10, 15, 20]
    a, b = (52, 14, 232, 252), (262, 14, 468, 252)
    gaps = [(fq[r[0]] / 1e3, fq[r[-1]] / 1e3) for r in runs(~ok)]; print('spectral: gaps (kHz)', np.round(gaps, 2))
    for lo, hi in gaps:
        for q in (a, b):
            y = lambda v: q[3] - v / 20 * (q[3] - q[1]); f.add(f'<rect class="f-gap" x="{q[0]}" y="{y(hi):.1f}" width="{q[2] - q[0]}" height="{y(lo) - y(hi):.1f}"/>')
    A = Axes(f, a, (0, 1), yl, [0, .25, .5, .75, 1], yt, 'Wavenumber, κa/π', 'Frequency (kHz)', fmt=('{:g}', '{:g}'))
    C = Axes(f, b, (-40, 40), yl, [-40, -20, 0, 20, 40], yt, 'Transmission (dB)', yticks=False, fmt=('{:g}', '{:g}'))
    for r in runs(ok): A.line(kr[r], fq[r] / 1e3, 'f-c1')
    f.add(f'<path class="f-ghost" d="M{C.X(0):.1f} 14V252"/>'); C.line(H, fq / 1e3, 'f-c2')
    g = max(gaps[:2], key=lambda v: v[1] - v[0]); A.text(.5, sum(g) / 2, 'band gap', 'f-tick', 'middle', dy=4)
    return f.svg()


# 4. Full-field reconstruction from strain ---------------------------------------
def fig_inverse():
    kw = dict(L=.30, b=.20, h=.002, twist=0, stagger=0)
    class Al(Blade): E, nu, rho = 70e9, .33, 2700.
    ref, mod = Al(p=(14, 10, 2), **kw), Al(p=(10, 7, 2), **kw)
    fr, U = ref.modes(0, 30); fm, V = mod.modes(0, 12)
    gp, gw = leggauss(20); pa, pc = (v.ravel() for v in np.meshgrid(gp, gp, indexing='ij'))      # smooth pressure patch
    wt = np.outer(gw, gw).ravel() * np.exp(-((pa - .5)**2 * 2.25 + (pc + .5)**2) / 2 / .4**2)
    F = wt @ np.array([ref.at([a], [c], [0.])[0] for a, c in zip(pa, pc)]); f0 = .98 * fr[4]
    q = (U[:, 1] @ F) / ((2 * np.pi)**2 * (fr**2 * (1 + .01j) - f0**2))
    sa, sc = np.array([(a, c) for a in (-.9, -.35, .2, .7) for c in (-.75, 0, .75)]).T; t = np.ones(12)
    def eps(m, U): g = m.strain(sa, sc, t, U); return np.stack([g[..., 0, 0], g[..., 2, 2], g[..., 0, 2] + g[..., 2, 0]], -1).reshape(len(U), -1)
    e = np.real(q @ eps(ref, U)); rng = np.random.default_rng(1); e = e + .02 * np.sqrt((e**2).mean()) * rng.standard_normal(e.shape)
    qh = np.linalg.lstsq(eps(mod, V).T, e, rcond=None)[0]
    n = (300, 200); g = [v.ravel() for v in np.meshgrid(np.linspace(-1, 1, n[0]), np.linspace(-1, 1, n[1]), [0.], indexing='ij')]
    u = np.real(q @ (U[:, 1] @ ref.at(*g).T)); uh = qh @ (V[:, 1] @ mod.at(*g).T)
    err = np.linalg.norm(u - uh) / np.linalg.norm(u); s = np.abs(u).max(); print(f'inverse: {f0:.0f} Hz, modes {fr[:6].round(0)}, error {100 * err:.1f} %')
    f = Fig('Computed displacement field of a vibrating plate and the field reconstructed from twelve strain sensors')
    w, h = 219, 146
    for x, v, name, ttl in ((12, u, 'field-reference', 'Reference'), (249, uh, 'field-reconstructed', 'Reconstructed')):
        Z = (v / s).reshape(n).T[::-1]; im = Image.fromarray(np.clip(cmap(.5 + .5 * Z, DIVERGE), 0, 255).astype(np.uint8)).resize((876, 584), Image.BICUBIC)
        Zb = np.asarray(Image.fromarray(Z.astype(np.float32)).resize((876, 584), Image.BICUBIC)); lev = np.floor(Zb * 5 + .5)
        e_ = np.zeros(Zb.shape, bool); e_[:-1] |= lev[:-1] != lev[1:]; e_[:, :-1] |= lev[:, :-1] != lev[:, 1:]
        a = np.asarray(im).astype(float); a[e_] = a[e_] * .55; im = Image.fromarray(a.astype(np.uint8))
        f.text(x + w / 2, 30, ttl); f.add(f'<image href="{save(im, name)}" x="{x}" y="42" width="{w}" height="{h}"/><rect class="f-frame" x="{x}" y="42" width="{w}" height="{h}"/>')
        f.add(f'<path class="f-clamp" d="M{x - 1.5} 42v{h}"/>')
    f.dots(249 + w * (sa + 1) / 2, 42 + h * (1 - sc) / 2, 'f-sensor', 4)
    f.dots([256], [207], 'f-sensor', 4); f.text(266, 211, f'strain sensor; error {100 * err:.1f} %', 'f-tick', 'start')
    f.add('<defs><linearGradient id="fg-div">' + ''.join(f'<stop offset="{i / 8:g}" stop-color="rgb({",".join(str(int(c)) for c in r)})"/>' for i, r in enumerate(DIVERGE)) + '</linearGradient></defs><rect x="140" y="236" width="200" height="10" fill="url(#fg-div)" class="f-bar"/>')
    for v, x in (('−1', 140), ('0', 240), ('1', 340)): f.text(x, 262, v, 'f-tick')
    f.text(240, 284, 'Normalized displacement')
    return f.svg()


# 5. Neural-network surrogate ------------------------------------------------------
LO, HI = np.array([0, 0, 0, 2.]), np.array([60, 20000, 60, 5.])       # twist, rpm, stagger, thickness (mm)


def blade_freq(v): return Blade(twist=v[0], stagger=v[2], h=v[3] / 1e3, p=(9, 6, 2)).modes(v[1] * np.pi / 30, 4)[0]


def fig_learning():
    from scipy.stats import qmc
    from sklearn.neural_network import MLPRegressor
    X = LO + (HI - LO) * qmc.LatinHypercube(4, seed=2).random(700)
    tw = np.linspace(0, 60, 13); chk = np.stack([tw, 0 * tw + 10000, 0 * tw + 30, 0 * tw + 3], 1)
    with ProcessPoolExecutor() as ex: Y = np.array(list(ex.map(blade_freq, np.r_[X, chk], chunksize=8)))
    Y, Yc = Y[:700], Y[700:]; tr, te = slice(0, 600), slice(600, 700)
    nx = lambda v: 2 * (v - LO) / (HI - LO) - 1; m, s = np.log(Y[tr]).mean(0), np.log(Y[tr]).std(0)
    net = MLPRegressor(hidden_layer_sizes=(40, 40), activation='tanh', solver='lbfgs', alpha=1e-4, max_iter=6000, max_fun=10**6, tol=1e-9, random_state=0).fit(nx(X[tr]), (np.log(Y[tr]) - m) / s)
    pred = lambda v: np.exp(net.predict(nx(v)) * s + m)
    e = np.abs(pred(X[te]) / Y[te] - 1); print(f'learning: held-out error mean {100 * e.mean():.2f} %, max {100 * e.max():.1f} %; curve points max {100 * np.abs(pred(chk) / Yc - 1).max():.2f} %')
    t = np.linspace(0, 60, 121); yp = pred(np.stack([t, 0 * t + 10000, 0 * t + 30, 0 * t + 3], 1)) / 1e3
    f = Fig('Natural frequencies of a rotating blade against pre-twist angle, predicted by a neural network and computed with the full model')
    A = Axes(f, (56, 38, 468, 252), (-2, 62), (0, 2.5), [0, 15, 30, 45, 60], [0, .5, 1, 1.5, 2, 2.5], 'Pre-twist angle (deg)', 'Frequency (kHz)')
    for k in range(4): A.line(t, yp[:, k], 'f-c1'); f.dots(A.X(tw), A.Y(Yc[:, k] / 1e3), 'f-open')
    f.add('<path class="f-c1" d="M70 18h26"/>'); f.text(103, 22, 'neural network', 'f-tick', 'start'); f.dots([222], [18], 'f-open'); f.text(232, 22, '3D blade model (not used in training)', 'f-tick', 'start')
    return f.svg()


# 6. Nanotube conveying fluid ---------------------------------------------------------
def fig_nano():
    u = np.linspace(0, 6.6, 1321)
    f = Fig('Computed natural frequency and growth rate of a carbon nanotube conveying fluid against flow velocity for three nonlocal parameters')
    A = Axes(f, (56, 14, 468, 136), (0, 6.6), (0, 44), range(7), [0, 10, 20, 30, 40], xticks=False, ylabel='Frequency')
    C = Axes(f, (56, 156, 468, 252), (0, 6.6), (0, 20), range(7), [0, 10, 20], 'Dimensionless flow velocity', 'Growth rate')
    for e, c, lab in ((0, 'f-c1', '0'), (.05, 'f-c3', '0.05'), (.1, 'f-c2', '0.1')):
        ev = np.array([cnt(v, e) for v in u]); W2 = np.sort(np.abs(ev.imag), 1)[:, [0, 2]]; gr = ev.real.max(1)
        print(f'nano e0a/L={e}: divergence at u = {u[np.argmax(gr > 1e-2)]:.2f}, exact {np.pi / np.sqrt(1 + (e * np.pi)**2):.2f}')
        for k in range(2): A.line(u, W2[:, k], c)
        C.line(u, np.where(gr > 1e-3, gr, 0), c)
    f.text(64, 170, 'e₀a/L', 'f-tick', 'start')
    for i, (c, lab) in enumerate((('f-c1', '0 (local)'), ('f-c3', '0.05'), ('f-c2', '0.10'))):
        f.add(f'<path class="{c}" d="M66 {184 + 17 * i}h24"/>'); f.text(97, 188 + 17 * i, lab, 'f-tick', 'start')
    return f.svg()


FIGS = dict(nonlinear=fig_nonlinear, rotating=fig_rotating, spectral=fig_spectral, inverse=fig_inverse, learning=fig_learning, nano=fig_nano)


def main(names):
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    for name in names or FIGS:
        svg = FIGS[name]()
        with open('index.html', encoding='utf-8') as fh: page = fh.read()
        page, n = re.subn(rf'(<!-- fig:{name}:start -->).*?(<!-- fig:{name}:end -->)', lambda m: m[1] + svg + m[2], page, flags=re.S)
        if n != 1: sys.exit(f'index.html: marks for {name} not found')
        with open('index.html', 'w', encoding='utf-8') as fh: fh.write(page)


if __name__ == '__main__':
    main(sys.argv[1:])
