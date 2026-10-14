#!/usr/bin/env python3
"""Build isolated, reviewable PCIe differential-pair routing candidates.

The production board is never modified unless it is explicitly passed as both
the input and output path. Start with one pair so each escape pattern can be
validated before it is repeated across all four lanes.
"""

from pathlib import Path
import argparse
import math
import re

from kicad_runtime import ensure_pcbnew

ensure_pcbnew()

import pcbnew  # noqa: E402
from kicad_net_names import find_net, net_of


# JLCPCB calculator result for 85-ohm non-coplanar differential pairs on
# JLC04161H-3313 (0.0994 mm prepreg per side, 1.2650 mm core, 1.5642 mm
# finished thickness), 1 oz outer / 0.5 oz inner copper, with a 6 mil
# (0.1524 mm) pair gap: 6.2 mil (0.1575 mm). JLC rejects the paid 1080 stackup
# for free prototyping; 3313 is the only free stackup whose required width fits
# this board, because 7628 needs 0.2896 mm (1.84x wider). The order uses the free
# impedance-control 85 ohm +/-20% tier (2026-09-15 decision, revoking the 09-14
# paid +/-10% ￥200 tier; ±20% does not incur an add-on or stackup fee and keeps
# free-prototyping eligibility), so the order carries 85 ohm +/-20%.
TRACE_WIDTH_MM = 0.1575
# The 6 mil gap is unchanged from the 1080 revision. It stays far above the
# 0.12 mm JLC DFM warning line and keeps the coupled geometry directly
# comparable to the already-validated 1080 routing.
PAIR_GAP_MM = 0.1524
# Half of the coupled-section center spacing (width + gap = 0.3099 mm). Every
# P/N offset in this file derives from this single value, so a future stackup
# switch is one edit. The 1080 revision used 0.136, i.e. a 0.149 mm gap rather
# than the exact 0.1524 mm; on 3313 the gap is held exactly at 6 mil.
HALF_CENTER_SPACING_MM = (TRACE_WIDTH_MM + PAIR_GAP_MM) / 2
# The first online JLC DFM run classified exactly 0.100 mm as dangerous.  Use
# 0.105 mm only for short uncoupled escapes; coupled runs stay at TRACE_WIDTH_MM.
FANOUT_TRACE_WIDTH_MM = 0.105
VIA_DIAMETER_MM = 0.6
VIA_DRILL_MM = 0.3
M2_X_SHIFT_MM = 3.0
RIGHT_EDGE_EXTENSION_MM = 0.0

# The nine differential pairs this generator owns. Scoping the input guard to
# these nets lets the generator replace the high-speed routing in place on a
# board whose power, signal and DFM cleanup are already routed, instead of
# forcing a full reset-and-reroute through prepare_production_board.py.
HIGH_SPEED_PAIR_NETS = frozenset(
    f"{pair}_{polarity}"
    for pair in ("PET0", "PET1", "PET2", "PET3", "REFCLK", "PER0", "PER1", "PER2", "PER3")
    for polarity in ("P", "N")
)

# 2026-09-14 net-perspective correction.
# The lane nets were originally assigned from the *endpoint* point of view, which
# reversed PET/PER on J1.  The corrected, CEM/KiCad-consistent definition is the
# host/platform point of view:
#   * PET* (host TX -> module RX) lands on the J1 B-side pads: B14/B15, B19/B20,
#     B23/B24, B27/B28.
#   * PER* (module TX -> host RX) lands on the J1 A-side pads: A16/A17, A21/A22,
#     A25/A26, A29/A30.
# This file was updated so the B-side geometry (route_per0..3, route_rx_combined)
# emits PET* and the A-side geometry (route_tx_pair, route_tx_all, route_tx_named)
# emits PER*.  The historical function names were kept to limit churn; the copper
# for all nine pairs is deleted pending a fresh route against this corrected
# netlist, so the escape corridors must be re-validated before this generator is
# reused.


def mm_point(x_mm, y_mm):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x_mm), pcbnew.FromMM(y_mm))


def add_path(board, net_name, layer, points, width_mm=TRACE_WIDTH_MM):
    net = find_net(board, net_name)
    if net is None:
        raise RuntimeError(f"Missing board net: {net_name}")

    for start, end in zip(points, points[1:]):
        segment = pcbnew.PCB_TRACK(board)
        segment.SetStart(mm_point(*start))
        segment.SetEnd(mm_point(*end))
        segment.SetWidth(pcbnew.FromMM(width_mm))
        segment.SetLayer(layer)
        segment.SetNet(net)
        board.Add(segment)


def add_arc(board, net_name, layer, start, mid, end):
    net = find_net(board, net_name)
    if net is None:
        raise RuntimeError(f"Missing board net: {net_name}")

    arc = pcbnew.PCB_ARC(board)
    arc.SetStart(mm_point(*start))
    arc.SetMid(mm_point(*mid))
    arc.SetEnd(mm_point(*end))
    arc.SetWidth(pcbnew.FromMM(TRACE_WIDTH_MM))
    arc.SetLayer(layer)
    arc.SetNet(net)
    board.Add(arc)


def add_via(board, net_name, position, diameter_mm=None):
    net = find_net(board, net_name)
    if net is None:
        raise RuntimeError(f"Missing board net: {net_name}")

    via = pcbnew.PCB_VIA(board)
    via.SetPosition(mm_point(*position))
    via.SetWidth(pcbnew.FromMM(diameter_mm if diameter_mm is not None else VIA_DIAMETER_MM))
    via.SetDrill(pcbnew.FromMM(VIA_DRILL_MM))
    via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    via.SetNet(net)
    board.Add(via)


