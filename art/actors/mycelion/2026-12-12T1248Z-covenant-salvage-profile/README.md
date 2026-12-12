# MC-9 Covenant · salvage-profile refinement

Visual draft against the [original corrective body](https://github.com/techrote/astromecha/commit/5c0d5ac0419b6bfdafd1dbd64b285f25407c1ef4), Blender blob `23157a2f2ee71006fe12265d293e0680dbf33aee`. The revised figure stays legless: trim teal shoulder plate thickness in silhouette, keep the two masses asymmetrical, and carry the industrial weight forward into one articulated salvage head instead of broadening the centre.

Shoulder lateral vertex spans 1.662→1.346 m and 1.662→1.429 m, vertical spans 0.794→0.619 m on both. The rail profile lengthens 28% along the forward axis at an unchanged shoulder-side anchor and gains 14 children belonging to its existing ExchangePod root: closed ceramic jackets, ferrules and separated amber service details. All 336 pre-existing actor world matrices and parent names match exactly at five chosen frames; all 18 actions retained. A discrete Blender triangle-intersection probe found zero external ExchangePod-to-actor surface pairs at each of the five neutral/operating frames, before and after. This is not a swept detach, self-contact, containment, GLB material, or gameplay test. Close export and verify the revised silhouette in moving gameplay cameras before promoting.

[Editable Blender](covenant-profile.blend), SHA-256 `01c35667dcb77dabcbf9f821394414128c3e8c2ddd2ec7c2142cf5bac41de487` · [hero](profile-hero.png) · [front](profile-front.png) · [side](profile-side.png) · [profile receipt](profile-receipt.json). To reproduce, use Blender 4.3.2 plus the pinned donor's `common.py`; [reprofile](reprofile.py) and [clearance harness](clearance.py). [Control](clearance-control.json) · [candidate](clearance-reprofile.json).

- `covenant-profile.blend`: `f5824e430117f71972570888ab98d28ddfdb3de3`
- `reprofile.py`: `66dbea45aae8d546c87d5b31c006c3080a853835`
- `profile-receipt.json`: `ee72620f08eb3397e5d67b13dbfe80e25442912c`
- `profile-front.png`: `37e6fb253afcda2ee87653ab08e7eec5a22c79e5`
- `profile-side.png`: `b6c26875845a3bd375c59bf87ea7282b969001ab`
- `profile-hero.png`: `da7788e6bf13a7a152012210fa6d0c22ace4ab97`
- `clearance.py`: `d4229cfe70c08c1fb4c845ae1ad88f2ca40f831f`
- `clearance-control.json`: `4d48e567ab943abb8ba095dda2e01e062c61d33d`
- `clearance-reprofile.json`: `4d48e567ab943abb8ba095dda2e01e062c61d33d`
