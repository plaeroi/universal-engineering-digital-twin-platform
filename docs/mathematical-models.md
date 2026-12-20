# Trusted synthetic mathematical models

Registry implementations are pinned at version 1.0.0. Inputs are constant during each time interval; all transitions are exact up to floating-point matrix exponentiation. No external solver or physical sensor is required.

| Model | State and units | Parameters | Constant input |
|---|---|---|---|
| thermal | temperature, K | ambient=293.15 K; tau=10 s | q, K/s |
| oscillator | position, m; velocity, m/s | mass=1 kg; damping=.2 N s/m; stiffness=4 N/m | force, N |
| rc | capacitor voltage, V | resistance=1000 ohm; capacitance=.001 F | supply voltage, V |

Thermal dynamics are dT/dt=-(T-Ta)/tau+q. For a step h, a=exp(-h/tau), and Tnext=a*T+(1-a)*Ta+tau*(1-a)*q. The ambient term is an affine offset, included by `predict_state`; callers using `matrices` directly must also add `offset(h)`.

For RC, a=exp(-h/(RC)), and Vnext=a*V+(1-a)*Vin. Negative voltages are valid relative potentials.

For the oscillator, A=[[0,1],[-k/m,-c/m]], b=[0,1/m]. The upper blocks of exp(h*[[A,b],[0,0]]) produce F and B. This remains valid for zero stiffness and zero damping; no inverse of A is required. Observation H=[1,0] measures position. The undamped free solution is x(t)=x0*cos(w*t)+v0*sin(w*t)/w, w=sqrt(k/m), with conserved energy (m*v²+k*x²)/2.

All models have one input and one observation. Unknown parameters and models are rejected. Positive parameters have minimum 1e-9; ambient temperature, stiffness and damping may be zero; all parameters have maximum 1e9. Steps must satisfy 0<h<=86400 seconds, trajectories allow 0..10000 steps, states must have exactly the model dimension and finite entries, and negative absolute temperatures are rejected. These are software limits rather than validated engineering operating envelopes. Trajectories include the initial state.

Independent tests use exponential thermal/RC solutions, trigonometric oscillator response and energy, and constant-acceleration free-mass motion.