def offset_polyline(points, offset):
    """Return a mitered right-hand offset for a non-self-intersecting polyline."""

    def offset_line(start, end):
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        length = math.hypot(dx, dy)
        if length == 0:
            raise ValueError("Polyline contains a zero-length segment")
        nx = -dy / length * offset
        ny = dx / length * offset
        return ((start[0] + nx, start[1] + ny), (end[0] + nx, end[1] + ny))

    def intersection(first, second):
        (x1, y1), (x2, y2) = first
        (x3, y3), (x4, y4) = second
        denominator = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        if abs(denominator) < 1e-9:
            return first[1]
        determinant1 = x1 * y2 - y1 * x2
        determinant2 = x3 * y4 - y3 * x4
        x = (determinant1 * (x3 - x4) - (x1 - x2) * determinant2) / denominator
        y = (determinant1 * (y3 - y4) - (y1 - y2) * determinant2) / denominator
        return (x, y)

    lines = [offset_line(start, end) for start, end in zip(points, points[1:])]
    result = [lines[0][0]]
    result.extend(intersection(lines[index - 1], lines[index]) for index in range(1, len(lines)))
    result.append(lines[-1][1])
    return result


def add_offset_pair(board, p_net, n_net, layer, centerline, half_spacing=HALF_CENTER_SPACING_MM):
    add_path(board, p_net, layer, offset_polyline(centerline, half_spacing))
    add_path(board, n_net, layer, offset_polyline(centerline, -half_spacing))


def replace_horizontal_with_straight_bumps(
    board, net_name, layer, x_start, extra_length, bump_count=4
):
    """Replace part of one horizontal track with shallow 45-degree trapezoids."""

    flat_length = 0.50
    gap_length = 0.40
    amplitude = extra_length / (2 * bump_count * (math.sqrt(2) - 1))
    x_end = (
        x_start
        + bump_count * (2 * amplitude + flat_length)
        + (bump_count - 1) * gap_length
    )
    source = None
    for item in list(board.Tracks()):
        if (
            not isinstance(item, pcbnew.PCB_VIA)
            and net_of(item) == net_name
            and item.GetLayer() == layer
        ):
            start = (
                pcbnew.ToMM(item.GetStart().x),
                pcbnew.ToMM(item.GetStart().y),
            )
            end = (
                pcbnew.ToMM(item.GetEnd().x),
                pcbnew.ToMM(item.GetEnd().y),
            )
            if (
                abs(start[1] - end[1]) < 1e-6
                and min(start[0], end[0]) <= x_start
                and max(start[0], end[0]) >= x_end
            ):
                source = item
                break
    if source is None:
        raise ValueError("No horizontal segment can hold the round tuning bumps")

    start = (pcbnew.ToMM(source.GetStart().x), pcbnew.ToMM(source.GetStart().y))
    end = (pcbnew.ToMM(source.GetEnd().x), pcbnew.ToMM(source.GetEnd().y))
    if start[0] > end[0]:
        start, end = end, start
    baseline_y = start[1]
    board.Delete(source)
    add_path(board, net_name, layer, [start, (x_start, baseline_y)])

    cursor = x_start
    for index in range(bump_count):
        points = [
            (cursor, baseline_y),
            (cursor + amplitude, baseline_y + amplitude),
            (cursor + amplitude + flat_length, baseline_y + amplitude),
            (cursor + 2 * amplitude + flat_length, baseline_y),
        ]
        add_path(board, net_name, layer, points)
        cursor = points[-1][0]
        if index != bump_count - 1:
            add_path(
                board,
                net_name,
                layer,
                [(cursor, baseline_y), (cursor + gap_length, baseline_y)],
            )
            cursor += gap_length
    add_path(board, net_name, layer, [(cursor, baseline_y), end])


def add_horizontal_tuning_triangle(points, extra_length, x_start, direction):
    """Add an exact-length triangular bump to a left-to-right segment."""

    if extra_length <= 0:
        return points
    amplitude = extra_length / (2 * (math.sqrt(2) - 1))
    x_end = x_start + 2 * amplitude
    result = []
    inserted = False
    for start, end in zip(points, points[1:]):
        if not result:
            result.append(start)
        if (
            not inserted
            and abs(start[1] - end[1]) < 1e-6
            and start[0] <= x_start
            and end[0] >= x_end
        ):
            y = start[1]
            result.extend(
                [
                    (x_start, y),
                    (x_start + amplitude, y + direction * amplitude),
                    (x_end, y),
                ]
            )
            inserted = True
        result.append(end)
    if not inserted:
        raise ValueError("No horizontal segment can hold the tuning triangle")
    return result


def add_vertical_tuning_triangle(points, extra_length, y_start, direction):
    """Add an exact-length triangular bump to a top-to-bottom vertical segment."""

    if extra_length <= 0:
        return points
    amplitude = extra_length / (2 * (math.sqrt(2) - 1))
    y_end = y_start + 2 * amplitude
    result = []
    inserted = False
    for start, end in zip(points, points[1:]):
        if not result:
            result.append(start)
        if (
            not inserted
            and abs(start[0] - end[0]) < 1e-6
            and start[1] <= y_start
            and end[1] >= y_end
        ):
            x = start[0]
            result.extend(
                [
                    (x, y_start),
                    (x + direction * amplitude, y_start + amplitude),
                    (x, y_end),
                ]
            )
            inserted = True
        result.append(end)
    if not inserted:
        raise ValueError("No vertical segment can hold the tuning triangle")
    return result


def optimize_candidate_placement(board):
    """Open a via corridor left of J2 without changing the formal PCB."""

    placements = {
        "L1": (11.2000, 7.8000),
        "COUT1": (14.0000, 3.0000),
        "COUT2": (18.0000, 3.0000),
        "CCOMP1": (10.0000, 17.5000),
        "J2": (22.3500 + M2_X_SHIFT_MM, 14.0000),
        "H3": (81.0000 + M2_X_SHIFT_MM, 14.0000),
        "C1": (31.0000 + M2_X_SHIFT_MM, 2.0000),
        "C2": (35.0000 + M2_X_SHIFT_MM, 2.0000),
        "C3": (39.0000 + M2_X_SHIFT_MM, 2.0000),
        "C4": (43.0000 + M2_X_SHIFT_MM, 2.0000),
    }
    for reference, position in placements.items():
        footprint = board.FindFootprintByReference(reference)
        if footprint is None:
            raise RuntimeError(f"Missing footprint: {reference}")
        footprint.SetPosition(mm_point(*position))

    if RIGHT_EDGE_EXTENSION_MM:
        original_right = pcbnew.FromMM(99.3)
        extension = mm_point(RIGHT_EDGE_EXTENSION_MM, 0)
        for item in board.GetDrawings():
            if item.GetLayer() != pcbnew.Edge_Cuts:
                continue
            start = item.GetStart()
            end = item.GetEnd()
            if abs(start.x - original_right) <= 1:
                item.SetStart(start + extension)
            if abs(end.x - original_right) <= 1:
                item.SetEnd(end + extension)


