# SPDX-FileCopyrightText: 2026 SHARiT
#
# SPDX-License-Identifier: GPL-2.0-or-later

"""The knife with the Apple Pencil alone (the user, 12-06: "I can squeeze the pencil to exit the
tool, but it doesn't commit the cut ... I want you to be able to squeeze the pencil again to
commit the cut ... if you don't have a Joy-Con").

From Blender's sources (`editmesh_knife.cc`, `knife_modal` and its modal keymap in
`blender_default.py`): a click adds a cut point, and after the first one the knife draws a line
from it (`MODE_DRAGGING`); right click is NEW_CUT, which ends the line being drawn (the knife
stays, `MODE_IDLE`), or leaves the knife when nothing was cut yet; Enter is CONFIRM, which makes
the cuts and ends the knife (with nothing cut, it ends with the mesh unchanged, no undo step).

So the squeeze (`GHOST_NativeUIIOS.mm` → `wm_ios_native_ui.cc`): while a line is being drawn it
ends it, as right click; otherwise it confirms, as the Joy-Con's stick click (L3) always has.

The cut: Edit Mode on the factory cube, the knife tool, two Pencil taps either side of the cube
at its middle height, so the line crosses it."""

import time

MODAL = "result = [o.bl_idname for o in bpy.context.window.modal_operators]"
EDGES = ("import bmesh\nresult = len(bmesh.from_edit_mesh(bpy.context.object.data).edges)")


def _knife(b):
    return "MESH_OT_knife_tool" in b.py(MODAL)


def _setup(b):
    b.reset()
    # (Edit Mode with its own undo step, as entering it by hand makes: the knife's undo goes
    # back to it.)
    b.py("bpy.ops.object.mode_set(mode='EDIT')\nbpy.ops.ed.undo_push(message='Toggle Edit Mode')\n"
         "bpy.ops.wm.tool_set_by_id(name='builtin.knife', space_type='VIEW_3D')\nresult = 1")
    b.wait_until(lambda: b.py("result = bpy.context.workspace.tools.from_space_view3d_mode("
                              "'EDIT_MESH').idname") == "builtin.knife",
                 timeout=4.0, what="the knife the active tool")
    time.sleep(0.5)
    edges = b.py(EDGES)
    assert edges == 12, edges
    return edges


def _line_across(b):
    """Two Pencil taps, left and right of the cube at its middle height: a line across it."""
    b.pencil_tap(b.view3d_point(0.38, 0.5), settle=0.4)
    b.wait_until(lambda: _knife(b), timeout=4.0, what="the knife running after the first tap")
    b.pencil_tap(b.view3d_point(0.62, 0.5), settle=0.4)


def test_a_squeeze_ends_the_line_and_a_second_makes_the_cut(b):
    edges = _setup(b)
    _line_across(b)
    assert _knife(b)

    # First squeeze: the line ends, the knife keeps running; nothing is cut yet.
    b.pencil_squeeze(b.view3d_point(0.62, 0.5), phases=(0, 2))
    time.sleep(0.4)
    assert _knife(b), "the first squeeze left the knife"
    assert b.py(EDGES) == edges, "the cut was made before it was confirmed"

    # Second squeeze (no line being drawn): the cut is made and the knife ends.
    b.pencil_squeeze(b.view3d_point(0.62, 0.5), phases=(0, 2))
    b.wait_until(lambda: not _knife(b), timeout=4.0, what="the knife ended by the second squeeze")
    after = b.py(EDGES)
    assert after > edges, "no cut made: %d edges, before %d" % (after, edges)

    # One undo brings the cube back.
    b.tap(b.one(text="Undo", cls="SKButton"), settle=0.8)
    b.wait_until(lambda: b.py(EDGES) == edges, timeout=4.0,
                 what="one Undo bringing the cube back (%r edges)" % b.py(EDGES))


def test_the_stick_click_still_confirms(b):
    edges = _setup(b)
    try:
        b.gamepad()
        _line_across(b)
        b.gamepad(buttons=("stick",))
        b.wait_until(lambda: not _knife(b), timeout=4.0, what="the knife ended by L3")
        assert b.py(EDGES) > edges, "L3 made no cut"
    finally:
        b.gamepad_off()


def test_with_nothing_cut_squeezes_leave_the_knife_and_the_mesh_as_it_was(b):
    edges = _setup(b)
    # One point only: a line follows the Pencil, nothing is cut.
    b.pencil_tap(b.view3d_point(0.38, 0.5), settle=0.4)
    b.wait_until(lambda: _knife(b), timeout=4.0, what="the knife running after the tap")
    b.pencil_squeeze(b.view3d_point(0.38, 0.5), phases=(0, 2))
    time.sleep(0.4)
    if _knife(b):
        # (The line ended; the knife waits for the next one.) Again: the knife ends.
        b.pencil_squeeze(b.view3d_point(0.38, 0.5), phases=(0, 2))
    b.wait_until(lambda: not _knife(b), timeout=4.0, what="the knife ended")
    assert b.py(EDGES) == edges, "the mesh changed"

def test_pencil_knife_confirm_button_commits_and_hides(b):
    """A finger can finish a Pencil cut, without another tap in the model."""
    edges = _setup(b)
    b.work_with("PENCIL")
    b.wait_gone(ident="tool.confirm")
    _line_across(b)
    cancel = b.wait_for(ident="tool.cancel")
    confirm = b.wait_for(ident="tool.confirm")
    assert cancel.reachable and confirm.reachable
    assert cancel.frame[0] < confirm.frame[0]
    assert min(cancel.frame[2], cancel.frame[3], confirm.frame[2], confirm.frame[3]) >= 44.0
    assert not b.find(ident="tool.value"), "Knife should have only the two actions"
    assert b.py(EDGES) == edges
    b.tap(confirm)
    b.wait_until(lambda: not _knife(b), timeout=4.0, what="Knife confirmed by the bar")
    assert b.py(EDGES) > edges, "Confirm did not make the cut"
    b.wait_gone(ident="tool.confirm")
    b.wait_gone(ident="tool.cancel")


def test_pencil_knife_cancel_button_discards_and_hides(b):
    """The tip can cancel an in-progress cut without adding another point."""
    edges = _setup(b)
    b.work_with("PENCIL")
    _line_across(b)
    b.pencil_tap(b.wait_for(ident="tool.cancel"))
    b.wait_until(lambda: not _knife(b), timeout=4.0, what="Knife cancelled by the bar")
    assert b.py(EDGES) == edges, "Cancel left a cut"
    b.wait_gone(ident="tool.confirm")
    b.wait_gone(ident="tool.cancel")


def test_pencil_knife_escape_swipe_discards(b):
    """Three fingers swiping down cancel the Knife, as they cancel the bar's other tools."""
    edges = _setup(b)
    b.work_with("PENCIL")
    _line_across(b)
    x, y = b.view3d_point(0.7, 0.3)
    points = [(x - 45.0 * i, y) for i in range(3)]
    samples = [(0, i + 1, "b", px, py) for i, (px, py) in enumerate(points)]
    for step in range(1, 10):
        samples += [(step * 16, i + 1, "m", px, py + step * 12.0)
                    for i, (px, py) in enumerate(points)]
    samples += [(160, i + 1, "e", px, py + 108.0) for i, (px, py) in enumerate(points)]
    b.touch(samples)
    b.wait_until(lambda: not _knife(b), timeout=4.0, what="Knife cancelled by the swipe")
    assert b.py(EDGES) == edges, "the swipe left a cut"
