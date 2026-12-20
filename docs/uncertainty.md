# Uncertainty interpretation

Covariance diagonal entries are variances in squared canonical state units; their square roots are standard deviations. Off-diagonal entries describe correlations and have the product of the corresponding state units. Q and R are covariances, not standard deviations. Scalar covariance input expands to an isotropic diagonal matrix; vector input supplies diagonal variances.

A displayed mean plus or minus 1.96 standard deviations is a marginal approximate 95% Gaussian interval under the model and noise assumptions. It is neither a simultaneous multi-state coverage guarantee nor a bound on physical truth. Gating changes the estimator's sampling behavior and may invalidate nominal calibration claims.

Supported conversions are explicit: Kelvin and Celsius (`C`, `degC`, `°C`), meters, centimeters and millimeters, volts and millivolts, and identity meters per second. Unknown or incompatible units are rejected. Temperature states use Kelvin internally. Standard deviation conversion uses only scale, so a Celsius uncertainty of 2 converts to 2 K; no 273.15 offset is added. For covariance conversion, multiply by the relevant scale squared (or scale products for cross-covariance).

The estimator checks finiteness, shape, symmetry and PSD, and uses Joseph updates. It tolerates only floating-point-level covariance asymmetry or negative eigenvalues; it does not silently repair material indefiniteness. Calibration statistics in `kalman-filter.md` describe synthetic fixtures, not sensor calibration certificates.