def shift_local_routes(board, net_names, x_limit=36.0):
    """Follow the shifted J2 while leaving the long run and J1 fixed."""

    delta = mm_point(M2_X_SHIFT_MM, 0)
    limit = pcbnew.FromMM(x_limit)
    for item in board.GetTracks():
        if net_of(item) not in net_names:
            continue
        if isinstance(item, pcbnew.PCB_VIA):
            if item.GetPosition().x < limit:
                item.Move(delta)
        elif isinstance(item, pcbnew.PCB_ARC):
            if item.GetStart().x < limit and item.GetEnd().x < limit:
                item.Move(delta)
        else:
            if item.GetStart().x < limit:
                item.SetStart(item.GetStart() + delta)
            if item.GetEnd().x < limit:
                item.SetEnd(item.GetEnd() + delta)


def route_per3(board):
    """Route PET3 on F.Cu around the bottom of the M.2 connector.

    The 0.3099 mm center spacing in the coupled section is 0.1575 mm copper plus
    a 0.1524 mm gap. The short endpoint fans match the connector and edge-pad
    pitches; they are intentionally kept outside the long coupled section.
    """

    p_points = [
        (18.5751, 21.7498),
        (17.8000, 21.7498),
        (17.4000, 21.8000),
        (16.8000, 21.8000),
        (15.2750, 23.3000),
        (15.2750, 25.0000),
        (16.5000, 26.4250),
        (17.5000, 26.3360),
        (20.3000, 26.3360),
        (20.5000, 26.3420),
        (21.5000, 26.1420),
        (21.7000, 26.1360),
        (25.3000, 26.1360),
        (25.5000, 26.1920),
        (27.5000, 24.1920),
        (27.7000, 24.1360),
        (75.6000, 24.1360),
        (75.8080, 24.1920),
        (76.9580, 25.3420),
        (76.9580, 31.8000),
        (76.6500, 32.4000),
    ]
    n_points = [
        (18.5751, 22.2499),
        (17.8000, 22.2499),
        (17.4000, 22.2000),
        (16.8000, 22.2000),
        (15.7250, 23.3000),
        (15.7250, 25.0000),
        (16.5000, 25.9750),
        (17.5000, 26.0640),
        (20.3000, 26.0640),
        (20.5000, 26.0580),
        (21.5000, 25.8580),
        (21.7000, 25.8640),
        (25.3000, 25.8640),
        (25.5000, 25.8080),
        (27.5000, 23.8080),
        (27.7000, 23.8640),
        (75.6000, 23.8640),
        (76.1920, 23.8080),
        (77.3420, 24.9580),
        (77.3420, 27.0000),
        (77.9105, 27.5685),
        (77.9105, 28.4315),
        (77.3420, 29.0000),
        (77.3420, 31.8000),
        (77.6500, 32.4000),
    ]
    add_path(board, "PET3_P", pcbnew.F_Cu, p_points)
    add_path(board, "PET3_N", pcbnew.F_Cu, n_points)


def route_per2(board):
    """Route PET2 below J2 while staying above the raised lower-board edge."""

    p_points = [
        (18.5751, 18.7498),
        (17.8000, 18.7498),
        (17.4000, 18.8000),
        (15.8000, 18.8000),
        (14.2500, 20.3250),
        (14.2500, 25.5000),
        (15.5000, 27.2500),
        (16.5000, 27.1360),
        (25.3000, 27.1360),
        (25.5000, 27.1920),
        (27.7500, 24.9420),
        (27.9500, 24.8860),
        (71.6000, 24.8860),
        (71.8080, 24.9420),
        (72.9580, 26.0920),
        (72.9580, 31.8000),
        (72.6500, 32.4000),
    ]
    n_points = [
        (18.5751, 19.2497),
        (17.8000, 19.2497),
        (17.4000, 19.2000),
        (15.8000, 19.2000),
        (14.7500, 20.3250),
        (14.7500, 25.5000),
        (15.5000, 26.7500),
        (16.5000, 26.8640),
        (25.3000, 26.8640),
        (25.5000, 26.8080),
        (27.7500, 24.5580),
        (27.9500, 24.6140),
        (71.6000, 24.6140),
        (72.1920, 24.5580),
        (73.3420, 25.7080),
        (73.3420, 27.0000),
        (74.0240, 27.6820),
        (74.0240, 28.3180),
        (73.3420, 29.0000),
        (73.3420, 31.8000),
        (73.6500, 32.4000),
    ]
    add_path(board, "PET2_P", pcbnew.F_Cu, p_points)
    add_path(board, "PET2_N", pcbnew.F_Cu, n_points)


