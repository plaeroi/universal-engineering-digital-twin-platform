"""Independent analytical references and repeated seeded estimation experiments."""

import math

import numpy as np
import pytest

from uedtp.estimation import covariance, kalman_step
from uedtp.models import get_model
from uedtp.units import convert, convert_uncertainty


def test_thermal_analytical_constant_heating():
    model = get_model("thermal", {"ambient": 280.0, "tau": 7.0})
    actual = model.simulate_trajectory([300.0], 0.37, 100, 2.0)[-1][0]
    expected = 294.0 + (300.0 - 294.0) * math.exp(-37.0 / 7.0)
    assert actual == pytest.approx(expected, abs=1e-11)


@pytest.mark.parametrize("initial,input_voltage", [(0.0, 5.0), (5.0, 0.0), (2.0, -3.0)])
def test_rc_analytical(initial, input_voltage):
    model = get_model("rc", {"resistance": 2000.0, "capacitance": 0.003})
    assert model.predict_state([initial], 4.0, input_voltage)[0] == pytest.approx(
        input_voltage + (initial - input_voltage) * math.exp(-4 / 6)
    )


def test_oscillator_response_and_energy():
    model = get_model("oscillator", {"mass": 2.0, "stiffness": 18.0, "damping": 0.0})
    trajectory = np.asarray(model.simulate_trajectory([0.7, -0.2], 0.013, 1000))
    t = np.arange(1001) * 0.013
    assert np.max(np.abs(trajectory[:, 0] - (0.7 * np.cos(3 * t) - 0.2 / 3 * np.sin(3 * t)))) < 1e-12
    energy = trajectory[:, 1] ** 2 + 9 * trajectory[:, 0] ** 2
    assert np.max(np.abs(energy - energy[0])) < 1e-11


def test_constant_force_free_mass():
    model = get_model("oscillator", {"mass": 2.0, "stiffness": 0.0, "damping": 0.0})
    np.testing.assert_allclose(model.predict_state([1.0, 2.0], 3.0, 4.0), [16.0, 8.0])


def test_hand_calculated_scalar_update_and_missing_and_gate():
    kwargs = {"state": [0.0], "cov": [[2.0]], "F": [[1.0]], "Q": [[1.0]], "H": [[1.0]]}
    result = kalman_step(**kwargs, z=[2.0], R=[[1.0]])
    assert result["state"][0] == pytest.approx(1.5)
    assert result["covariance"][0][0] == pytest.approx(0.75)
    assert result["nis"] == pytest.approx(1.0)
    missing = kalman_step(**kwargs)
    assert missing["missing"] and missing["state"] == [0.0] and missing["covariance"] == [[3.0]]
    gated = kalman_step(**kwargs, z=[100.0], R=[[1.0]])
    assert gated["gated"] and gated["state"] == [0.0] and gated["covariance"] == [[3.0]]


@pytest.mark.parametrize(
    "bad", [[[1.0, 2.0], [0.0, 1.0]], [[1.0, 2.0], [2.0, 1.0]], [[math.nan, 0.0], [0.0, 1.0]], [-1.0, 1.0]]
)
def test_invalid_covariance(bad):
    with pytest.raises(ValueError):
        covariance(bad, 2)


def test_singular_innovation_rejected():
    with pytest.raises(ValueError, match="innovation covariance"):
        kalman_step([0.0], 0.0, [[1.0]], 0.0, [[1.0]], [1.0], 0.0)


def test_covariance_symmetry_psd_repeated():
    p = np.eye(2)
    x = np.zeros(2)
    for _ in range(300):
        result = kalman_step(x, p, [[1.0, 0.1], [0.0, 1.0]], np.eye(2) * 0.01, [[1.0, 0.0]], [0.0], 0.1)
        p, x = np.array(result["covariance"]), np.array(result["state"])
        np.testing.assert_allclose(p, p.T, atol=1e-14)
        assert np.linalg.eigvalsh(p).min() >= 0


