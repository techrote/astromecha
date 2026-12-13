# Cumulative flight and articulation integration 001

Experimental / Draft / HOLD. This branch joins the latest independently developed ESDF propulsion and articulated-contact histories. No ASTROMECHA mainline merge is authorised. Publication and IO selection require applicable exact-source qualification followed by actual live verification.

## Authenticated intake

Live PR metadata and public Git objects were checked at mission intake on 13 December 2026. The common ancestor is the owner-evaluated camera/rendering application `2b698b85bc4d63eb1a9f31c830ed7fe1a656a4b5`, tree `2c3c46ae9bf0a44eb023144e88c755d208529244`.

| Donor | Exact head | Tree | Qualification retained |
| --- | --- | --- | --- |
| ESDF PR #10 | `36c45cf8c5096419a847e8ad2a7cd6909b676226` | `b1554e7f9e859de746b8490ae4bc27a03cf0f0ad` | Native run `49059383621` passed Windows/Linux at `5301fcd6856866bf6803ff8c7e3e237ef520de6c`; Web `49059383641` retains five successful and two failed specialist scenarios. |
| Articulation PR #9 | `84938c5e2ca44097db875e91146876d1a978cc52` | `bcda636bb171b9ecfa947b098c73b23d05c00b81` | Native `49062009850` passed Windows/Linux; Web `49062009803` retains seven successful and one failed arm scenario. |

Published initial integration `9000b4032e74a783d0200323fe279711f50ac9bb` has both donor heads as its ordered parents. Its tree is `a88e567e241fa42d5f603bff7612013bd825d560`. Locally authored precursor `c77139220f39870c9e45ba552c952c30401e4dac` has the same tree; publication used the authenticated GitHub Git-object API. Later candidates are descendants of the published integration and retain this donor ancestry.

Exactly three actual specialists were assigned independent branches: `specialist/cumulative-propulsion-001`, `specialist/cumulative-articulation-001`, and `specialist/cumulative-qualification-001`. The parent reviewed and integrated their corrections. Local specialist commit identities and published source identities are distinguished in commit messages and qualification records.

## Source conflict resolutions

| File | Resolution and preserved behaviour |
| --- | --- |
| `.github/workflows/astromecha-evaluator.yml` | Union both donor branch triggers and add cumulative integration. Preserve Windows/Linux packaging and exact-source concurrency. |
| `.github/workflows/astromecha-web.yml` | Union both donor suites; preserve ref-and-SHA concurrency with no cancellation. Enable applicable camera, arm and ESDF predicates on the cumulative branch and run independent jobs after export. |
| `scenes/astromecha/web_observer.gd` | Retain both propulsion/target-relative observations and mechanical arm/course/assembly observations. The observer remains read-only. |
| `tools/astromecha/qualify.py` | Retain all ESDF and articulation suites. Combine explicit historical/current control selection with arm evidence report arguments. Preserve each minimum check population. |

Automatic merges in the rigid body, player rig, HUD, high-rate observer and browser pilot were reviewed. Review corrected the ESDF help rows being drawn over diagnostics and restored proper controls to the help panel. The old provisional arm course forced Manual; cumulative ESDF now preserves Acro until the player explicitly changes mode. Historical regressions explicitly select their original control preset.

## Physical authority

The industrial ESDF spacecraft carries one real port arm in the ordinary asteroid field. The arm reserves 1,200 kg from the existing 14,000 kg assembly, using the donor's real bodies, constraints, collision and bounded actuators. An explicit arm-free field comparison remains available in the flight console.

ESDF retains deliberate Shift engagement, E/D setpoint adjustment, finite main-engine spool, inertial translation, physical retrograde turning/braking and independent mouse aiming/camera. While a physical grip is active, passive translation/rate assistance and automatic alignment yield to the mechanical constraint. Explicit manual RCS remains available. Main engagement is visibly inhibited and an existing burn is cut through its normal spool dynamics. Releasing a grip does not re-engage the engine; a fresh Shift action is required.

Laboratory entry is an explicit reset of initial conditions. After the cumulative operating sequence begins, the same physical generation must persist through travel, contact, mechanical locomotion, release, reacquisition, excavation and final free coast. The pilot uses ordinary keyboard/mouse and visible console actions; observations do not provide game-control authority.

## Retained adverse evidence and corrective experiments

The original assistance-mode `D reduces setpoint` failure is retained at Web run `49059383641`, artifact `16652749781`. The succeeding preflight repeated that scenario successfully, which does not erase the failure. New receipts identify fresh presses, held physics ticks and integrated held time; current browser trials verify their exact setpoint arithmetic and the original directional predicates. The original raw stream was subsequently authenticated: its saved diagnostic state already had a passing 0.5641667 setpoint, while the separate predicate read had sampled an earlier state. The corrected observer pairs predicate and diagnostic state atomically and waits for admitted key release; the original bounds remain unchanged. See the retained [throttle reconstruction](../cumulative-flight-articulation-001/PROPULSION-RECONCILIATION.md).

The original station-keeping failure is retained in artifact `16652749932` and `historical-esdf-stationkeeping.json`. Its inward burn began at about 195.307 m range with 2.219 m/s outward radial motion and a 114.23-degree hull-to-target angle. After 360 ticks, physical lateral thrust changed velocity but separation was still increasing at about 0.483 m/s. The new pilot plans finite angular stopping, establishes a transverse attitude within five degrees, applies a measured radial burn budget, proves reversal and actual separation decrease, then arrests the subsequent inward approach. No reverse propulsion or universal braking was added.