def route_per1(board):
    """Bridge PET1 under J2 on B.Cu, then return to F.Cu for the long run."""

    p_in_via = (17.2000, 15.6500)
    n_in_via = (16.0000, 16.3500)
    p_out_via = (68.6500, 31.2000)
    n_out_via = (69.6500, 31.2000)

    add_path(board, "PET1_P", pcbnew.F_Cu, [(18.5751, 15.7498), p_in_via])
    add_path(board, "PET1_N", pcbnew.F_Cu, [(18.5751, 16.2497), n_in_via])
    for name, position in (
        ("PET1_P", p_in_via),
        ("PET1_N", n_in_via),
        ("PET1_P", p_out_via),
        ("PET1_N", n_out_via),
    ):
        add_via(board, name, position)

    add_path(
        board,
        "PET1_P",
        pcbnew.B_Cu,
        [p_in_via, (15.5000, 15.6500), (15.0000, 15.8640), (14.8000, 15.8640)],
    )
    add_path(
        board,
        "PET1_N",
        pcbnew.B_Cu,
        [n_in_via, (15.5000, 16.3500), (15.0000, 16.1360), (14.8000, 16.1360)],
    )
    add_arc(
        board,
        "PET1_P",
        pcbnew.B_Cu,
        (14.8000, 15.8640),
        (13.6640, 17.0000),
        (14.8000, 18.1360),
    )
    add_arc(
        board,
        "PET1_N",
        pcbnew.B_Cu,
        (14.8000, 16.1360),
        (13.9360, 17.0000),
        (14.8000, 17.8640),
    )
    p_back = [
        (14.8000, 18.1360),
        (29.6000, 18.1360),
        (29.8080, 18.1920),
        (35.0080, 23.3920),
        (35.6000, 23.3360),
        (67.6000, 23.3360),
        (67.8080, 23.3920),
        (68.9580, 24.5420),
        (68.9580, 30.0000),
        p_out_via,
    ]
    n_back = [
        (14.8000, 17.8640),
        (29.6000, 17.8640),
        (30.1920, 17.8080),
        (35.3920, 23.0080),
        (35.6000, 23.0640),
        (67.6000, 23.0640),
        (68.1920, 23.0080),
        (69.3420, 24.1580),
        (69.3420, 30.0000),
        n_out_via,
    ]
    add_path(board, "PET1_P", pcbnew.B_Cu, p_back)
    add_path(board, "PET1_N", pcbnew.B_Cu, n_back)
    add_path(board, "PET1_P", pcbnew.F_Cu, [p_out_via, (68.6500, 32.4000)])
    add_path(board, "PET1_N", pcbnew.F_Cu, [n_out_via, (69.6500, 32.4000)])


def route_per0(board):
    """Route PET0 around the left side of PET1 and below J2's shell pad."""

    p_in_via = (17.2000, 12.6500)
    n_in_via = (16.0000, 13.3500)
    p_out_via = (63.6500, 31.2000)
    n_out_via = (64.6500, 31.2000)

    add_path(board, "PET0_P", pcbnew.F_Cu, [(18.5751, 12.7498), p_in_via])
    add_path(board, "PET0_N", pcbnew.F_Cu, [(18.5751, 13.2497), n_in_via])
    for name, position in (
        ("PET0_P", p_in_via),
        ("PET0_N", n_in_via),
        ("PET0_P", p_out_via),
        ("PET0_N", n_out_via),
    ):
        add_via(board, name, position)

    add_path(
        board,
        "PET0_P",
        pcbnew.B_Cu,
        [p_in_via, (15.0000, 12.6500), (14.5000, 12.8640), (12.0000, 12.8640)],
    )
    add_path(
        board,
        "PET0_N",
        pcbnew.B_Cu,
        [n_in_via, (15.0000, 13.3500), (14.5000, 13.1360), (12.0000, 13.1360)],
    )
    add_arc(
        board,
        "PET0_P",
        pcbnew.B_Cu,
        (12.0000, 12.8640),
        (10.8640, 14.0000),
        (12.0000, 15.1360),
    )
    add_arc(
        board,
        "PET0_N",
        pcbnew.B_Cu,
        (12.0000, 13.1360),
        (11.1360, 14.0000),
        (12.0000, 14.8640),
    )

    p_back = [
        (12.0000, 15.1360),
        (11.9080, 15.1920),
        (12.5080, 15.7920),
        (12.5640, 16.0000),
        (12.5640, 25.6000),
        (12.5080, 25.9920),
        (13.3080, 26.7920),
        (13.9000, 26.7360),
        (20.5000, 26.7360),
        (21.1920, 26.7920),
        (23.1920, 24.7920),
        (23.5000, 24.7360),
        (62.6000, 24.7360),
        (62.8080, 24.7920),
        (63.9580, 25.9420),
        (63.9580, 30.0000),
        p_out_via,
    ]
    n_back = [
        (12.0000, 14.8640),
        (12.2920, 14.8080),
        (12.8920, 15.4080),
        (12.8360, 16.0000),
        (12.8360, 25.6000),
        (12.8920, 25.6080),
        (13.6920, 26.4080),
        (13.9000, 26.4640),
        (20.5000, 26.4640),
        (20.8080, 26.4080),
        (22.8080, 24.4080),
        (23.5000, 24.4640),
        (62.6000, 24.4640),
        (63.1920, 24.4080),
        (64.3420, 25.5580),
        (64.3420, 27.0000),
        (64.6353, 27.2933),
        (64.6353, 28.7067),
        (64.3420, 29.0000),
        (64.3420, 30.0000),
        n_out_via,
    ]
    add_path(board, "PET0_P", pcbnew.B_Cu, p_back)
    add_path(board, "PET0_N", pcbnew.B_Cu, n_back)
    add_path(board, "PET0_P", pcbnew.F_Cu, [p_out_via, (63.6500, 32.4000)])
    add_path(board, "PET0_N", pcbnew.F_Cu, [n_out_via, (64.6500, 32.4000)])


