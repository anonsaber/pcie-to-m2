#!/usr/bin/env python3
"""Find a reference-clear two-inner-layer route for the 12 V trunk."""

from pathlib import Path
import argparse
import heapq
import math
import sys

KICAD_SITE = Path(
    "/Applications/KiCad/KiCad.app/Contents/Frameworks/"
    "Python.framework/Versions/3.9/lib/python3.9/site-packages"
)
sys.path.insert(0, str(KICAD_SITE))

import pcbnew  # noqa: E402
from kicad_net_names import find_net, net_of


STEP_MM = 0.25
TRACK_WIDTH_MM = 0.80
CLEARANCE_MM = 0.20
EDGE_MARGIN_MM = TRACK_WIDTH_MM / 2 + CLEARANCE_MM
VIA_DIAMETER_MM = 0.80
VIA_DRILL_MM = 0.40
VIA_COST_MM = 5.0
TURN_COST_MM = 0.75

LAYERS = (pcbnew.In1_Cu, pcbnew.In2_Cu)
ADJACENT_HIGH_SPEED = {
    pcbnew.In1_Cu: pcbnew.F_Cu,
    pcbnew.In2_Cu: pcbnew.B_Cu,
}
HIGH_SPEED_PREFIXES = ("PER", "PET", "REFCLK")


def mm_point(x_mm, y_mm):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x_mm), pcbnew.FromMM(y_mm))


def xy(point):
    return (pcbnew.ToMM(point.x), pcbnew.ToMM(point.y))


def point_segment_distance(point, start, end):
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    length_squared = dx * dx + dy * dy
    if length_squared == 0:
        return math.dist(point, start)
    ratio = max(
        0.0,
        min(
            1.0,
            ((point[0] - start[0]) * dx + (point[1] - start[1]) * dy)
            / length_squared,
        ),
    )
    projection = (start[0] + ratio * dx, start[1] + ratio * dy)
    return math.dist(point, projection)


def grid_point(ix, iy):
    return (ix * STEP_MM, iy * STEP_MM)


def rasterize_segment(blocked, layer_index, start, end, radius):
    min_x = max(0, math.floor((min(start[0], end[0]) - radius) / STEP_MM))
    max_x = math.ceil((max(start[0], end[0]) + radius) / STEP_MM)
    min_y = max(0, math.floor((min(start[1], end[1]) - radius) / STEP_MM))
    max_y = math.ceil((max(start[1], end[1]) + radius) / STEP_MM)
    for ix in range(min_x, max_x + 1):
        for iy in range(min_y, max_y + 1):
            if point_segment_distance(grid_point(ix, iy), start, end) < radius:
                blocked[layer_index].add((ix, iy))


def rasterize_circle(blocked, center, radius, layers=(0, 1)):
    min_x = max(0, math.floor((center[0] - radius) / STEP_MM))
    max_x = math.ceil((center[0] + radius) / STEP_MM)
    min_y = max(0, math.floor((center[1] - radius) / STEP_MM))
    max_y = math.ceil((center[1] + radius) / STEP_MM)
    for ix in range(min_x, max_x + 1):
        for iy in range(min_y, max_y + 1):
            if math.dist(grid_point(ix, iy), center) < radius:
                for layer_index in layers:
                    blocked[layer_index].add((ix, iy))


def inside_with_margin(outline, position):
    offsets = (
        (0.0, 0.0),
        (EDGE_MARGIN_MM, 0.0),
        (-EDGE_MARGIN_MM, 0.0),
        (0.0, EDGE_MARGIN_MM),
        (0.0, -EDGE_MARGIN_MM),
        (EDGE_MARGIN_MM * 0.707, EDGE_MARGIN_MM * 0.707),
        (-EDGE_MARGIN_MM * 0.707, EDGE_MARGIN_MM * 0.707),
        (EDGE_MARGIN_MM * 0.707, -EDGE_MARGIN_MM * 0.707),
        (-EDGE_MARGIN_MM * 0.707, -EDGE_MARGIN_MM * 0.707),
    )
    return all(outline.Contains(mm_point(position[0] + dx, position[1] + dy)) for dx, dy in offsets)


