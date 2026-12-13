# Grip recoil, material lifecycle, and immediate work audit

Status: experimental / Draft / HOLD. These are additional specialist native-development measurements. Final source-matched Linux, Windows, Web, and browser-input receipts remain separate. Numerical mechanics and a native intent adapter do not establish satisfactory player feel or ordinary browser input.

## Why this follow-up was needed

The first recorded anchored-recoil browser attempt did not fire: its shot count stayed at zero. The port-side arm's contact target was outside the starboard-mounted excavation tool's retained 35-degree gimbal. The physical grip remained attached. A legitimate recoil experiment must first aim at material the actual mounted tool can reach; widening its gimbal or directing a target impulse independently of its ray would test a different product.

The new native application probe establishes contact and grips through the existing application, then aims through the normal mouse-delta adapter at visible material in front of the actual tool mount. It requires both an unrestricted tool aim and a current physical ray hit on a field body before requesting a shot. The native headless display cannot qualify pointer capture: the harness queues the ordinary fixed-step fire intent with `rig.request_fire()`. The report explicitly declares that adapter. Trusted LMB and camera-pointer behaviour are separate browser predicates owned by the gameplay campaign.

A retained preliminary headless test attempted synthetic LMB and fired no shots. Its eight failed shot assertions are retained as evidence of the harness limitation. It is not described as a physical recoil failure or a successful input test.

## Actual mounted shots and retained material support

`tests/astromecha/arms/recoil_test.gd` loads the actual application scene and runs `recoil_probe.gd`. It enters the explicit arm course, establishes physical contact, acquires a grip, and holds with main propulsion disengaged before firing. The application uses the authored 14-tonne assembly, current native arm joints, the actual mounted tool, and the real fracture field.

Eight low-impulse chip shots hit actual material. Five caused physical detachment. Subsequent rays sometimes hit previously detached chunks; those remain genuine material bodies, and the closed momentum ledger includes every fragment. The original grip's supporting cell 12 survived the unrelated removal of cells 8 and 9. The target's geometry generation, centre of mass, and principal inertia frame changed, while the attachment continued to use its authored material-frame anchor.

| Measured mounted-shot observation | Development result |
| --- | ---: |
| Actual mounted shots | 8 |
| Shot transactions causing detachment | 5 |
| Largest closed linear residual after subtracting recorded external impulse | 0.00585 N·s |
| Largest closed world angular residual after subtracting recorded external angular impulse | 0.0697 N·m·s |
| Grip after unrelated original-body excavation | Still valid |

The tool applies recoil to the ship at its actual mount and the corresponding material impulse at the real ray hit. Collinear shot/recoil impulses cancel for a valid closed hit. If the shot misses, the shooter impulse remains an explicitly external contribution to the tracked material system. Internal fracture separation energy may raise kinetic energy while its paired impulses preserve total linear and angular momentum. The probe does not require mechanical energy conservation across that powered destruction event.

## Destruction of the exact supporting cell

After the eight mounted shots, a separate scientific fixture deliberately destroys the grip's supporting cell. This fixture is plainly recorded as a direct material-lifecycle transaction, not ordinary player input or a mounted shot. It resolves the current exact support shape, supplies twice its fracture-threshold damage energy with a 0.1 m damage radius, and supplies zero external momentum. It calls the same actual field destruction authority used by the tool.

The supporting cell detached as a real new fragment. The grip reported `support_removed`. The ordinary grip-step entry then retired its force authority before delivering another wrench, cleared its body identity and cell reference, and remained released without duplicate acquisition. Native velocities were sampled immediately before and after this retirement, with no intervening solver step: every tracked body's linear and angular velocity change was exactly zero.

The support-fracture transaction's closed linear residual was 0.00340 N·s and angular residual was 0.0374 N·m·s. Those values include all material custodians. No material was removed from the ledger to obtain a pass. The complete mounted-shot/support-removal suite passed all 64 checks.

The test intentionally does not migrate the grip onto the new fragment. Conservative retirement is the current qualified lifecycle. Later fracture-attachment migration must explicitly prove that the new material custodian owns the same supporting geometry and must receive its own release/momentum tests.

## Immediate native wrench and work boundary

Source inspection of the pinned Rapier backend established two relevant API details. Its `apply_force` implementation calls `body_apply_impulse_at_point(force * last_delta, position)` immediately. Its wrapper interprets the supplied point offset relative to the rigid-body origin, then adds that body's world translation. The grip's offsets `common_point - body.global_position` therefore target the same world point on both bodies, including when the asteroid's authored material frame differs from its principal frame.

The earlier work counter sampled the final native velocity on the next physics tick. That included later joint, motor, and contact impulses. It could incorrectly assign some of those other mechanisms' work to the grip. Commit `14fe492` closes the work transaction immediately after delivering its equal/opposite native impulse pair. This changes telemetry, not the physical force law, capacities, body states, solver settings, or collision relationships.

For each real impulse pair, work is measured using the original force lever arms and the mean of the native generalized velocities just before and just after delivery. The new test compares that work against the actual kinetic-energy change of the same two bodies before any later integration. Collision remains enabled throughout; only the test controls the once-per-tick call to `grip.step()` so the transaction can be observed separately.

| Actual target mass | Maximum immediate linear residual | Maximum immediate angular residual | Maximum work-versus-kinetic-change residual |
| --- | ---: | ---: | ---: |
| 180 kg | 0 N·s | 0.00347 N·m·s | 0.000494 J |
| 5,200 kg | 0.0000153 N·s | 0.00280 N·m·s | 0.00000398 J |
| 400,000 kg | 0.0000153 N·s | 0.00300 N·m·s | 0.0000194 J |

All transactions used the real 180 kg standalone spherical-pad fixture and an asymmetric two-cell material target. The total absolute delivered work in each 40-step case was approximately 59.9, 114.2, and 115.8 J respectively, so the small residuals are not the result of a motionless zero-force test.

The old core failed the three new work predicates, with largest errors between 4.70 and 6.31 J. The corrected core passed the full 285-check suite without changing an earlier physical predicate. Both reports are retained. Immediate angular residuals are small but nonzero. They isolate the grip's actual delivered wrench from later solver/contact integration and provide no evidence of an unbalanced grip couple of the size seen in the long complete-mechanism runs. The larger accumulated native angular residuals remain documented; this audit does not erase them or claim exact native angular conservation.

## Source and evidence boundaries

The application audit stage began with integrated commit `754f4624cd2a07d60850de74a8dbe832909de2a6`, then received the grip work correction from `14fe492` and the new recoil harness from `1b8f0fd`. This explicitly identified development composition is not a final exported product receipt. The standalone corrected work replay uses the grip and test files from `14fe492`; its adverse replay uses the earlier grip core from `fb6a0e7` with the same new tests.

`grip-recoil-work-evidence.json` records the source composition, individual source hashes, archive hashes, metrics, and limitations. Compressed raw reports retain high-rate body states, identities, forces, field receipts, fragments, and failures. Final integration should rerun both suites from its exact clean source tree using the repository's authenticated staging and qualification runner.