The original articulation transit failure is retained in Web `49062009803`, artifact `16654297954`. Its approach retained cross-track drift and made only one short forward-trim pulse while the arm moved away from the target; `no_contact` persisted over 6,335 observed active ticks. The cumulative approach keeps the arm stowed through main travel and retrograde braking, deliberately restores an operating attitude, then uses measured material-relative lateral/vertical trim, low main thrust and finite reach. Contact-speed, force-bearing contact and real grip predicates remain strict.

Four unpublished commits found in the previous local articulation workspace (`f2dd757`, `ab5689f`, `2dc8f4c`, `833d8fb`) were preserved as historical development evidence. Their presence was not mistaken for published donor qualification.

## Qualification and delivery

The initial merged local preflight passed all 23 applicable native suites at local source `b9ad676a239184a982e79ccb037a8c8898ac74e2`. Published preflight `9000b4032e74a783d0200323fe279711f50ac9bb` passed both native product jobs in run `49065501580`; its separate Web run is `49065501547`. These are precursor evidence, not qualification of later corrected product bytes.

The final candidate must independently retain Windows/Linux native qualification, extracted portable evaluator qualification, authenticated Web export, Firefox/Chromium gameplay, representative Standard rendering, strict continuous-render comparisons, synchronized footage and complete mechanical telemetry. Mixed console/focus gameplay timing is reported separately from strict unpaused performance predicates. Hosted software rendering is not owner-hardware performance or subjective owner acceptance.

See [owner controls](../cumulative-flight-articulation-001/OWNER-GUIDE.md) and `continuation.json` for the selected application, outstanding failures, artifacts and delivery state. The mission started 04:08 UTC on 13 December 2026 and has a hard stop at 07:08 UTC.

## Cumulative corrective review

Candidate `cc54262181d563df19379a0f3b75a3ba65243166` passed all seven propulsion browser scenarios and all eight articulation cases, including the ESDF transit replacement. Its three continuous cumulative sessions exposed larger transverse approach residuals: a contact-point normal-speed check alone did not make an excessive whole-hull approach acceptable. The pilot now releases ordinary lateral/vertical keys after observed command admission, before synchronous telemetry logging, and plans a smaller transverse velocity. The original 0.25 m/s hull approach bound, native material-point antecedent gate and eight-second push-reversal predicate remain intact.

The early second-contact experiment used finite Acro stabilization and Q reorientation after the separately qualified Manual coast. Retained recordings showed that the resulting oblique line of sight did not recover the actual working geometry. The current return sequence physically stows and clears, uses ordinary finite attitude inputs to face the material normal, and deliberately selects Precision to recover and arrest transverse motion before the inward approach. The high-rate record must retain every native tick through reacquisition. Actual near-surface geometry is used for independent tool aiming; the physical tool arc is unchanged. See [staged return evidence](../cumulative-flight-articulation-001/STAGED-REACQUISITION.md).

The control review corrected persisted assistance flags disagreeing with the Acro mode label, an asynchronous intentional console-unlock race, and fresh arm reach/acquire requests bypassing flight focus admission. Actual blur, hidden-page and unexpected pointer loss still cut and disarm propulsion. Fresh explicit arm release remains available; blocked acquire/reach intent cannot replay after rearming.

Preceding application `6399d636a0711d820731678c42fa88a110269588`, tree `6ff23ebaa672a5827292ba885f9f861a91c11818`, passed native Windows and Linux in run `49068102013`: 25 source suites / 1,492 assertions and 158 actual extracted-release assertions on each platform. The latter include the shared 34-check cumulative physical loop. All 426 source files were reconciled to the canonical Git tree; 411 are byte-identical between platforms and 15 differ only by authenticated LF-to-CRLF checkout normalization. [Native evidence](../cumulative-flight-articulation-001/native-6399.json) records both platform hashes and evaluator ZIP digests.

The preceding `8aadd15` Windows extracted cumulative process timed out without emitting a failed predicate or a result marker. Its cause remains unproven and its adverse evidence remains retained. The successful current-source extracted Windows/Linux runs do not relabel that prior result.

Current application `66d846aaf5e0f1c6cfada8bd97b9a7744b452ad1`, tree `70ee3df14a852c760a7836a8d82d4140be400ff3`, passed native Windows and Linux in run `49070744408`: 26 source suites / 1,503 assertions plus 158 actual extracted-release assertions on each platform. Its added camera regression reproduces obstruction by a real own-arm link, excludes only that craft's own assembly, and confirms independent obstacles and previous craft generations remain blockers. Actual continuous footage motivated this presentation correction; physical collisions and force authority are unchanged. All 433 source files were reconciled: 418 byte-identical across platforms, 15 exact LF-to-CRLF normalizations, no unexplained differences. [Current native evidence](../cumulative-flight-articulation-001/native-66d.json) and [camera refinement](../cumulative-flight-articulation-001/camera-assembly-refinement.md) retain the measurements.

Web run `49070744243` is the current-source qualification campaign. The export's complete 367-file payload and runtime provenance have been authenticated; [export custody](../cumulative-flight-articulation-001/web-export-66d846.json) remains explicitly distinct from browser admission. Native success does not admit an unqualified Web payload. IO tooling preparation stages the unchanged qualified export into a separate immutable route, verifies actual deployed runtime hashes and explicit ESDF/Acro/one-arm startup defaults, and changes the selector only after applicable qualification and live verification.

The experimental ideal-braking advisory still uses residual hull mass for its ideal burn-distance component. Its disclosed one-arm error and conservative spool-cutoff distinction are recorded in [advisory limits](../cumulative-flight-articulation-001/ADVISORY-LIMITS.md); physical mass and force integration use the actual complete assembly.
