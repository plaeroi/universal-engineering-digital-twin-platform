"""Discrete linear Kalman update with Joseph covariance and NIS gating."""

import math
from typing import Any

import numpy as np
from numpy.typing import ArrayLike, NDArray

Array = NDArray[np.float64]


def covariance(value: ArrayLike, dimension: int) -> Array:
    if not 1 <= dimension <= 16:
        raise ValueError("covariance dimension outside [1,16]")
    a = np.asarray(value, dtype=np.float64)
    if a.ndim == 0:
        a = np.eye(dimension) * a
    elif a.shape == (dimension,):
        a = np.diag(a)
    if a.shape != (dimension, dimension) or not np.all(np.isfinite(a)):
        raise ValueError("covariance shape or finiteness invalid")
    scale = max(1.0, float(np.max(np.abs(a))))
    if not np.allclose(a, a.T, atol=1e-12 * scale, rtol=0):
        raise ValueError("covariance must be symmetric")
    a = (a + a.T) / 2
    if float(np.linalg.eigvalsh(a).min()) < -1e-12 * scale:
        raise ValueError("covariance must be positive semidefinite")
    return a


def kalman_step(
    state: ArrayLike,
    cov: ArrayLike,
    F: ArrayLike,
    Q: ArrayLike,
    H: ArrayLike,
    z: ArrayLike | None = None,
    R: ArrayLike | None = None,
    predicted_state: ArrayLike | None = None,
    gate: float = 9.0,
) -> dict[str, Any]:
    x = np.asarray(state, dtype=np.float64)
    if x.ndim != 1 or not np.all(np.isfinite(x)):
        raise ValueError("state must be a finite vector")
    n = len(x)
    f, h = np.asarray(F, dtype=np.float64), np.asarray(H, dtype=np.float64)
    if (
        f.shape != (n, n)
        or h.ndim != 2
        or h.shape[1] != n
        or not 1 <= h.shape[0] <= 16
        or not np.all(np.isfinite(f))
        or not np.all(np.isfinite(h))
    ):
        raise ValueError("transition or observation matrix invalid")
    if not math.isfinite(gate) or gate <= 0:
        raise ValueError("NIS gate must be finite and positive")
    xp = f @ x if predicted_state is None else np.asarray(predicted_state, dtype=np.float64)
    if xp.shape != x.shape or not np.all(np.isfinite(xp)):
        raise ValueError("predicted state invalid")
    pp = covariance(f @ covariance(cov, n) @ f.T + covariance(Q, n), n)
    result: dict[str, Any] = {
        "state": xp.tolist(),
        "covariance": pp.tolist(),
        "innovation": None,
        "innovation_covariance": None,
        "nis": None,
        "gated": False,
        "missing": z is None,
        "warnings": [],
        "gain": None,
    }
    if z is None:
        return result
    m = h.shape[0]
    observation = np.asarray(z, dtype=np.float64)
    if observation.ndim == 0 and m == 1:
        observation = observation.reshape(1)
    if observation.shape != (m,) or not np.all(np.isfinite(observation)) or R is None:
        raise ValueError("observation and covariance required with valid dimensions")
    r = covariance(R, m)
    innovation = observation - h @ xp
    s = covariance(h @ pp @ h.T + r, m)
    condition = float(np.linalg.cond(s))
    if not math.isfinite(condition) or condition > 1e12 or float(np.linalg.eigvalsh(s).min()) <= 0:
        raise ValueError("innovation covariance singular or ill-conditioned")
    if condition > 1e8:
        result["warnings"].append("innovation covariance is poorly conditioned")
    gain = np.linalg.solve(s, h @ pp).T
    nis = float(innovation @ np.linalg.solve(s, innovation))
    result.update(
        innovation=innovation.tolist(),
        innovation_covariance=s.tolist(),
        nis=nis,
        gated=nis > gate,
        gain=gain.tolist(),
    )
    if nis <= gate:
        identity = np.eye(n) - gain @ h
        posterior = covariance(identity @ pp @ identity.T + gain @ r @ gain.T, n)
        updated = xp + gain @ innovation
        if not np.all(np.isfinite(updated)):
            raise ValueError("posterior overflow")
        result.update(state=updated.tolist(), covariance=posterior.tolist())
    return result