def route_rx_combined(board):
    """Route the J1 B-side PET* pairs around the A-side reorder corridor."""

    definitions = (
        ("PER0_P", "PER0_N", 13.0000, 15.0000, 30.8000, 36.0, 24.8700, 66.1500, 0.65),
        ("PER1_P", "PER1_N", 16.0000, 16.0000, 29.3000, 34.0, 24.2100, 71.1500, 0.65),
        ("PER2_P", "PER2_N", 19.0000, 17.0000, 27.8000, 32.0, 23.5500, 75.1500, 0.65),
        # PER3's terminal column is pulled back from 0.65 to 0.15 because the
        # 0.65 overshoot put its N terminal within 0.25 mm of the existing GND
        # stitching via at (80.2, 29.7).
        ("PER3_P", "PER3_N", 22.0000, 18.0000, 26.3000, 30.0, 22.8900, 79.1500, 0.15),
    )
    d = HALF_CENTER_SPACING_MM

    for p_net, n_net, source_y, turn_x, local_y, switch_x, channel_y, target_x, over in definitions:
        p_pad = (18.5751 + M2_X_SHIFT_MM, source_y - 0.2502)
        n_pad = (18.5751 + M2_X_SHIFT_MM, source_y + 0.2498)
        centerline = [
            (p_pad[0] - 0.8, source_y),
            (turn_x + 0.4, source_y),
            (turn_x, source_y + 0.4),
            (turn_x, local_y - 0.4),
            (turn_x + 0.4, local_y),
            (switch_x, local_y),
        ]
        p_front = offset_polyline(centerline, d)
        n_front = offset_polyline(centerline, -d)
        add_path(board, p_net, pcbnew.F_Cu, [p_pad, p_front[0]])
        add_path(board, n_net, pcbnew.F_Cu, [n_pad, n_front[0]])
        add_path(board, p_net, pcbnew.F_Cu, p_front)
        add_path(board, n_net, pcbnew.F_Cu, n_front)

        n_via_dx = {
            "PER0_P": -0.724,
            "PER1_P": -0.551,
            "PER2_P": -0.473,
            "PER3_P": -0.426,
        }[p_net]
        p_mid_via = (switch_x, local_y + 0.5)
        n_mid_via = (switch_x + n_via_dx, local_y - 0.5)
        add_path(board, p_net, pcbnew.F_Cu, [p_front[-1], p_mid_via])
        add_path(board, n_net, pcbnew.F_Cu, [n_front[-1], n_mid_via])
        add_via(board, p_net, p_mid_via)
        add_via(board, n_net, n_mid_via)

        back_y = channel_y
        # PER0 needs a downward nudge so the P-side coupled trunk clears the
        # board edge by at least 0.200 mm. The 0.04 mm value was tuned for the
        # 1080 0.123 mm trunk; 3313's 0.1575 mm trunk puts the copper edge
        # 0.1863 mm from the edge, so 0.06 mm restores 0.2063 mm of clearance.
        run_y = back_y - 0.06 if p_net == "PER0_P" else back_y
        trunk_x = 42.0
        coupled_x = 44.0
        p_wide = (trunk_x, back_y + 0.19)
        n_wide = (trunk_x, back_y - 0.19)
        p_back_start = (coupled_x, run_y + d)
        n_back_start = (coupled_x, run_y - d)
        add_path(
            board,
            p_net,
            pcbnew.B_Cu,
            [p_mid_via, p_wide, p_back_start],
            FANOUT_TRACE_WIDTH_MM,
        )
        add_path(
            board,
            n_net,
            pcbnew.B_Cu,
            [n_mid_via, n_wide, n_back_start],
            FANOUT_TRACE_WIDTH_MM,
        )
        back_centerline = [
            (coupled_x, run_y),
            (target_x + over - 0.4, run_y),
            (target_x + over, run_y + 0.4),
            (target_x + over, 27.8),
        ]
        p_back = offset_polyline(back_centerline, d)
        n_back = offset_polyline(back_centerline, -d)
        add_path(board, p_net, pcbnew.B_Cu, p_back)
        add_path(board, n_net, pcbnew.B_Cu, n_back)

        # PER* terminate on the J1 A-row pads, which sit on B.Cu, so the trunk
        # stays on B.Cu all the way down instead of via-ing up to the F.Cu
        # B-row pads.  P is steered to the left pad and N to the right pad
        # without the two terminal segments crossing.
        add_path(
            board,
            p_net,
            pcbnew.B_Cu,
            [p_back[-1], (target_x - 0.5, 32.4)],
        )
        add_path(
            board,
            n_net,
            pcbnew.B_Cu,
            [n_back[-1], (target_x + 0.5, 32.4)],
        )


