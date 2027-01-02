# Traversal tether prototype

Use the normal mouse reticle on a nearby asteroid. Tap comma to attach or release; hold period to reel in, slash to pay out. The initial tether is slightly slack. Give the ship a sideways drift with your regular thrusters, reel as the rope takes load, then release while moving to transfer to the next visible rock. A teal line is not pulling; amber and the HUD load indicate actual tension. The arm remains the tool to use for close-in bracing and salvage. Release the tether before bracing with the arm.

This is a game movement prototype, with no damage. The ordinary camera ray nominates a target; a separate clear fairlead ray must hit that same real asteroid. The exact material cell is retained in the target's material frame. Removing the anchor or rebuilding the target's material generation releases the line instead of reattaching it elsewhere. The capped, damped winch applies paired native forces; slack does not pull, reeling slows under load, and release adds no impulse. A real obstruction can bend the tether around one asteroid at a time, either the target itself or another moving rock. Clear straight lines keep their original behavior. This is discrete no-friction routing, not a freely colliding rope simulation. Existing flight controls and routines are unchanged. The tether cannot be operated during a scripted routine, pause or camera freelook.

## Mouse panel and keyboard accessibility

In Mouse Flight, **Arm**, click an exposed rock in the scene, then **Lock aim** and **Hook**. The camera ray is nominated only: current native material and an unobstructed fairlead ray must still match. **Reel** and **Pay out** each use the selected Pulse duration; **Drop** releases. **CUT / SAFE** cancels pending operations and disarms the controls, but does not pop a physically attached tether. Use Drop deliberately. Focus loss, pause and changing pilots discard stored aim and winch input.

Flight Console → **Tap to latch held flight / tether inputs (keyboard)** is optional and off by default. Tap once to hold, tap again to release. It covers ESDF translation and attitude, throttle increase/decrease (Shift already toggles the engine), legacy translation/attitude and sustained main thrust, and both tether winch directions. It does not latch fire, hook/release, retrograde/braking, boost, camera orbit, arm controls, controller axes or shortcuts. Existing aim alignment keeps its own hold/toggle setting. Cut, pausing, focus loss, mode handoff and disabling the option clear held requests.

## Rope wrapping

The amber or teal rope shows the same path used for length and pull. An obstruction can hold up to eight buffered guides, based on real collision surface samples and rechecked span by span. The winch pays out or reels the total length. A bent span transfers its load to the asteroid owning its guides; our native tests check the craft moves toward the first bend, not through the rock. The rope straightens again when the direct line stays clear. Cutting an anchor or its current wrap asteroid discards stale state; a path that cannot be routed under budget temporarily goes force-free and is released rather than pulling through material. This prototype does not stack guide ownership across multiple separate asteroid bodies.

Use ordinary startup and the usual controls. For the isolated observation only: `ASTROMECHA.console.exe -- --astromecha-harpoon-wrap-smoke --harpoon-wrap-hold-view` pauses once on a verified loaded bend for 14 seconds, then concludes the fixture. Do not add the hold-view option to normal play. Headless verification skips the hold.

## One-shot timing

In Mouse Flight, **Arm**, hook a **detached chunk**, and click the empty location where you expect it to cross the reticle. Click **Time 1 shot**. Leave the aim there. The tool waits up to eight seconds for the exact chunk to cross both the normal camera ray and the actual mounted tool ray on the same live material. It respects normal range, arc and cooldown; it never steers and never fires at a replacement body or through another object. Another body before or behind the chunk in the firing line cancels this assist.

You can deliberately **Drop** the chunk after arming; the same target then has at most 2.5 seconds to cross. Aim movement, Cut, console/focus loss, another tether or a change to the chunk clears the request. **Cancel** disarms without firing. Ordinary **FIRE** still works separately and cancels any pending timed shot.

**Ghost lead** is a separate, off-by-default visual hint. It draws the projected movement over the next 0.35 seconds of the currently hooked detached chunk, then hides if the sample becomes unreliable or the chunk goes out of view. It does not move the reticle, pilot the ship, arm a shot or change when the normal tool can fire. Use it to pick a spot, then park the reticle there.