def build_blocked(board):
    blocked = (set(), set())
    via_blocked = set()
    outline = pcbnew.SHAPE_POLY_SET()
    if not board.GetBoardPolygonOutlines(outline, False):
        raise RuntimeError("Unable to build board outline")

    bounds = board.GetBoardEdgesBoundingBox()
    max_ix = math.ceil(pcbnew.ToMM(bounds.GetRight()) / STEP_MM)
    max_iy = math.ceil(pcbnew.ToMM(bounds.GetBottom()) / STEP_MM)
    for ix in range(max_ix + 1):
        for iy in range(max_iy + 1):
            if not inside_with_margin(outline, grid_point(ix, iy)):
                blocked[0].add((ix, iy))
                blocked[1].add((ix, iy))

    for item in board.Tracks():
        if net_of(item) == "+12V":
            continue
        if isinstance(item, pcbnew.PCB_VIA):
            radius = VIA_DIAMETER_MM / 2 + pcbnew.ToMM(item.GetWidth(pcbnew.F_Cu)) / 2 + CLEARANCE_MM
            rasterize_circle(blocked, xy(item.GetPosition()), radius)
            continue

        if item.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu):
            via_radius = VIA_DIAMETER_MM / 2 + pcbnew.ToMM(item.GetWidth()) / 2 + CLEARANCE_MM
            rasterize_segment((via_blocked,), 0, xy(item.GetStart()), xy(item.GetEnd()), via_radius)

        for layer_index, layer in enumerate(LAYERS):
            if item.GetLayer() == layer:
                radius = TRACK_WIDTH_MM / 2 + pcbnew.ToMM(item.GetWidth()) / 2 + CLEARANCE_MM
                rasterize_segment(blocked, layer_index, xy(item.GetStart()), xy(item.GetEnd()), radius)

            if (
                item.GetLayer() == ADJACENT_HIGH_SPEED[layer]
                and net_of(item).startswith(HIGH_SPEED_PREFIXES)
            ):
                radius = TRACK_WIDTH_MM / 2 + pcbnew.ToMM(item.GetWidth()) / 2 + CLEARANCE_MM
                rasterize_segment(blocked, layer_index, xy(item.GetStart()), xy(item.GetEnd()), radius)

    for footprint in board.GetFootprints():
        for pad in footprint.Pads():
            drill = max(pcbnew.ToMM(pad.GetDrillSize().x), pcbnew.ToMM(pad.GetDrillSize().y))
            if drill <= 0:
                continue
            radius = TRACK_WIDTH_MM / 2 + max(drill / 2, 0.30) + CLEARANCE_MM
            rasterize_circle(blocked, xy(pad.GetPosition()), radius)

    return blocked, via_blocked, outline


def nearest_grid(position):
    return (round(position[0] / STEP_MM), round(position[1] / STEP_MM))


def find_path(blocked, via_blocked, start_position, goal_position):
    start_xy = nearest_grid(start_position)
    goal_xy = nearest_grid(goal_position)
    starts = [(start_xy[0], start_xy[1], layer, 8) for layer in (0, 1)]
    goals = {(goal_xy[0], goal_xy[1], layer) for layer in (0, 1)}

    for x, y, layer, _ in starts:
        blocked[layer].discard((x, y))
    for x, y, layer in goals:
        blocked[layer].discard((x, y))

    queue = []
    distance = {}
    parent = {}
    for state in starts:
        distance[state] = 0.0
        heuristic = math.dist(state[:2], goal_xy) * STEP_MM
        heapq.heappush(queue, (heuristic, 0.0, state))

    directions = (
        (-1, 0, STEP_MM),
        (1, 0, STEP_MM),
        (0, -1, STEP_MM),
        (0, 1, STEP_MM),
        (-1, -1, STEP_MM * math.sqrt(2)),
        (-1, 1, STEP_MM * math.sqrt(2)),
        (1, -1, STEP_MM * math.sqrt(2)),
        (1, 1, STEP_MM * math.sqrt(2)),
    )

    found = None
    while queue:
        _, current_cost, current = heapq.heappop(queue)
        if current_cost != distance.get(current):
            continue
        if current[:3] in goals:
            found = current
            break

        x, y, layer, previous_direction = current
        for direction_index, (dx, dy, move_cost) in enumerate(directions):
            neighbor = (x + dx, y + dy, layer, direction_index)
            if (neighbor[0], neighbor[1]) in blocked[layer]:
                continue
            turn_cost = (
                TURN_COST_MM
                if previous_direction != 8 and previous_direction != direction_index
                else 0.0
            )
            new_cost = current_cost + move_cost + turn_cost
            if new_cost < distance.get(neighbor, float("inf")):
                distance[neighbor] = new_cost
                parent[neighbor] = current
                heuristic = math.dist(neighbor[:2], goal_xy) * STEP_MM
                heapq.heappush(queue, (new_cost + heuristic, new_cost, neighbor))

        other = 1 - layer
        via_neighbor = (x, y, other, previous_direction)
        if (x, y) not in blocked[other] and (x, y) not in via_blocked:
            new_cost = current_cost + VIA_COST_MM
            if new_cost < distance.get(via_neighbor, float("inf")):
                distance[via_neighbor] = new_cost
                parent[via_neighbor] = current
                heuristic = math.dist(via_neighbor[:2], goal_xy) * STEP_MM
                heapq.heappush(queue, (new_cost + heuristic, new_cost, via_neighbor))

    if found is None:
        raise RuntimeError("No two-layer reference-clear route found")

    path = [found]
    while path[-1] not in starts:
        path.append(parent[path[-1]])
    path.reverse()
    return path


