# Web evaluation foundation — Draft / HOLD

This is the same main scene and physical gameplay source as the native application, not a separate browser game. The non-threaded dynamic-linking export is the initial candidate. No public selection is permitted on export alone.

## Commands

From a clean committed checkout on Linux:
- python tools/astromecha/package_web.py --output /tmp/astromecha-web --cache /tmp/astromecha-toolchain
- python -m pip install playwright==1.66.0
- python -m playwright install --with-deps chromium firefox
- xvfb-run -a python tools/astromecha/web/qualify.py --site /tmp/astromecha-web/site --output /tmp/astromecha-web/browser

The report must retain the authenticated release archive inventory, non-threaded Rapier digest, exact official export template, full engine and source identity, exported binary custody, and the browser results. A failed build or probe is adverse evidence, not a playable evaluator. The existing native commands and gates remain independent.

Web controls: use M for flight console, H for help, J for diagnostics, P to start/stop performance capture, V to descend. These are alternatives to browser-intercepted Escape/F1/F3/F9/Ctrl. Play initiates loading; click the canvas to request browser pointer lock. Release pointer before selecting download links. The Web controls schema uses its own user://astromecha_controls-web-v3.cfg; same-directory persistence is tested, and schema compatibility must be reviewed before changes. Use Focus game to restore keyboard focus, then M to resume and click the canvas again for pointer capture. No service worker or cross-origin isolation is required by this baseline.

Qualification must include actual Rapier identity, native probe parity, browser keyboard and mouse events, persistent debris, capture downloads, cold/warm startup, focus recovery and live Pages tests. Hosted renderer timings are not owner GPU acceptance. Keep prior builds immutable.

Publication: place the complete qualified site payload under astromecha/builds/<full-commit>/ in the IO repository; never mix files from separate exports. Point astromecha/evaluation/index.html at the chosen immutable build only after qualification and verify the actual public URL. Rollback changes only the landing-page target. Do not change unrelated Pages or service-worker infrastructure. Publication is withheld until a valid candidate is available.

## Development convergence

The donor includes authoritative gameplay revision `964aea589f6b49028a97d10d6415c7fe48e28fdd` (independent aim and view). Mouse moves the aim cursor only; arrows or held G rotate the hull. The browser tests exercise this actual new input behaviour, not the superseded mouse-heading model.

Web audio uses a bounded sample-playback adaptation. The native procedural generator is unchanged. Its machinery, RCS and impact components are generated into finite PCM at startup, then looped or triggered through Web's supported sample playback. Delivered actuator output drives level and pitch; user volume and pause apply. The earlier attempted Web streaming generator filled its buffer once (4095 frames) without advancing, so it is retained as adverse evidence, not selected. The browser gate requires actual sample playback position advancement, plus tool-linked sample activation; audible quality still requires human evaluation.