def test_independent_same_time_observation_order_invariance():
    def assimilate(order):
        state, p = [0.0, 0.0], np.eye(2)
        for h, z in order:
            result = kalman_step(state, p, np.eye(2), np.zeros((2, 2)), [h], [z], 0.3, gate=1e9)
            state, p = result["state"], result["covariance"]
        return state, p

    observations = [([1.0, 0.2], 0.4), ([0.1, 1.0], -0.8)]
    a, b = assimilate(observations), assimilate(observations[::-1])
    np.testing.assert_allclose(a[0], b[0], atol=1e-14)
    np.testing.assert_allclose(a[1], b[1], atol=1e-14)


def test_ill_conditioned_innovation_rejected():
    with pytest.raises(ValueError, match="ill-conditioned"):
        kalman_step([0.0, 0.0], np.diag([1.0, 1e-15]), np.eye(2), 0.0, np.eye(2), [0.0, 0.0], 0.0)


def test_multiseed_bias_nis_and_covariance_calibration():
    errors, standardized_errors, innovations, nis_values = [], [], [], []
    for seed in range(12):
        rng = np.random.default_rng(seed)
        truth, estimate, p = 0.0, 0.0, 1.0
        for step in range(350):
            truth += rng.normal(0, 0.2)
            measurement = truth + rng.normal(0, 0.5)
            result = kalman_step([estimate], p, [[1.0]], 0.04, [[1.0]], [measurement], 0.25, gate=1e9)
            estimate, p = result["state"][0], result["covariance"][0][0]
            if step > 50:
                errors.append(estimate - truth)
                standardized_errors.append((estimate - truth) ** 2 / p)
                innovations.append(result["innovation"][0])
                nis_values.append(result["nis"])
    assert abs(np.mean(errors)) < 0.04
    assert abs(np.mean(innovations)) < 0.05
    assert 0.85 < np.mean(standardized_errors) < 1.15
    assert 0.85 < np.mean(nis_values) < 1.15


def test_units_and_thermal_invariance():
    assert convert(20.0, "degC", "K") == pytest.approx(293.15)
    assert convert_uncertainty(2.0, "degC", "K") == 2.0
    assert convert(1000.0, "mV", "V") == 1.0
    a = get_model("thermal").predict_state([convert(30.0, "C", "K")], 2.0)[0]
    assert convert(a, "K", "C") == pytest.approx(20 + 10 * math.exp(-0.2))
    for source, target in [("m", "K"), ("fake", "fake")]:
        with pytest.raises(ValueError):
            convert(1.0, source, target)


@pytest.mark.parametrize(
    "model_id,parameters",
    [
        ("bad", {}),
        ("thermal", {"tau": 0.0}),
        ("rc", {"resistance": math.inf}),
        ("oscillator", {"damping": -1.0}),
        ("thermal", {"arbitrary": 1.0}),
    ],
)
def test_model_validation(model_id, parameters):
    with pytest.raises(ValueError):
        get_model(model_id, parameters)


@pytest.mark.parametrize("dt", [0.0, -1.0, math.inf, math.nan, 86401.0])
def test_time_validation(dt):
    with pytest.raises(ValueError):
        get_model("thermal").predict_state([300.0], dt)


@pytest.mark.parametrize("state", [[], [1.0, 2.0], [math.nan], [-1.0]])
def test_state_dimension_finiteness_and_physical_bounds(state):
    with pytest.raises(ValueError):
        get_model("thermal").predict_state(state, 1.0)


def test_trajectory_and_input_resource_validation():
    model = get_model("rc")
    for steps in [-1, 10001, True, 1.5]:
        with pytest.raises(ValueError):
            model.simulate_trajectory([0.0], 1.0, steps)
    with pytest.raises(ValueError):
        model.predict_state([0.0], 1.0, math.inf)
    with pytest.raises(ValueError):
        covariance(1.0, 17)