def simplify_path(path):
    result = [path[0]]
    previous_direction = None
    for previous, current in zip(path, path[1:]):
        direction = (
            current[0] - previous[0],
            current[1] - previous[1],
            current[2] - previous[2],
        )
        if previous_direction is not None and direction != previous_direction:
            result.append(previous)
        previous_direction = direction
    result.append(path[-1])
    return result


def add_track(board, net, start, end, layer):
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(mm_point(*start))
    track.SetEnd(mm_point(*end))
    track.SetWidth(pcbnew.FromMM(TRACK_WIDTH_MM))
    track.SetLayer(layer)
    track.SetNet(net)
    board.Add(track)


def add_via(board, net, position):
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(mm_point(*position))
    via.SetWidth(pcbnew.FromMM(VIA_DIAMETER_MM))
    via.SetDrill(pcbnew.FromMM(VIA_DRILL_MM))
    via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    via.SetNet(net)
    board.Add(via)


def apply_path(board, path, start_position, goal_position):
    net = find_net(board, "+12V")
    if net is None:
        raise RuntimeError("Missing +12V net")
    for item in list(board.Tracks()):
        if (
            not isinstance(item, pcbnew.PCB_VIA)
            and net_of(item) == "+12V"
            and item.GetLayer() in LAYERS
        ):
            board.Delete(item)

    simplified = simplify_path(path)
    first = grid_point(simplified[0][0], simplified[0][1])
    add_track(board, net, start_position, first, LAYERS[simplified[0][2]])
    for first_state, second_state in zip(simplified, simplified[1:]):
        position = grid_point(first_state[0], first_state[1])
        next_position = grid_point(second_state[0], second_state[1])
        if first_state[2] != second_state[2]:
            add_via(board, net, position)
        else:
            add_track(board, net, position, next_position, LAYERS[first_state[2]])
    last = grid_point(simplified[-1][0], simplified[-1][1])
    add_track(board, net, last, goal_position, LAYERS[simplified[-1][2]])
    return simplified


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()

    board = pcbnew.LoadBoard(str(args.input.resolve()))
    start = (50.65, 28.50)
    goal = (1.95, 20.40)
    blocked, via_blocked, _ = build_blocked(board)
    path = find_path(blocked, via_blocked, start, goal)
    simplified = apply_path(board, path, start, goal)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pcbnew.SaveBoard(str(args.output.resolve()), board)

    report = [
        "# 12 V Inner-Layer Search",
        "",
        f"Grid: {STEP_MM:.2f} mm; track width: {TRACK_WIDTH_MM:.2f} mm.",
        f"Raw nodes: {len(path)}; simplified vertices: {len(simplified)}.",
        "",
    ]
    report.extend(
        f"- {board.GetLayerName(LAYERS[state[2]])}: "
        f"({state[0] * STEP_MM:.2f}, {state[1] * STEP_MM:.2f})"
        for state in simplified
    )
    report_text = "\n".join(report) + "\n"
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report_text)
    print(report_text, end="")


if __name__ == "__main__":
    main()
