# Contact punch prototype

In the ordinary industrial field, press **U** to operate the arm, place the pad
just in front of material, then tap **;**. The arm attempts a short thrust with
its existing finite joint motors. The arm HUD reports APPROACH, LOADED and
RECOVERY; its rack number is additional **requested** stroke, not measured pad
displacement. Use **[ / ]** to cancel the punch and resume ordinary movement,
or **O** to acquire/release a grip separately. Existing contact courses keep
their old behaviour unless launched with `--contact-rack`.

At the first force-bearing forward pad contact, the prototype holds the
initial punch line and converts new hull twist about the impact moment axis
into additional extension through a bidirectional clutch. An oblique face
reduces travel and a skimming, separating, wrong-generation or missed contact
cannot continue the rack. Grip, stow, focus loss, arm switch, active flight routine and structural
fault cancel it. A 0.22 s contact window and a 0.48 m travel stop bound the
request; all actual movement still comes from finite native joint motors and
contact reactions. The model does not erase existing rotation, award a free
centre-of-mass kick on a whiff, or claim to conserve motor energy. It does
not add a separate damage pulse or enemy-specific logic.

## Evidence on the pinned runtime

The two focused suites run with Godot 4.7.2 / Rapier3D 0.36.1:
`tests/astromecha/arms/contact_rack_test.gd` and
`tests/astromecha/arms/contact_rack_native_test.gd`. The analytical fixture
got 0.420 m requested stroke on a square hit and 0.075 m at 65° for the
same synthetic angular rate. The native floating-face fixture got 0.004 m at
1.1 m/s and 0.031 m at 6.8 m/s, with zero on a free swing. That is evidence
of engagement, not proof of a useful redirect or player-ready punch.