def route_tx_pair(
    board,
    p_net,
    n_net,
    source_center_y,
    target_center_x,
    turn_x,
    channel_y,
    loop_up=False,
    radius=0.8,
    fan_x=None,
    return_x=None,
    return_y=None,
    switch_x=None,
    reorder_y=None,
    p_tune=0.0,
    n_tune=0.0,
    tune_x=24.0,
    tune_direction=1,
    end_layer=None,
    out_via_y=30.6,
    out_via_diameter=None,
    p_out_via=None,
    n_out_via=None,
    p_mid_via=None,
    n_mid_via=None,
    fan_direct=False,
    p_fan_tune=0.0,
    p_fan_foot_y=30.0000,
):
    """Route one J1-side pair using a nested left-side U-turn.

    The default terminates on B.Cu (J1 A-row pads, used by PER*/REFCLK).
    ``end_layer=pcbnew.F_Cu`` terminates on F.Cu instead for the PET* pairs
    that land on the J1 B-row pads.
    """

    if end_layer is None:
        end_layer = pcbnew.B_Cu

    d = HALF_CENTER_SPACING_MM
    p_pad = (18.5751 + M2_X_SHIFT_MM, source_center_y - 0.2501)
    n_pad = (18.5751 + M2_X_SHIFT_MM, source_center_y + 0.2499)
    p_via = (17.2000 + M2_X_SHIFT_MM, source_center_y - 0.3500)
    n_via = (16.0000 + M2_X_SHIFT_MM, source_center_y + 0.3500)

    add_path(board, p_net, pcbnew.F_Cu, [p_pad, p_via])
    add_path(board, n_net, pcbnew.F_Cu, [n_pad, n_via])
    add_via(board, p_net, p_via)
    add_via(board, n_net, n_via)

    p_input = (15.0000 + M2_X_SHIFT_MM, source_center_y - d)
    n_input = (15.0000 + M2_X_SHIFT_MM, source_center_y + d)
    add_path(board, p_net, pcbnew.B_Cu, [p_via, p_input, (turn_x, source_center_y - d)])
    add_path(board, n_net, pcbnew.B_Cu, [n_via, n_input, (turn_x, source_center_y + d)])

    if loop_up:
        loop_center_y = source_center_y - radius
        output_y = source_center_y - 2 * radius
        add_arc(
            board,
            p_net,
            pcbnew.B_Cu,
            (turn_x, source_center_y - d),
            (turn_x - (radius - d), loop_center_y),
            (turn_x, output_y + d),
        )
        add_arc(
            board,
            n_net,
            pcbnew.B_Cu,
            (turn_x, source_center_y + d),
            (turn_x - (radius + d), loop_center_y),
            (turn_x, output_y - d),
        )
    else:
        loop_center_y = source_center_y + radius
        output_y = source_center_y + 2 * radius
        add_arc(
            board,
            p_net,
            pcbnew.B_Cu,
            (turn_x, source_center_y - d),
            (turn_x - (radius + d), loop_center_y),
            (turn_x, output_y + d),
        )
        add_arc(
            board,
            n_net,
            pcbnew.B_Cu,
            (turn_x, source_center_y + d),
            (turn_x - (radius - d), loop_center_y),
            (turn_x, output_y - d),
        )

    descent_x = turn_x + 0.8
    if abs(channel_y - output_y) < 1.0:
        centerline = [
            (turn_x, output_y),
            (turn_x + 1.0, output_y),
            (turn_x + 2.0, channel_y),
        ]
    else:
        direction = 1 if channel_y > output_y else -1
        centerline = [
            (turn_x, output_y),
            (turn_x + 0.4, output_y),
            (descent_x, output_y + 0.4 * direction),
            (descent_x, channel_y - 0.4 * direction),
            (turn_x + 1.2, channel_y),
        ]

    if switch_x is not None:
        if reorder_y is None:
            raise ValueError("reorder_y is required with switch_x")
        centerline.append((switch_x, channel_y))
        p_back = offset_polyline(centerline, d)
        n_back = offset_polyline(centerline, -d)
        # Length trim is applied to the long B.Cu trunk: a short switch_x riser
        # (PET3) has no horizontal F.Cu run long enough to hold a triangle.
        p_back = add_horizontal_tuning_triangle(p_back, p_tune, tune_x, tune_direction)
        n_back = add_horizontal_tuning_triangle(n_back, n_tune, tune_x, tune_direction)
        add_path(board, p_net, pcbnew.B_Cu, p_back)
        add_path(board, n_net, pcbnew.B_Cu, n_back)
        p_mid_via = (switch_x - 0.5, channel_y + 0.5) if p_mid_via is None else p_mid_via
        n_mid_via = (switch_x + 0.5, channel_y - 0.5) if n_mid_via is None else n_mid_via
        add_path(board, p_net, pcbnew.B_Cu, [p_back[-1], p_mid_via])
        add_path(board, n_net, pcbnew.B_Cu, [n_back[-1], n_mid_via])
        add_via(board, p_net, p_mid_via)
        add_via(board, n_net, n_mid_via)

        if fan_direct:
            # Over-constrained terminal: each net drops straight down its own
            # F.Cu column from its transition via.  The shared coupled fan
            # cannot be used here because the two B.Cu connectors have to stay
            # planar while the pads sit in the P-left / N-right order.
            fan_foot_y = p_fan_foot_y
            p_fan = [p_mid_via, (p_mid_via[0], fan_foot_y)]
            p_fan = add_vertical_tuning_triangle(
                p_fan, p_fan_tune, p_mid_via[1] + 0.6000, -1
            )
            add_path(
                board,
                p_net,
                pcbnew.F_Cu,
                p_fan + [(target_center_x - 0.5000, 32.4000)],
            )
            add_path(
                board,
                n_net,
                pcbnew.F_Cu,
                [
                    n_mid_via,
                    (n_mid_via[0], fan_foot_y),
                    (target_center_x + 0.5000, 32.4000),
                ],
            )
            return

        coupled_start_y = channel_y + 1.0
        p_coupled_start = (switch_x - d, coupled_start_y)
        n_coupled_start = (switch_x + d, coupled_start_y)
        add_path(board, p_net, pcbnew.F_Cu, [p_mid_via, p_coupled_start])
        add_path(board, n_net, pcbnew.F_Cu, [n_mid_via, n_coupled_start])

        front_centerline = [
            (switch_x, coupled_start_y),
            (switch_x, reorder_y - 0.4),
            (switch_x + 0.4, reorder_y),
            (target_center_x - 0.4, reorder_y),
            (target_center_x, reorder_y + 0.4),
            (target_center_x, 30.0000),
        ]
        p_front = offset_polyline(front_centerline, d)
        n_front = offset_polyline(front_centerline, -d)
        add_path(board, p_net, pcbnew.F_Cu, p_front)
        add_path(board, n_net, pcbnew.F_Cu, n_front)
        if end_layer == pcbnew.F_Cu:
            # PET* land directly on the F.Cu J1 B-row pads.
            add_path(
                board,
                p_net,
                pcbnew.F_Cu,
                [p_front[-1], (target_center_x - 0.5000, 32.4000)],
            )
            add_path(
                board,
                n_net,
                pcbnew.F_Cu,
                [n_front[-1], (target_center_x + 0.5000, 32.4000)],
            )
            return
        p_out_via = p_out_via or (target_center_x - 0.5, out_via_y)
        n_out_via = n_out_via or (target_center_x + 0.5, out_via_y)
        add_path(board, p_net, pcbnew.F_Cu, [p_front[-1], p_out_via])
        add_path(board, n_net, pcbnew.F_Cu, [n_front[-1], n_out_via])
        add_via(board, p_net, p_out_via, out_via_diameter)
        add_via(board, n_net, n_out_via, out_via_diameter)
        add_path(
            board,
            p_net,
            pcbnew.B_Cu,
            [p_out_via, (target_center_x - 0.5000, 32.4000)],
        )
        add_path(
            board,
            n_net,
            pcbnew.B_Cu,
            [n_out_via, (target_center_x + 0.5000, 32.4000)],
        )
        return
    if return_x is not None:
        if return_y is None:
            raise ValueError("return_y is required with return_x")
        centerline.extend(
            [
                (return_x - 0.4, channel_y),
                (return_x, channel_y + 0.4),
                (return_x, return_y - 0.4),
                (return_x - 0.4, return_y),
                (target_center_x + 0.4, return_y),
                (target_center_x, return_y + 0.4),
                (target_center_x, 31.8000),
            ]
        )
    elif fan_x is None:
        bend_start_x = target_center_x - 1.15
        centerline.extend(
            [
                (bend_start_x, channel_y),
                (target_center_x, channel_y + 1.15),
                (target_center_x, 31.8000),
            ]
        )
    else:
        centerline.extend([(fan_x, channel_y), (target_center_x, 31.8000)])
    p_points = add_horizontal_tuning_triangle(
        offset_polyline(centerline, d), p_tune, tune_x, tune_direction
    )
    n_points = add_horizontal_tuning_triangle(
        offset_polyline(centerline, -d), n_tune, tune_x, tune_direction
    )
    if end_layer == pcbnew.F_Cu:
        # Terminate on the J1 B-row F.Cu pads: run the long trunk on B.Cu, then
        # via up at the foot of the B-row pad column and finish on F.Cu.
        p_out_via = (target_center_x - 0.5000, 31.8000)
        n_out_via = (target_center_x + 0.5000, 31.8000)
        add_path(board, p_net, pcbnew.B_Cu, p_points + [p_out_via])
        add_path(board, n_net, pcbnew.B_Cu, n_points + [n_out_via])
        add_via(board, p_net, p_out_via, out_via_diameter)
        add_via(board, n_net, n_out_via, out_via_diameter)
        add_path(
            board,
            p_net,
            pcbnew.F_Cu,
            [p_out_via, (target_center_x - 0.5000, 32.4000)],
        )
        add_path(
            board,
            n_net,
            pcbnew.F_Cu,
            [n_out_via, (target_center_x + 0.5000, 32.4000)],
        )
        return
    add_path(board, p_net, pcbnew.B_Cu, p_points)
    add_path(board, n_net, pcbnew.B_Cu, n_points)
    add_path(
        board,
        p_net,
        pcbnew.B_Cu,
        [offset_polyline(centerline, d)[-1], (target_center_x - 0.5000, 32.4000)],
    )
    add_path(
        board,
        n_net,
        pcbnew.B_Cu,
        [offset_polyline(centerline, -d)[-1], (target_center_x + 0.5000, 32.4000)],
    )


