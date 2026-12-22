#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 SHARiT Authors
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""Pencil mode's gestures, asked of the real input table (`wm_ios_input_table.cc`) on the Mac.

The table and its lookup are cut out of the source and compiled alone with clang++: no Blender
build, no iPad. It covers what each gesture becomes, not UIKit's recognizers (the bench does).

    python3 tools/sharit/checks/check_pencil_gestures.py
"""

import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[3]
WM = ROOT / "source/blender/windowmanager"

# (what the user does, pointer, gesture, region, state, expected action[, what runs])
CASES = [
    ("one finger orbits, Object/Edit/Pose", "Finger", "Drag", "VIEW3D_OBJECT", "IDLE", "PanOneFinger"),
    ("one finger orbits while sculpting", "Finger", "Drag", "VIEW3D_PAINT", "IDLE", "PanOneFinger"),
    ("two fingers pan", "Finger", "TwoFingerDrag", "VIEW3D_OBJECT", "IDLE", "PanTwoFingers"),
    ("two fingers pan during a tool", "Finger", "TwoFingerDrag", "VIEW3D_OBJECT", "TOOL_VALUE", "PanTwoFingers"),
    ("pinch zooms", "Finger", "Pinch", "VIEW3D_OBJECT", "IDLE", "Zoom"),
    ("two-finger tap undoes", "Finger", "TwoFingerTap", "VIEW3D_OBJECT", "IDLE", "TwoFingerTap"),
    ("three-finger tap redoes", "Finger", "ThreeFingerTap", "VIEW3D_OBJECT", "IDLE", "ThreeFingerTap"),
    ("two-finger tap leaves a tool alone", "Finger", "TwoFingerTap", "VIEW3D_OBJECT", "TOOL_VALUE", "None"),
    ("Pencil tap selects", "Pencil", "Tap", "VIEW3D_OBJECT", "IDLE", "LeftClick"),
    ("Pencil drag works", "Pencil", "Drag", "VIEW3D_OBJECT", "IDLE", "LeftDrag"),
    ("Pencil hold is the right click", "Pencil", "Hold", "VIEW3D_OBJECT", "IDLE", "RightClick"),
    ("Pencil hold never interrupts sculpting", "Pencil", "Hold", "VIEW3D_PAINT", "IDLE", "None"),
    ("Pencil hold never interrupts a tool", "Pencil", "Hold", "VIEW3D_OBJECT", "TOOL_VALUE", "None"),
    ("finger tap does not select", "Finger", "Tap", "VIEW3D_OBJECT", "IDLE", "CursorMove"),
    ("one finger orbits during a transform", "Finger", "Drag", "VIEW3D_OBJECT", "TOOL_VALUE", "PanOneFingerAlt", "TRANSFORM_ALT"),
    ("Pencil drag still moves the transform", "Pencil", "Drag", "VIEW3D_OBJECT", "TOOL_VALUE", "RelativeMove", "TRANSFORM_ALT"),
    ("finger drag does not change a tool", "Finger", "Drag", "VIEW3D_OBJECT", "TOOL_VALUE", "None"),
    ("three-finger swipe cancels a value tool", "Finger", "ThreeFingerSwipeDown", "VIEW3D_OBJECT", "TOOL_VALUE", "CancelKey"),
    ("three-finger swipe cancels a point tool", "Finger", "ThreeFingerSwipeDown", "VIEW3D_OBJECT", "TOOL_POINT", "CancelKey"),
    ("three-finger swipe does nothing when idle", "Finger", "ThreeFingerSwipeDown", "VIEW3D_OBJECT", "IDLE", "None"),
]


def cut(text, start, end):
    begin = text.index(start)
    return text[begin:text.index(end, begin) + len(end)]


def main():
    types = (ROOT / "intern/ghost/GHOST_Types.hh").read_text()
    header = (WM / "WM_ios_input_table.hh").read_text()
    table = (WM / "intern/wm_ios_input_table.cc").read_text()

    parts = ["#include <cstdio>\n"]
    parts += [cut(types, "enum " + name + " {", "\n};")
              for name in ("GHOST_TIOSPointer", "GHOST_TIOSGesture", "GHOST_TIOSInputAction")]
    parts += re.findall(r"enum eWM_IOS\w+ \{.*?\n\};", header, re.S)
    parts.append(cut(table, "enum Style {", "\n}  // namespace\n").replace("}  // namespace", ""))
    parts.append(cut(table, "int WM_ios_input_action(", "\n}\n"))
    parts.append("int main() { int bad = 0;")
    for text, pointer, gesture, region, state, action, *running in CASES:
        parts.append(
            f'{{ int got = WM_ios_input_action(GHOST_kIOSPointer{pointer}, GHOST_kIOSGesture{gesture}, '
            f'WM_IOS_REGION_{region}, WM_IOS_INPUT_{state}, false, true, false, WM_IOS_RUNNING_{running[0] if running else "NONE"}, '
            f'true, false, nullptr, true); bool ok = got == GHOST_kIOSInput{action}; bad += !ok; '
            f'printf("%s  {text}: {action}%s\\n", ok ? "ok  " : "FAIL", ok ? "" : " expected"); }}')
    parts.append("return bad != 0; }")

    with tempfile.TemporaryDirectory() as folder:
        source = pathlib.Path(folder, "table.cc")
        source.write_text("\n".join(parts))
        program = str(pathlib.Path(folder, "table"))
        subprocess.run(["clang++", "-std=c++20", "-w", str(source), "-o", program], check=True)
        return subprocess.run([program]).returncode


if __name__ == "__main__":
    sys.exit(main())
