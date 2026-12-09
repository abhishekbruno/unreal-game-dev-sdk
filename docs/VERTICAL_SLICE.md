# Disposable vertical slice

Run `python scripts/plan_vertical_slice.py --bridge <trusted-bridge-checkout> --engine <engine-root>` to validate the existing bridge GameSpec and inspect the proposed operations without connecting to Unreal.

The draft arena currently covers geometry, a health component, a collectible, an exit actor, and a HUD proposal. It still needs player controls, an NPC, an interaction loop, and evidence that physics and HUD behavior work in PIE. A saved Blueprint or widget is only one prerequisite.

Once the SDK-owned certification editor is on its loopback listener, `review_vertical_slice.py` exposes three separate operator-reviewed steps: map bootstrap, arena geometry and HUD. Each requires approval in the bridge window. It binds to the disposable SDK project and its named map. The guarded authoring and PIE workflows remain separate from these scene proposals.

If arena geometry was saved during an interrupted proposal, reopen the named map and inspect actor labels before retrying. The `finish-arena` step is for the observed recovery case in which the prior journal stopped before spawning the hazard and the other seven arena labels survived. It requires the hazard label to be absent and proposes the missing hazard plus the saved collectible and door fixtures.