def route_tx_all(board):
    # The source and edge-pad orders are reversed around the board boundary.
    # Staggered F.Cu crossover columns perform that permutation explicitly.
    # REFCLK_N's default output column (target_center_x + 0.5 = 63.65) is the
    # same column PET0_P descends through on F.Cu, and its via shorted PET0_P's
    # terminal at (63.995, 30.0)-(63.65, 32.4).  Both REFCLK output vias are
    # shifted one column left (1.0 mm apart, still one millimetre left of
    # PET0_P's via column) so the F.Cu terminals clear PET0_P.
    route_tx_pair(
        board,
        "REFCLK_P",
        "REFCLK_N",
        10.0000,
        63.1500,
        14.5000,
        7.5000,
        loop_up=True,
        radius=1.25,
        switch_x=33.0,
        reorder_y=23.8,
        p_out_via=(62.6000, 30.6),
        n_out_via=(63.3300, 30.6),
    )
    replace_horizontal_with_straight_bumps(
        board, "REFCLK_P", pcbnew.F_Cu, 52.0, 1.790
    )
    route_tx_pair(board, "PET0_P", "PET0_N", 11.5000, 64.1500, 17.2000, 13.3000, radius=0.9, switch_x=37.0, reorder_y=23.2, end_layer=pcbnew.F_Cu)
    route_tx_pair(board, "PET1_P", "PET1_N", 14.5000, 69.1500, 14.5000, 16.3000, radius=0.9, switch_x=41.0, reorder_y=22.6, end_layer=pcbnew.F_Cu)
    route_tx_pair(board, "PET2_P", "PET2_N", 17.5000, 73.1500, 14.5000, 19.3000, radius=0.9, switch_x=45.0, reorder_y=22.0, end_layer=pcbnew.F_Cu)
    # PET3 descends on B.Cu below PER3 rather than crossing the In1.Cu +12V
    # rail on F.Cu.  PER3 therefore owns the upper B.Cu band (channel_y 22.20)
    # and PET3 the lower one (22.89).  The pair rises to F.Cu at y=21.90/20.50
    # (p/n mid vias), then climbs to the B27/B28 pads.  The N-side transition
    # via sits 1.40 mm above the P-side one, so P carries a matching vertical
    # tuning bump to keep the pair skew-free.
    #
    # The F.Cu fan-out used to cross the In1.Cu +12V rail's 45-degree diagonal
    # (74.75,20.75)-(79.25,25.25), which left the pair without a continuous GND
    # reference (audit_reference_continuity.py, centerline 0.000).  On 2026-09-14
    # the rail was relocated to pass below the fan-out at y=19.50 (option 1 of
    # the former docs/design/REFERENCE_PLANE_CONTINUITY_EVALUATION.md, removed in
    # `fff14f2` — recover via
    # `git show fff14f2^:docs/design/REFERENCE_PLANE_CONTINUITY_EVALUATION.md`;
    # see tools/reroute_12v_clear_pet3_fanout.py), so the fan-out now references a
    # continuous In1.Cu GND pour.
    route_tx_pair(board, "PET3_P", "PET3_N", 20.5000, 77.1500, 14.5000, 22.2000, radius=0.9, tune_x=55.0, tune_direction=-1, switch_x=76.0, reorder_y=23.70, p_mid_via=(77.10, 21.90), n_mid_via=(77.65, 20.50), fan_direct=True, p_fan_tune=1.463400, p_fan_foot_y=30.0000, end_layer=pcbnew.F_Cu)


