"""Smoke test against a RUNNING Blender bridge.

Verifies the whole path end to end: ping, scene info, create a temporary cube,
inspect it, transform it, render it, then delete it.

Everything it creates is prefixed with SMOKETEST_ and removed at the end. It
never touches objects it did not create, and it never saves the user's file.

    python scripts/smoke_test.py
    python scripts/smoke_test.py --no-render     # skip the render step
    python scripts/smoke_test.py --keep          # leave the test objects behind
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "server"))

from blender_asset_mcp import client  # noqa: E402

PREFIX = "SMOKETEST_"
CUBE = PREFIX + "Cube"

PASS = "PASS"
FAIL = "FAIL"


class Report:
    def __init__(self):
        self.rows = []

    def record(self, name, ok, detail=""):
        self.rows.append((name, ok, detail))
        status = PASS if ok else FAIL
        line = f"  [{status}] {name}"
        if detail:
            line += f" -- {detail}"
        print(line, flush=True)
        return ok

    @property
    def failures(self):
        return [row for row in self.rows if not row[1]]


def check(report, name, response, *expectations):
    """Record a step, asserting ok plus any extra (label, predicate) checks."""
    if not response.get("ok"):
        return report.record(
            name, False,
            f"{response.get('error_type', 'error')}: {response.get('error')}")

    for label, predicate in expectations:
        try:
            if not predicate(response):
                return report.record(name, False, f"unexpected {label}")
        except Exception as exc:
            return report.record(name, False, f"checking {label}: {exc}")

    return report.record(name, True)


def camera_aim_error_degrees(framing):
    """Angle between where the camera points and where the subject actually is.

    A camera is aimed by rotating its local -Z onto the subject. If the aiming
    code reads a stale transform, the rotation is computed from the camera's
    previous position and the subject drifts out of frame -- which is easy to
    miss in a thumbnail but obvious here.
    """
    rx, ry, rz = (math.radians(a) for a in framing["rotation_euler_degrees"])

    # Blender's default XYZ euler order: R = Rz @ Ry @ Rx, applied to -Z.
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    forward = (
        -(cz * sy * cx + sz * sx),
        -(sz * sy * cx - cz * sx),
        -(cy * cx),
    )

    location = framing["location"]
    center = framing["center"]
    to_subject = [center[i] - location[i] for i in range(3)]
    distance = math.sqrt(sum(v * v for v in to_subject))
    if distance < 1e-9:
        return 180.0
    to_subject = [v / distance for v in to_subject]

    dot = sum(forward[i] * to_subject[i] for i in range(3))
    return math.degrees(math.acos(max(-1.0, min(1.0, dot))))


def cleanup(report, existing_before, also_remove=()):
    """Remove only what this script caused to exist.

    That means SMOKETEST_ objects plus anything explicitly named in
    `also_remove` (such as a preview camera the render step created) -- and only
    if it was not already in the scene beforehand.
    """
    scene = client.send("scene_info")
    if not scene.get("ok"):
        report.record("cleanup", False, "could not read the scene")
        return

    wanted = set(also_remove)
    ours = [o["name"] for o in scene["objects"]
            if o["name"] not in existing_before
            and (o["name"].startswith(PREFIX) or o["name"] in wanted)]
    if not ours:
        report.record("cleanup (nothing to remove)", True)
        return

    result = client.send("delete_objects", names=ours)
    check(report, f"cleanup removed {len(ours)} object(s)", result,
          ("deleted list", lambda r: sorted(r["deleted"]) == sorted(ours)))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-render", action="store_true",
                        help="skip the render step (faster)")
    parser.add_argument("--keep", action="store_true",
                        help="leave the SMOKETEST_ objects in the scene")
    args = parser.parse_args()

    report = Report()
    print("Blender AI Bridge smoke test")
    print(f"Target: {client.BLENDER_HOST}:{client.BLENDER_PORT}\n")

    # 1. Connection -------------------------------------------------------
    print("Connection")
    ping = client.send("ping", timeout=client.TIMEOUT_QUICK)
    if not check(report, "ping", ping,
                 ("blender_version", lambda r: bool(r.get("blender_version")))):
        print("\nBlender is not reachable. Open Blender, enable the AI Bridge "
              "add-on and press Start Bridge in the 3D view sidebar (N).")
        return 1
    print(f"       Blender {ping['blender_version']}, "
          f"bridge {ping.get('bridge_version', '?')}")

    status = client.send("get_bridge_status")
    check(report, "get_bridge_status", status,
          ("running flag", lambda r: r.get("running") is True),
          ("workspace", lambda r: bool(r.get("workspace", {}).get("root"))))
    if status.get("ok"):
        print(f"       Workspace: {status['workspace']['root']}")
        if status.get("workspace_mismatch"):
            print(f"       NOTE: {status['workspace_mismatch']}")

    # 2. Scene inspection --------------------------------------------------
    print("\nScene inspection")
    scene = client.send("scene_info")
    check(report, "scene_info", scene,
          ("scene name", lambda r: isinstance(r.get("scene"), str)),
          ("object list", lambda r: isinstance(r.get("objects"), list)))

    existing_before = {o["name"] for o in scene.get("objects", [])}
    user_objects = len(existing_before)
    print(f"       Scene '{scene.get('scene')}' has {user_objects} object(s); "
          "none of them will be modified.")

    if CUBE in existing_before:
        print(f"\nAn object named {CUBE} already exists. Rename or remove it "
              "and run again.")
        return 1

    # 3. Create ------------------------------------------------------------
    print("\nCreate")
    created = client.send("create_primitive", primitive="cube", name=CUBE,
                          location=[0, 0, 0], size=1.0)
    if not check(report, "create_primitive (cube)", created,
                 ("created name", lambda r: r["created"] == CUBE)):
        cleanup(report, existing_before)
        return 1

    # 4. Inspect -----------------------------------------------------------
    print("\nInspect")
    info = client.send("get_object", name=CUBE)
    check(report, "get_object", info,
          ("type", lambda r: r["object"]["type"] == "MESH"),
          ("vertex count", lambda r: r["object"]["mesh"]["vertex_count"] == 8),
          ("face count", lambda r: r["object"]["mesh"]["face_count"] == 6),
          ("triangle count", lambda r: r["object"]["mesh"]["triangle_count"] == 12))

    analysis = client.send("analyze_game_asset", objects=[CUBE])
    check(report, "analyze_game_asset", analysis,
          ("mesh count", lambda r: r["mesh_count"] == 1),
          ("triangle count", lambda r: r["triangle_count"] == 12),
          ("topology", lambda r: r["objects"][0]["topology"]["is_closed"] is True))

    validation = client.send("validate_game_asset", objects=[CUBE],
                             constraints={"max_triangles": 100})
    check(report, "validate_game_asset (passes)", validation,
          ("passed", lambda r: r["passed"] is True))

    tight = client.send("validate_game_asset", objects=[CUBE],
                        constraints={"max_triangles": 4})
    check(report, "validate_game_asset (fails on a tight budget)", tight,
          ("failed", lambda r: r["passed"] is False),
          ("error reported", lambda r: r["error_count"] >= 1))

    # 5. Transform ---------------------------------------------------------
    print("\nTransform")
    moved = client.send("set_transform", name=CUBE, location=[2, 1, 0.5],
                        rotation=[0, 0, 45], scale=[2, 1, 1])
    check(report, "set_transform", moved,
          ("location", lambda r: r["transform"]["location"] == [2.0, 1.0, 0.5]),
          ("rotation in degrees",
           lambda r: abs(r["transform"]["rotation_euler_degrees"][2] - 45) < 0.01))

    translated = client.send("translate_object", name=CUBE, translation=[0, 0, 1])
    check(report, "translate_object", translated,
          ("z moved by 1",
           lambda r: abs(r["transform"]["location"][2] - 1.5) < 0.001))

    rotated = client.send("rotate_object", name=CUBE, rotation=[0, 0, 45])
    check(report, "rotate_object", rotated,
          ("rotation accumulated",
           lambda r: abs(r["transform"]["rotation_euler_degrees"][2] - 90) < 0.01))

    applied = client.send("apply_transforms", names=[CUBE])
    check(report, "apply_transforms", applied,
          ("scale reset to 1",
           lambda r: all(abs(s - 1.0) < 1e-6
                         for s in r["objects"][0]["scale"])))

    # 6. Errors are reported, not swallowed --------------------------------
    print("\nError handling")
    missing = client.send("get_object", name=PREFIX + "DoesNotExist")
    check(report, "missing object reports a clean error",
          {"ok": not missing.get("ok")},
          ("error type", lambda _: missing.get("error_type") == "object_not_found"))

    bad_action = client.send("no_such_action_at_all")
    check(report, "unknown action reports a clean error",
          {"ok": not bad_action.get("ok")},
          ("error type",
           lambda _: bad_action.get("error_type") == "unknown_action"))

    # 7. Camera framing -----------------------------------------------------
    bridge_created = []
    print("\nCamera framing")
    framed = client.send("frame_objects_with_camera", objects=[CUBE],
                         direction="three_quarter")
    if framed.get("ok") and framed.get("created_camera"):
        bridge_created.append(framed["created_camera"])
    check(report, "frame_objects_with_camera", framed,
          ("distance is positive", lambda r: r["distance"] > 0),
          ("subject radius", lambda r: r["radius"] > 0))
    if framed.get("ok"):
        aim_error = camera_aim_error_degrees(framed)
        check(report, "camera actually points at the subject",
              {"ok": aim_error < 1.0},
              ("aim error", lambda _: aim_error < 1.0))
        print(f"       aim error {aim_error:.3f} deg, "
              f"distance {framed['distance']}")

    # 8. Render ------------------------------------------------------------
    if not args.no_render:
        print("\nRender")
        rendered = client.send("render_preview", objects=[CUBE], size=128,
                               samples=4, label="smoketest",
                               timeout=client.TIMEOUT_RENDER)
        if rendered.get("created_camera"):
            bridge_created.append(rendered["created_camera"])
        if check(report, "render_preview", rendered,
                 ("image path", lambda r: bool(r.get("image_path"))),
                 ("file written", lambda r: r.get("file_size_bytes", 0) > 0),
                 ("resolution", lambda r: r["resolution"] == [128, 128])):
            print(f"       Wrote {rendered['image_path']} "
                  f"({rendered['file_size_bytes']} bytes, "
                  f"{rendered['render_seconds']}s)")
            if not Path(rendered["image_path"]).is_file():
                report.record("rendered file exists on disk", False,
                              "path returned but no file found")
            else:
                report.record("rendered file exists on disk", True)
    else:
        print("\nRender (skipped)")

    # 8. Delete ------------------------------------------------------------
    print("\nDelete")
    if args.keep:
        print("       --keep given; leaving test objects in the scene.")
    else:
        deleted = client.send("delete_object", name=CUBE)
        check(report, "delete_object", deleted,
              ("deleted", lambda r: CUBE in r["deleted"]))

        after = client.send("scene_info")
        check(report, "cube is gone from the scene", after,
              ("absent", lambda r: CUBE not in
               {o["name"] for o in r["objects"]}))
        # The test must not have destroyed anything that was already there.
        check(report, "pre-existing objects untouched", after,
              ("all still present",
               lambda r: existing_before <= {o["name"] for o in r["objects"]}))

        cleanup(report, existing_before, also_remove=bridge_created)

        final = client.send("scene_info")
        check(report, "scene restored to its original contents", final,
              ("exact match",
               lambda r: {o["name"] for o in r["objects"]} == existing_before))

    # Summary --------------------------------------------------------------
    total = len(report.rows)
    failures = report.failures
    print("\n" + "=" * 60)
    if failures:
        print(f"{len(failures)} of {total} checks FAILED:")
        for name, _, detail in failures:
            print(f"  - {name}: {detail}")
        return 1

    print(f"All {total} checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
