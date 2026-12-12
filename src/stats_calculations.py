import numpy as np
import pandas as pd
from scipy import stats


def cohens_d(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    n_a, n_b = len(a), len(b)
    pooled_var = ((n_a - 1) * a.var(ddof=1) + (n_b - 1) * b.var(ddof=1)) / (n_a + n_b - 2)
    return (a.mean() - b.mean()) / np.sqrt(pooled_var)


def bootstrap_mean_diff(a, b, n_boot=10_000, seed=42):
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a, float), np.asarray(b, float)
    diffs = np.empty(n_boot)
    for i in range(n_boot):
        diffs[i] = rng.choice(a, len(a)).mean() - rng.choice(b, len(b)).mean()
    return np.percentile(diffs, [2.5, 97.5])


def compare_groups(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    t_stat, t_p = stats.ttest_ind(a, b, equal_var=False)
    _, u_p = stats.mannwhitneyu(a, b, alternative="two-sided")
    low, high = bootstrap_mean_diff(a, b)
    return {
        "n_a": len(a), "n_b": len(b),
        "mean_a": a.mean(), "mean_b": b.mean(), "diff": a.mean() - b.mean(),
        "boot_ci_low": low, "boot_ci_high": high,
        "welch_t": t_stat, "welch_p": t_p, "mannwhitney_p": u_p,
        "cohens_d": cohens_d(a, b),
    }


def ols(X, y, names):
    X, y = np.asarray(X, float), np.asarray(y, float)
    n, k = X.shape
    xtx_inv = np.linalg.inv(X.T @ X)
    beta = xtx_inv @ X.T @ y
    residuals = y - X @ beta
    sigma2 = residuals @ residuals / (n - k)
    se = np.sqrt(np.diag(sigma2 * xtx_inv))
    t_vals = beta / se
    p_vals = 2 * stats.t.sf(np.abs(t_vals), df=n - k)
    t_crit = stats.t.ppf(0.975, df=n - k)
    table = pd.DataFrame({
        "coef": beta, "std_err": se, "t": t_vals, "p_value": p_vals,
        "ci_low": beta - t_crit * se, "ci_high": beta + t_crit * se,
    }, index=names)
    centred = y - y.mean()
    table.attrs["r_squared"] = 1 - (residuals @ residuals) / (centred @ centred)
    table.attrs["n"] = n
    return table
