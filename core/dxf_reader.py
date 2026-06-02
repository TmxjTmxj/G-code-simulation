"""DXF reader for supported two-dimensional drawing entities."""

from __future__ import annotations

from dataclasses import dataclass, field
from math import cos, radians, sin
from pathlib import Path

import ezdxf
from ezdxf import DXFError


@dataclass(frozen=True)
class DxfLine:
    """A two-dimensional DXF LINE entity."""

    start_x: float
    start_y: float
    end_x: float
    end_y: float


@dataclass(frozen=True)
class DxfCircle:
    """A two-dimensional DXF CIRCLE entity."""

    center_x: float
    center_y: float
    radius: float


@dataclass(frozen=True)
class DxfArc:
    """A two-dimensional DXF ARC entity."""

    center_x: float
    center_y: float
    radius: float
    start_angle: float
    end_angle: float


@dataclass(frozen=True)
class DxfPolyline:
    """A two-dimensional DXF LWPOLYLINE or POLYLINE entity."""

    points: list[tuple[float, float]]
    is_closed: bool


@dataclass(frozen=True)
class DxfReadResult:
    """Parsed DXF geometry and summary data for UI display."""

    lines: list[DxfLine] = field(default_factory=list)
    circles: list[DxfCircle] = field(default_factory=list)
    arcs: list[DxfArc] = field(default_factory=list)
    polylines: list[DxfPolyline] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def entity_count(self) -> int:
        """Return the total number of supported entities."""
        return len(self.lines) + len(self.circles) + len(self.arcs) + len(self.polylines)

    @property
    def bounds(self) -> tuple[float, float, float, float] | None:
        """Return drawing bounds as min_x, min_y, max_x, max_y."""
        points = self._bounds_points()
        if not points:
            return None
        xs = [point[0] for point in points]
        ys = [point[1] for point in points]
        return min(xs), min(ys), max(xs), max(ys)

    def summary(self) -> str:
        """Return a compact Chinese summary for the status bar."""
        return (
            f"LINE {len(self.lines)} 个，"
            f"CIRCLE {len(self.circles)} 个，"
            f"ARC {len(self.arcs)} 个，"
            f"POLYLINE {len(self.polylines)} 个"
        )

    def _bounds_points(self) -> list[tuple[float, float]]:
        """Collect representative points for drawing bounds."""
        points: list[tuple[float, float]] = []
        for line in self.lines:
            points.extend([(line.start_x, line.start_y), (line.end_x, line.end_y)])
        for circle in self.circles:
            points.extend(
                [
                    (circle.center_x - circle.radius, circle.center_y),
                    (circle.center_x + circle.radius, circle.center_y),
                    (circle.center_x, circle.center_y - circle.radius),
                    (circle.center_x, circle.center_y + circle.radius),
                ]
            )
        for arc in self.arcs:
            points.extend(self._arc_sample_points(arc))
        for polyline in self.polylines:
            points.extend(polyline.points)
        return points

    def _arc_sample_points(self, arc: DxfArc) -> list[tuple[float, float]]:
        """Sample an arc so bounds remain useful without heavy geometry."""
        start = arc.start_angle
        end = arc.end_angle
        if end < start:
            end += 360.0
        step_count = 24
        points: list[tuple[float, float]] = []
        for index in range(step_count + 1):
            angle = radians(start + (end - start) * index / step_count)
            points.append(
                (
                    arc.center_x + arc.radius * cos(angle),
                    arc.center_y + arc.radius * sin(angle),
                )
            )
        return points


class DxfReader:
    """Read supported DXF geometry with ezdxf."""

    def read(self, file_path: str | Path) -> DxfReadResult:
        """Read a DXF file and return supported two-dimensional geometry."""
        path = Path(file_path)
        try:
            document = ezdxf.readfile(path)
        except (OSError, IOError, DXFError) as exc:
            raise ValueError(f"无法读取DXF文件：{exc}") from exc

        result = DxfReadResult()
        lines: list[DxfLine] = []
        circles: list[DxfCircle] = []
        arcs: list[DxfArc] = []
        polylines: list[DxfPolyline] = []
        warnings: list[str] = []

        for entity in document.modelspace():
            dxftype = entity.dxftype()
            try:
                if dxftype == "LINE":
                    lines.append(self._read_line(entity))
                elif dxftype == "CIRCLE":
                    circles.append(self._read_circle(entity))
                elif dxftype == "ARC":
                    arcs.append(self._read_arc(entity))
                elif dxftype == "LWPOLYLINE":
                    polylines.append(self._read_lwpolyline(entity))
                elif dxftype == "POLYLINE":
                    polylines.append(self._read_polyline(entity))
            except (AttributeError, TypeError, ValueError) as exc:
                warnings.append(f"{dxftype} 图元读取失败：{exc}")

        return DxfReadResult(
            lines=lines,
            circles=circles,
            arcs=arcs,
            polylines=polylines,
            warnings=warnings,
        )

    def _read_line(self, entity: object) -> DxfLine:
        """Convert an ezdxf LINE entity to a DxfLine."""
        start = entity.dxf.start
        end = entity.dxf.end
        return DxfLine(float(start.x), float(start.y), float(end.x), float(end.y))

    def _read_circle(self, entity: object) -> DxfCircle:
        """Convert an ezdxf CIRCLE entity to a DxfCircle."""
        center = entity.dxf.center
        return DxfCircle(float(center.x), float(center.y), float(entity.dxf.radius))

    def _read_arc(self, entity: object) -> DxfArc:
        """Convert an ezdxf ARC entity to a DxfArc."""
        center = entity.dxf.center
        return DxfArc(
            center_x=float(center.x),
            center_y=float(center.y),
            radius=float(entity.dxf.radius),
            start_angle=float(entity.dxf.start_angle),
            end_angle=float(entity.dxf.end_angle),
        )

    def _read_lwpolyline(self, entity: object) -> DxfPolyline:
        """Convert an ezdxf LWPOLYLINE entity to a DxfPolyline."""
        points = [(float(x), float(y)) for x, y in entity.get_points("xy")]
        return DxfPolyline(points=points, is_closed=bool(entity.closed))

    def _read_polyline(self, entity: object) -> DxfPolyline:
        """Convert an ezdxf POLYLINE entity to a DxfPolyline."""
        points = [
            (float(vertex.dxf.location.x), float(vertex.dxf.location.y))
            for vertex in entity.vertices
        ]
        return DxfPolyline(points=points, is_closed=bool(entity.is_closed))
