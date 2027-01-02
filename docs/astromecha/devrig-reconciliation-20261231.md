# DevRig source reconciliation — 2026-12-31

Disposition: **draft/HOLD**. No mainline merge, live deployment, owner playability, or new full package claim.

## Source and ancestry

- Historical main `bffbec9367ed7c1b5cc8e444d320a2b7406580be`.
- Current #11 `419e44b84f2192624d781379497e547b0d0e907a` and #13 `8e6d63919a6fc85dc9ec99709e54b61252c729a3` are both actual ancestors of the cumulative local merge `40dab4d` and latest prototype. #12 `b1cd081` is an ancestor of #13.
- `98fe75717dcc98f6cac8a8abcc36cf5f0930412f` aligns the port arm before grip qualification (test-only); it follows the existing local integration of both donor branches. `3c692fd` native game traversal, `7aed9ff` mouse panel and optional held-game-key access, `5cdf669` HUD clearance, `976aa4e` single-obstruction wrapping, `d17ce1f` one explicitly armed fictional fragment timing, `7949739bcfd82cdef6fe11ab9f0f986ad972eb21` optional visual guide. These six successive game commits were local-only; preserve the original ordered history rather than flatten, merge the donors twice or replay each abandoned delivery.
- Original final source tree `fb99c19be2b69f32c93df1b36861e003ee4cba74`; 19 files / +1,937 −27 relative to `98fe757`. All exact original branch tips were clean. Both donor PR heads were independently confirmed on GitHub immediately before reconciliation.

## Review

The tether attaches to a real material cell and generation, uses actual paired native forces, caps tension and checks routed spans; slack does not transmit force. Loss of anchor or wrap generation releases the line. The bounded routing model owns a single obstruction body, not an arbitrary multi-body rope. Ordinary controls remain available; optional in-game hold mode is off by default and tests check focus, pause, Cut and second-tap handling. Mouse-panel intents are scoped to current game state. The guide renders only; it does not alter the reticle or enable an action. No claims of general targeting, free-form rope collision, multiplayer, or external input support.

Compared the standalone preliminary QA files: panel is the same test adapted to ordinary app entry; same-asteroid script is exact after newline normalization; final wrap adds an optional visible inspection; final timing retains the front/behind, mutation, Cut and expiry checks, and adds mounted arc, guide and native recoil evidence. No reason to duplicate the earlier scripts or intermediate delivery directories. Independent #13 scratch diagnostics and old export scripts are not production changes; their reproducible final behavior is retained in the cumulative tests or prior source/receipts. The latest ad hoc Windows package script is superseded for subsequent builds by the existing canonical packager plus these new release gates. Exclude the Blender craft, private profiles, raw logs, native DLLs, generated executables, ZIPs and duplicate bundles.

The substantive integration defect was that the six focused source checks and four extracted-product checks were absent from the normal qualification and packaging pipeline. This reconciliation registers them, requires native Rapier backend evidence on source tests, strictly validates complete successful extracted receipts with minimum 11/18/9/17 checks, and preserves all pre-existing gates. The original game logic is otherwise unchanged. The final branch must remain a draft for independent CI and owner play.

## Evidence

Historical 21 December exact `7949739` Windows preview: Godot 4.7.2 stable, Rapier 0.36.1, existing local provenance identifies the exact clean source/tree, 562 tracked source files and extracted product PASS. Existing 215 checks: fragment 17, wrap 9, panel 18, tether 11, cumulative 36, ordinary 26, arms 23, recoil 66, debris stress 9, plus import/export. Original ZIP SHA-256 `bf929916c6d46a153c4e309f939edffdde1b772079cf5369ef077d6e652cc0ff`; PCK `b824360b214fe0e3659a91e135d0e5f488a4f16228298cd46c8d465bfaffab3` (space removed); native DLL `3285559bedaed8932e4b8f8df3f317a9fae467a35d4b06a600c2bf0d95c83ffd`. No raw profile or build uploaded.

31 December fresh DevRig isolated headless exact product: 55/55 across the four new ordinary application checks, all exit 0. Reconciled source candidate staged independently with authenticated existing Godot/Rapier runtime, import succeeded; 84/84: tether 11, mouse panel 18, wrapping 9, fragment 17, held-game-key 15, visual guide 14; backend `RapierPhysicsServer3D` in all six receipts, exit 0. Canonical extracted-receipt predicate checked four successful receipts and 24 missing/incomplete/contradictory negatives; all passed. Not a new full package rebuild; integrated browser and actual foreground control/visual feel remain unqualified. CI should run only relevant workflows and report actual results.
