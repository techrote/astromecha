# Native contact-phase and actuator-work evidence

Clean source `9c9f2b3001d4a975a7dfca52fa71cf799b42ed4e`, tree `362def475fe4533097c71510e71a890f09f3be61`: **77/77 articulation checks** and **20/20 immediate native torque checks** passed.

## First contact survives downsampled observation

Arm snapshots retain the first native manifold and the first contact with impulse magnitude above 0.000001 N·s for the arm generation. Each receipt preserves every qualifying point from that observed physics tick, its real native post-solver velocity, and the preceding material-point estimate. The estimate uses both bodies' native translation and rotation from exactly one fixed tick earlier; missing history or a changed material generation makes it unavailable. It is not an exact time-of-impact reconstruction.

| Initial hull speed | First native antecedent | First force-bearing antecedent | First force-bearing post-solver |
|---:|---:|---:|---:|
| 0.250000 m/s | 0.250031 m/s | 0.249986 m/s | 0.000000 m/s |
| 0.500000 m/s | 0.499984 m/s | 0.499976 m/s | 0.000000 m/s |
| 1.000000 m/s | 1.000005 m/s | 1.000005 m/s | 0.727618 m/s |
| 2.000000 m/s | 2.000009 m/s | 2.000009 m/s | 0.108190 m/s |

All entries are the maximum normal closing speed among the relevant first-tick contact rows. A low post-solver value cannot establish a gentle approach: the solve has already changed the velocity. Native manifolds may begin with zero-impulse predictive points, which are not evidence of momentum absorption. Both first receipts are retained so those phases remain distinguishable.

The world-rotated, spinning target witness measured **0.119652 m/s** target contact-point motion and **0.000005791 m/s** error against its known angular-velocity cross radius. Its initial hull speed was 0.25 m/s, while the material-point relative normal approach was 0.342962 m/s. This confirms that target rotation is included and hull speed is not used as a substitute.

The earlier landing disposition is unchanged: only the 0.25 m/s unassisted face fixture avoided eventual hull contact. The 0.5, 1 and 2 m/s cases remain retained adverse landing results.

## Immediate native actuator work

The pinned wrapper applies `torque × last fixed timestep` as an immediate native impulse. The old deferred counter did not close that transaction until a later callback, allowing subsequent joint/contact effects into its work estimate. The same torque witness first retained this failure, then replayed with only work accounting corrected. The force law, torque caps and physical integration remained unchanged.

| Torque axis | Native kinetic-energy change | Corrected measured work | Absolute error |
|---|---:|---:|---:|
| X | -1.767745495 J | -1.767745972 J | 0.000000477 J |
| Y | 6.437770367 J | 6.437769572 J | 0.000000795 J |
| Z | 1.764476776 J | 1.764478048 J | 0.000001272 J |

Maximum internal angular-pair residual was **0.000009643 kg·m²/s**; all three pure-torque linear residuals were zero. Native `body_get_kinetic_energy` supplies the independent energy observation. This isolates actuator delivery; later contact and ideal joint solving may dissipate or redistribute energy and are outside this transaction.

A preliminary harness also mixed the latest native velocity with the preceding scene-node rotation during a process-frame observation, creating false angular residuals of 0.087–0.324 kg·m²/s. Measuring the transaction at the synchronized physics-frame boundary removed those six failed impulse/momentum assertions before the work correction. Both that harness trace and the subsequent three work-counter failures are retained with explicit development identities.

The complete assembly snapshot now reads pose and velocity through the native body-state interface and derives COM/inertia from that same snapshot. The retained free-articulation angular residual remains approximately 3.660 kg·m²/s; this observation correction does not erase broader native contact limitations or qualify owner gameplay acceptance.

See `contact-work-evidence-register.json` for exact source, engine/native hashes, artifact hashes, full metrics and scope. The compressed reports retain all original samples, first contact receipts and adverse assertions.
