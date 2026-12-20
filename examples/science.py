"""Run with the installed uedtp package: python examples/science.py.

Synthetic systems only; constant inputs, known parameters, independent Gaussian
noise and discrete interval covariance. No physical validation is implied.
"""

import math

import numpy as np
from uedtp.estimation import covariance, kalman_step
from uedtp.models import get_model
from uedtp.units import convert, convert_uncertainty


def main() -> None:
    thermal = get_model("thermal")
    rc = get_model("rc")
    oscillator = get_model("oscillator", {"damping": 0.0})
    thermal_value = thermal.predict_state([310.0], 5.0, 1.0)[0]
    rc_value = rc.predict_state([0.0], 2.0, 5.0)[0]
    oscillator_value = oscillator.predict_state([1.0, 0.0], 0.7)[0]
    assert math.isclose(thermal_value, 303.15 + 6.85 * math.exp(-0.5))
    assert math.isclose(rc_value, 5 * (1 - math.exp(-2)))
    assert math.isclose(oscillator_value, math.cos(1.4))
    print(
        "Analytical thermal / RC / oscillator:",
        thermal_value,
        rc_value,
        oscillator_value,
    )
    print(
        "Units:",
        convert(20.0, "C", "K"),
        "K; uncertainty",
        convert_uncertainty(2.0, "C", "K"),
        "K",
    )
    rng = np.random.default_rng(42)
    truth, estimate, p = [310.0], [308.0], [[1.0]]
    for step in range(8):
        truth = thermal.predict_state(truth, 1.0).tolist()
        f, _, h = thermal.matrices(1.0)
        z = (
            None
            if step == 3
            else [truth[0] + rng.normal(0, 0.3) + (20 if step == 5 else 0)]
        )
        result = kalman_step(
            estimate,
            p,
            f,
            0.01,
            h,
            z,
            0.09,
            predicted_state=thermal.predict_state(estimate, 1.0),
        )
        estimate, p = result["state"], result["covariance"]
        print("Synthetic update", step, result)
    print(
        "Constant-input forecast:",
        [x.tolist() for x in thermal.simulate_trajectory(estimate, 1.0, 5)],
    )
    try:
        covariance([[-1.0]], 1)
    except ValueError as error:
        print("Expected invalid covariance rejection:", error)


if __name__ == "__main__":
    main()
