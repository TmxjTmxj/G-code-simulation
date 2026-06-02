"""G0/G1/G2/G3 two-dimensional path simulation engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from math import atan2, cos, hypot, pi, sin

from core.gcode_parser import GCodeCommand, GCodeParseResult


@dataclass(frozen=True)
class MachinePosition:
    """Current machine position in millimeters."""

    x: float = 0.0
    y: float = 0.0
    z: float = 0.0


@dataclass(frozen=True)
class ToolpathSegment:
    """A drawable two-dimensional linear or circular path segment."""

    start_x: float
    start_y: float
    end_x: float
    end_y: float
    move_type: str
    line_number: int
    raw_line: str
    points: list[tuple[float, float]] = field(default_factory=list)
    arc_length: float | None = None

    @property
    def length(self) -> float:
        """Return the display-plane length of this segment in millimeters."""
        if self.arc_length is not None:
            return self.arc_length
        return hypot(self.end_x - self.start_x, self.end_y - self.start_y)


@dataclass(frozen=True)
class SimulationResult:
    """Computed G-code simulation data used by the GUI and canvas."""

    segments: list[ToolpathSegment] = field(default_factory=list)
    final_position: MachinePosition = field(default_factory=MachinePosition)
    total_path_length: float = 0.0
    plane: str = "XY"


class GCodeSimulator:
    """Convert parsed motion commands into drawable two-dimensional path segments."""

    def simulate(self, parse_result: GCodeParseResult, plane: str = "XY") -> SimulationResult:
        """Generate drawable line segments from a parsed G-code result."""
        position = MachinePosition()
        segments: list[ToolpathSegment] = []
        normalized_plane = "XZ" if plane == "XZ" else "XY"

        for command in parse_result.commands:
            if command.command not in {"G0", "G1", "G2", "G3"}:
                continue

            next_position = self._next_position(position, command)
            if command.command in {"G2", "G3"}:
                arc_segment = self._arc_segment(position, next_position, command, normalized_plane)
                if arc_segment is not None:
                    segments.append(arc_segment)
            elif self._has_plane_motion(position, next_position, normalized_plane):
                segments.append(
                    ToolpathSegment(
                        start_x=position.x,
                        start_y=self._display_y(position, normalized_plane),
                        end_x=next_position.x,
                        end_y=self._display_y(next_position, normalized_plane),
                        move_type=command.move_type,
                        line_number=command.line_number,
                        raw_line=command.raw_line,
                    )
                )
            position = next_position

        return SimulationResult(
            segments=segments,
            final_position=position,
            total_path_length=sum(segment.length for segment in segments),
            plane=normalized_plane,
        )

    def reset(self) -> SimulationResult:
        """Return an empty simulation result at the machine origin."""
        return SimulationResult()

    def _next_position(self, position: MachinePosition, command: GCodeCommand) -> MachinePosition:
        """Apply absolute G90-style coordinates, inheriting omitted axes."""
        return MachinePosition(
            x=command.x if command.x is not None else position.x,
            y=command.y if command.y is not None else position.y,
            z=command.z if command.z is not None else position.z,
        )

    def _has_plane_motion(self, start: MachinePosition, end: MachinePosition, plane: str) -> bool:
        """Return whether the command creates a visible segment in the selected plane."""
        if plane == "XZ":
            return start.x != end.x or start.z != end.z
        return start.x != end.x or start.y != end.y

    def _display_y(self, position: MachinePosition, plane: str) -> float:
        """Map machine position to the vertical plot coordinate."""
        return position.z if plane == "XZ" else position.y

    def _arc_segment(
        self,
        start: MachinePosition,
        end: MachinePosition,
        command: GCodeCommand,
        plane: str,
    ) -> ToolpathSegment | None:
        """Convert one G2/G3 command into sampled display points and arc length."""
        if command.i is None:
            return None
        if plane == "XZ":
            if command.k is None:
                return None
            center_x = start.x + command.i
            center_y = start.z + command.k
            start_y = start.z
            end_y = end.z
        else:
            if command.j is None:
                return None
            center_x = start.x + command.i
            center_y = start.y + command.j
            start_y = start.y
            end_y = end.y

        radius = hypot(start.x - center_x, start_y - center_y)
        if radius <= 0:
            return None

        clockwise = command.command == "G2"
        sampled_points, sweep = self._sample_arc_points(
            start_x=start.x,
            start_y=start_y,
            end_x=end.x,
            end_y=end_y,
            center_x=center_x,
            center_y=center_y,
            radius=radius,
            clockwise=clockwise,
        )
        return ToolpathSegment(
            start_x=start.x,
            start_y=start_y,
            end_x=end.x,
            end_y=end_y,
            move_type=command.move_type,
            line_number=command.line_number,
            raw_line=command.raw_line,
            points=sampled_points,
            arc_length=radius * sweep,
        )

    def _sample_arc_points(
        self,
        start_x: float,
        start_y: float,
        end_x: float,
        end_y: float,
        center_x: float,
        center_y: float,
        radius: float,
        clockwise: bool,
    ) -> tuple[list[tuple[float, float]], float]:
        """Sample a clockwise or counter-clockwise arc, correctly handling 0-degree wrap."""
        start_angle = atan2(start_y - center_y, start_x - center_x)
        end_angle = atan2(end_y - center_y, end_x - center_x)
        if clockwise:
            sweep = start_angle - end_angle
            if sweep <= 0:
                sweep += 2 * pi
            signed_sweep = -sweep
        else:
            sweep = end_angle - start_angle
            if sweep <= 0:
                sweep += 2 * pi
            signed_sweep = sweep

        steps = max(16, int(sweep / (pi / 36)))
        points: list[tuple[float, float]] = []
        for index in range(steps + 1):
            angle = start_angle + signed_sweep * index / steps
            points.append((center_x + radius * cos(angle), center_y + radius * sin(angle)))
        return points, sweep
