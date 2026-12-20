# Scientific limitations

UEDTP v0.1.0 demonstrates three small linear synthetic systems. There is no experimental validation, physical sensor integration, industrial certification, CFD, FEA or electromagnetic solver. Exact time transitions do not make an approximate physical model exact.

Parameters and observations are assumed known in their declared units. Model discrepancy, uncertain parameters, correlated noise, non-Gaussian disturbances and unmodeled forcing can bias estimates and make covariance overconfident. Thermal models omit nonlinear radiation and temperature-dependent properties. The oscillator omits contact, friction and nonlinear elasticity. RC models omit parasitics and nonlinear devices.

Only discrete linear Kalman estimation is implemented; nonlinear estimators remain future work. Observation gating detects statistical inconsistency under assumptions and does not identify failures. Forecasts assume the configured constant input and fixed parameters. Covariance forecasts require supplied discrete Q appropriate to the interval. Missing observations increase reliance on these assumptions.

Bounds prevent obvious invalid input and excessive allocations; they are not physically validated operating limits. Floating-point conditioning can fail for extreme parameters. Singular or severely ill-conditioned innovation systems are rejected. Statistical test tolerances and multiple seeds provide bounded synthetic evidence, not universal performance claims. Same-time observation order invariance holds for independent linear measurements without intervening prediction; it does not authorize reordering timestamped history.
