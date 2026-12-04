"""Independent reference for the ITS estimator: pure-Python OLS + Newey-West.

No numpy, no statsmodels — written from the textbook formulas so the paper's
appendix numbers are checked by a second implementation, not re-read from the
first:
    beta = (X'X)^-1 X'y
    S    = sum_t e_t^2 x_t x_t'
           + sum_{l=1..L} (1 - l/(L+1)) sum_{t>l} e_t e_{t-l} (x_t x_{t-l}' + x_{t-l} x_t')
    V    = c (X'X)^-1 S (X'X)^-1, c = 1 (statsmodels' HAC default: no n/(n-k) correction;
           checked: with c = n/(n-k) the standard errors do NOT match)
"""
from __future__ import annotations

import math


def _inv(a):
    n = len(a)
    m = [row[:] + [1.0 if i == j else 0.0 for j in range(n)] for i, row in enumerate(a)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        m[c], m[p] = m[p], m[c]
        piv = m[c][c]
        m[c] = [v / piv for v in m[c]]
        for r in range(n):
            if r != c:
                f = m[r][c]
                m[r] = [a_ - f * b_ for a_, b_ in zip(m[r], m[c])]
    return [row[n:] for row in m]


def _mm(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))]
            for i in range(len(a))]


def segmented_ols_hac(y: list[float], n_pre: int, maxlags: int = 1, correction: bool = False):
    n = len(y)
    X = [[1.0, float(t), 1.0 if t >= n_pre else 0.0,
          float(t - n_pre + 1) if t >= n_pre else 0.0] for t in range(n)]
    k = len(X[0])
    Xt = [list(col) for col in zip(*X)]
    XtX_inv = _inv(_mm(Xt, X))
    beta = [row[0] for row in _mm(XtX_inv, _mm(Xt, [[v] for v in y]))]
    e = [y[t] - sum(X[t][j] * beta[j] for j in range(k)) for t in range(n)]
    S = [[sum(e[t] ** 2 * X[t][i] * X[t][j] for t in range(n)) for j in range(k)]
         for i in range(k)]
    for lag in range(1, maxlags + 1):
        w = 1.0 - lag / (maxlags + 1)
        for i in range(k):
            for j in range(k):
                S[i][j] += w * sum(e[t] * e[t - lag] * (X[t][i] * X[t - lag][j]
                                                         + X[t - lag][i] * X[t][j])
                                   for t in range(lag, n))
    V = _mm(_mm(XtX_inv, S), XtX_inv)
    c = n / (n - k) if correction else 1.0
    se = [math.sqrt(c * V[i][i]) for i in range(k)]
    ss_res = sum(v * v for v in e)
    ybar = sum(y) / n
    r2 = 1 - ss_res / sum((v - ybar) ** 2 for v in y)
    return beta, se, r2
