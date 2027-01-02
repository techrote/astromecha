# Experimental side boosts

In ESDF, enable **Experimental side / vertical boosts** in Flight Console →
Control and Assistance. By default they are off. Use `--side-boosts` as a Godot
user argument (after `--`) to enable them for one launch without saving.
Hold exactly one direction and tap **B**: **S** port, **F** starboard,
**Space** up or **Z** down. Release the direction after the tap if you want
only the boost, not continuing ordinary RCS thrust. Boost directions always
follow the hull, even if ordinary translation is set to the camera frame.

A pair of dedicated jets fires for at most **0.40 s** with a **2 s** cooldown
measured from ignition. It delivers about **1.2 m/s** of extra sideways speed
on an uncoupled hull of the nominal mass, not a speed cap or a velocity
assignment. In the 14 t comparison loadout the pair produces 42 kN combined.
Ordinary continuous RCS strengths and main engine controls are unchanged.

The opted-in mouse-flight panel also has four Boost buttons; click **Arm**
first. This is manual-only in the first prototype. Precision, retrograde
alignment, a live grip, a paused/unfocused flight and active automation
suppress boost controls. A safety cut cancels an active discharge rather
than resuming it automatically. Boost only has a HUD notice and numeric force
and cooldown telemetry; there is no extra exhaust effect or fuel simulation.