def route_tx_named(board, name):
    definitions = {
        "REFCLK": ("REFCLK_P", "REFCLK_N", 10.0000, 63.1500, 7.5000, 22.5000, False),
        "PER0": ("PER0_P", "PER0_N", 13.0000, 66.1500, 9.0000, 21.8000, False),
        "PER1": ("PER1_P", "PER1_N", 16.0000, 71.1500, 10.5000, 21.1000, False),
        "PER2": ("PER2_P", "PER2_N", 19.0000, 75.1500, 12.0000, 20.4000, False),
        "PER3": ("PER3_P", "PER3_N", 22.0000, 79.1500, 13.5000, 19.7000, True),
    }
    route_tx_pair(board, *definitions[name])


# pcbnew rewrites the physical stackup on every save and fills KiCad's built-in
# FR4 defaults (epsilon_r 4.5 / loss_tangent 0.02) into any prepreg that carries
# no explicit value.  The prepregs here are JLC04161H-3313.  JLCPCB publishes the
# dielectric constant of its prepreg styles (capabilities page "FR-4 Dielectric
# Constants" and the impedance-calculator page's table):
#   7628 prepreg 4.4 | 3313 prepreg 4.1 | 1080 prepreg 3.91 | 2116 prepreg 4.16
#   core 4.6 | solder mask CEr 3.8
# so the 3313 layers use 4.1 (the previous 3.91 was the 1080 value, corrected on
# 2026-09-15).  JLCPCB does not publish a loss tangent for 3313, so that field
# stays a CAD placeholder (0.018) and is flagged as unverified in
# docs/production/IMPEDANCE_REQUIREMENTS.md.  Those fields are restored
# explicitly after saving and the material string records the source.
PREPREG_EPSILON_R = "4.1"
PREPREG_LOSS_TANGENT = "0.018"
PREPREG_MATERIAL = "3313（εr=4.1 取自 JLC 官方介电常数表；loss 为非官方占位值，待板厂确认）"

_PREPREG_RE = re.compile(
    r'(?P<head>\(layer "dielectric \d+"\n'
    r'\s*\(type "prepreg"\)\n'
    r'\s*\(thickness [^)]*\)\n'
    r'\s*\(material ")[^"]*'
    r'(?P<mid1>"\)\n\s*\(epsilon_r )[0-9.]+'
    r'(?P<mid2>\)\n\s*\(loss_tangent )[0-9.]+'
    r'(?P<tail>\))'
)


def restore_prepreg_dielectrics(path):
    """Put the 1080-derived epsilon_r/loss_tangent back into the 3313 prepregs.

    pcbnew always writes its own defaults, so this runs after every save to keep
    the stackup record reproducible instead of silently drifting to 4.5 / 0.02.
    """
    text = Path(path).read_text(encoding="utf-8")
    text, replaced = _PREPREG_RE.subn(
        lambda m: "".join(
            (
                m.group("head"),
                PREPREG_MATERIAL,
                m.group("mid1"),
                PREPREG_EPSILON_R,
                m.group("mid2"),
                PREPREG_LOSS_TANGENT,
                m.group("tail"),
            )
        ),
        text,
    )
    if replaced == 0:
        raise RuntimeError(f"no prepreg dielectric block found in {path}")
    Path(path).write_text(text, encoding="utf-8")
    return replaced


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--pair",
        choices=(
            "PET0",
            "PET1",
            "PET2",
            "PET3",
            "RX_LOWER",
            "RX_1_TO_3",
            "RX_ALL",
            "RX_COMBINED",
            "REFCLK",
            "PER0",
            "PER1",
            "PER2",
            "PER3",
            "TX_ALL",
            "ALL_HIGH_SPEED",
        ),
        default="PET3",
    )
    parser.add_argument(
        "--keep-placement",
        action="store_true",
        help=(
            "Skip optimize_candidate_placement(). Use when regenerating the high-speed "
            "nets on a board that is already fully routed, so a later pass such as "
            "add_component_ccl_cups.py does not have its CCOMP1 placement reverted."
        ),
    )
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))
    leftover = [track for track in board.GetTracks() if net_of(track) in HIGH_SPEED_PAIR_NETS]
    if leftover:
        raise RuntimeError(
            f"Input board still contains {len(leftover)} tracks on high-speed nets "
            f"({sorted(net_of(track) for track in leftover)[:5]}); remove them first"
        )

    if not args.keep_placement:
        optimize_candidate_placement(board)

    rx_nets = set()
    if args.pair in ("PET0", "RX_ALL"):
        route_per0(board)
        rx_nets.update(("PET0_P", "PET0_N"))
    if args.pair in ("PET1", "RX_1_TO_3", "RX_ALL"):
        route_per1(board)
        rx_nets.update(("PET1_P", "PET1_N"))
    if args.pair in ("PET2", "RX_LOWER", "RX_1_TO_3", "RX_ALL"):
        route_per2(board)
        rx_nets.update(("PET2_P", "PET2_N"))
    if args.pair in ("PET3", "RX_LOWER", "RX_1_TO_3", "RX_ALL"):
        route_per3(board)
        rx_nets.update(("PET3_P", "PET3_N"))
    if rx_nets:
        shift_local_routes(board, rx_nets)
    if args.pair in ("RX_COMBINED", "ALL_HIGH_SPEED"):
        route_rx_combined(board)
    if args.pair in ("TX_ALL", "ALL_HIGH_SPEED"):
        route_tx_all(board)
    if args.pair in ("REFCLK", "PER0", "PER1", "PER2", "PER3"):
        route_tx_named(board, args.pair)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)
    restore_prepreg_dielectrics(args.output.resolve())


if __name__ == "__main__":
    main()
