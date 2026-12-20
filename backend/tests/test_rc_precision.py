import math

from uedtp.models import get_model


def test_rc_step_preserves_small_nonzero_voltage() -> None:
    model = get_model("rc", {"resistance": 1e9, "capacitance": 1e9})
    voltage = model.predict_state([0.0], dt=1.0, input_value=5.0)[0]
    # At dt/RC = 1e-18 the quadratic correction is below double precision.
    assert math.isclose(voltage, 5e-18, rel_tol=1e-14, abs_tol=0.0)


def test_thermal_step_preserves_small_ambient_response() -> None:
    model = get_model("thermal", {"ambient": 300.0, "tau": 1e9})
    temperature = model.predict_state([0.0], dt=1e-9)[0]
    assert math.isclose(temperature, 3e-16, rel_tol=1e-14, abs_tol=0.0)
