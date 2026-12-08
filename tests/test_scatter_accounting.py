"""Synthetic regression checks for the finite-flux accounting contract."""
import numpy as np
import pytest

from tess_scattered_light_quality_audit.lightcurve_metrics import scatter_comparison


@pytest.mark.parametrize("missing", [np.nan, np.inf, -np.inf])
def test_missing_flux_not_counted_as_quality_rejection(missing):
    result = scatter_comparison(
        np.array([1.0, 2.0, 3.0, missing, missing]),
        np.array([True, True, False, True, False]),
    )
    assert (result.n_all, result.n_kept, result.n_excluded) == (3, 2, 1)
    assert result.n_nonfinite == 2
    assert result.scatter_ratio_rms == pytest.approx(np.sqrt(2 / 3) / 0.5)


def test_all_finite_counts_unchanged():
    result = scatter_comparison(np.array([1.0, 2.0, 3.0]), [True, True, False])
    assert (result.n_all, result.n_kept, result.n_excluded, result.n_nonfinite) == (3, 2, 1, 0)


def test_missing_flux_does_not_imply_any_quality_loss():
    result = scatter_comparison(np.array([1.0, 2.0, np.nan]), [True, True, True])
    assert result.n_excluded == 0
    assert result.n_nonfinite == 1
    assert result.scatter_ratio_rms == pytest.approx(1.0)
