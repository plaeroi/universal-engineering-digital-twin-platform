# Linear Kalman estimation

The implemented estimator assumes a linear observation operator, Gaussian independent zero-mean process and measurement noise, and supplied discrete-time covariances Q and R. Q is covariance accumulated over the chosen interval; it is not a continuous-time spectral density. Callers are responsible for its interval dependence.

Prediction uses x-=F*x (or an explicitly supplied model prediction including input and affine offset), and P-=F*P*Fᵀ+Q. Measurement innovation y=z-H*x-, S=H*P-*Hᵀ+R, and gain K=P-*Hᵀ*S^-1 are computed through linear solves, never an explicit matrix inverse.

The posterior is x+=x-+K*y and the Joseph covariance is P+=(I-KH)*P-*(I-KH)ᵀ+K*R*Kᵀ. Missing measurements (`z=None`) preserve the prediction without substituting zero. Normalized innovation squared is yᵀ*S^-1*y. Values above the configured positive finite threshold (default 9) skip the correction and retain the prediction. For scalar Gaussian innovations, 9 corresponds to a squared three-standard-deviation threshold; multivariate thresholds require an appropriate chi-square quantile. Large innovations can reflect model mismatch and do not prove a sensor defect.

Diagnostics include innovation, innovation covariance, gain, NIS, gating, missing status and numerical warnings. Gain is reported even for a gated measurement as the candidate gain. Matrices and vectors require finite matching dimensions. Covariance must be symmetric and positive semidefinite within scale-relative roundoff tolerance; materially indefinite inputs are rejected. Innovation covariance must be positive definite with condition number <=1e12; condition numbers above 1e8 generate a warning. Singular innovation covariance is rejected rather than pseudoinverted.

Verification includes a hand-calculated scalar update (P=2,Q=1,R=1,z=2 => x+=1.5,P+=.75,NIS=1), Joseph PSD preservation, missing and gated updates, singular/ill-conditioned rejection, and order invariance for independent same-time measurements with no intervening dynamics.

The repeated seeded random-walk fixture uses 12 seeds, 350 steps each, Q=.04 and R=.25; samples after index 50 produce 3588 retained values. Gating is set to 1e9 to avoid selection bias. Measured bias=0.0061032068, innovation mean=-0.0135343228, mean NIS=0.9933265381, mean NEES=0.9457655333 and RMSE=0.2784496858. These results support implementation behavior under these declared synthetic conditions only.
