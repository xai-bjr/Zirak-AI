import ctypes
import math
import os
import sys

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QWidget


CODE_ROLES = {
    "logic": (
        "Application logic",
        "Python",
        "Focus on correct, testable application logic and explain important edge cases.",
    ),
    "web_ui": (
        "Web UI",
        "TypeScript",
        "Focus on accessible, responsive UI components, clear state handling, and keyboard use.",
    ),
    "three_d": (
        "3D web scene",
        "JavaScript",
        "When code is appropriate, use Three.js for an interactive 3D scene with clear camera, lighting, and controls.",
    ),
    "desktop": (
        "Desktop application",
        "C#",
        "Focus on maintainable desktop application structure, user feedback, and safe error handling.",
    ),
    "performance": (
        "Native performance",
        "C++",
        "Focus on efficient, memory-safe native code and explain complexity and ownership.",
    ),
    "enterprise": (
        "Java services",
        "Java",
        "Focus on clear service boundaries, validation, and maintainable Java code.",
    ),
}

MODEL_ROLE_GUIDANCE = {
    "logic": "Prioritize correct, testable application logic and explain important edge cases.",
    "web_ui": "Prioritize accessible, responsive UI components, clear state handling, and keyboard use.",
    "three_d": "Use Three.js for interactive 3D scene examples, with clear camera, lighting, and controls.",
    "desktop": "Prioritize maintainable desktop application structure, user feedback, and safe error handling.",
    "performance": "Prioritize efficient, memory-safe native code and explain complexity and ownership.",
    "enterprise": "Prioritize clear service boundaries, validation, and maintainable Java code.",
}


def prompt_with_code_role(prompt: str, role: str) -> str:
    selected = CODE_ROLES.get(role)
    if selected is None:
        return prompt
    _, language, guidance = selected
    return (
        f"Code task profile: {guidance} Prefer idiomatic {language} when code is "
        "useful. This is guidance, not a requirement to change the user's request.\n\n"
        f"{prompt}"
    )


def detect_total_memory_bytes() -> int | None:
    if sys.platform == "win32":
        class MemoryStatusEx(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        status = MemoryStatusEx()
        status.dwLength = ctypes.sizeof(status)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return int(status.ullTotalPhys)
        return None
    try:
        page_size = os.sysconf("SC_PAGE_SIZE")
        page_count = os.sysconf("SC_PHYS_PAGES")
        return int(page_size * page_count)
    except (AttributeError, OSError, ValueError):
        return None


def format_model_size(size_bytes: int | None) -> str:
    if size_bytes is None or size_bytes < 0:
        return "Size not reported"
    if size_bytes >= 1024**3:
        return f"{size_bytes / 1024**3:.1f} GB"
    return f"{size_bytes / 1024**2:.0f} MB"


def model_hardware_guidance(size_bytes: int | None, memory_bytes: int | None) -> str:
    if size_bytes is None or size_bytes <= 0:
        return "Model size unavailable; actual speed depends on quantization and context length."
    if memory_bytes is None or memory_bytes <= 0:
        return "Check free RAM before loading; larger models and long contexts need more memory."
    ratio = size_bytes / memory_bytes
    if ratio <= 0.4:
        return "Likely a reasonable fit for detected system RAM; leave room for the OS and context."
    if ratio <= 0.7:
        return "May fit, but memory pressure or CPU/iGPU inference can make it slow; use a shorter context."
    return "Likely memory-heavy on this PC; try a smaller or more heavily quantized model."


class Scene3DWidget(QWidget):
    """Small dependency-free wireframe viewer with mouse orbit and zoom."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(420, 320)
        self.setObjectName("scene3d")
        self.shape = "Cube"
        self.yaw = -0.55
        self.pitch = 0.35
        self.zoom = 1.0
        self._last_pos: QPointF | None = None
        self._spinning = False
        self._timer = QTimer(self)
        self._timer.setInterval(32)
        self._timer.timeout.connect(self._spin)

    def set_shape(self, shape: str) -> None:
        if shape not in {"Cube", "Sphere", "Torus"}:
            raise ValueError(f"Unsupported 3D preview shape: {shape}")
        self.shape = shape
        self.update()

    def set_spinning(self, enabled: bool) -> None:
        self._spinning = enabled
        if enabled:
            self._timer.start()
        else:
            self._timer.stop()

    def reset_camera(self) -> None:
        self.yaw = -0.55
        self.pitch = 0.35
        self.zoom = 1.0
        self.update()

    def _spin(self) -> None:
        self.yaw += 0.012
        self.update()

    def _mesh(self) -> tuple[list[tuple[float, float, float]], list[tuple[int, int]]]:
        vertices: list[tuple[float, float, float]] = []
        edges: list[tuple[int, int]] = []
        if self.shape == "Cube":
            vertices = [
                (x, y, z)
                for z in (-1.0, 1.0)
                for y in (-1.0, 1.0)
                for x in (-1.0, 1.0)
            ]
            for first in range(8):
                for axis in (1, 2, 4):
                    second = first ^ axis
                    if first < second:
                        edges.append((first, second))
        elif self.shape == "Sphere":
            rings, segments = 10, 20
            for ring in range(rings + 1):
                latitude = -math.pi / 2 + math.pi * ring / rings
                for segment in range(segments):
                    longitude = math.tau * segment / segments
                    vertices.append(
                        (
                            math.cos(latitude) * math.cos(longitude),
                            math.cos(latitude) * math.sin(longitude),
                            math.sin(latitude),
                        )
                    )
            for ring in range(rings + 1):
                for segment in range(segments):
                    current = ring * segments + segment
                    next_segment = ring * segments + (segment + 1) % segments
                    edges.append((current, next_segment))
                    if ring < rings:
                        edges.append((current, current + segments))
        else:
            major_steps, minor_steps = 32, 10
            for major in range(major_steps):
                angle = math.tau * major / major_steps
                for minor in range(minor_steps):
                    tube_angle = math.tau * minor / minor_steps
                    radius = 0.64 + 0.3 * math.cos(tube_angle)
                    vertices.append(
                        (
                            radius * math.cos(angle),
                            radius * math.sin(angle),
                            0.3 * math.sin(tube_angle),
                        )
                    )
            for major in range(major_steps):
                for minor in range(minor_steps):
                    current = major * minor_steps + minor
                    edges.append(
                        (current, major * minor_steps + (minor + 1) % minor_steps)
                    )
                    edges.append(
                        (current, ((major + 1) % major_steps) * minor_steps + minor)
                    )
        return vertices, edges

    def _project(self, vertex: tuple[float, float, float]) -> tuple[QPointF, float]:
        x, y, z = vertex
        cy, sy = math.cos(self.yaw), math.sin(self.yaw)
        cp, sp = math.cos(self.pitch), math.sin(self.pitch)
        rotated_x = x * cy - y * sy
        rotated_y = (x * sy + y * cy) * cp - z * sp
        depth = (x * sy + y * cy) * sp + z * cp
        scale = min(self.width(), self.height()) * 0.29 * self.zoom
        perspective = 3.8 / (3.8 - depth * 0.12)
        center = QPointF(self.width() * 0.5, self.height() * 0.48)
        return (
            QPointF(
                center.x() + rotated_x * scale * perspective,
                center.y() - rotated_y * scale * perspective,
            ),
            depth,
        )

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        gradient = QLinearGradient(0, 0, self.width(), self.height())
        gradient.setColorAt(0, QColor("#101627"))
        gradient.setColorAt(1, QColor("#191332"))
        painter.fillRect(self.rect(), QBrush(gradient))

        center_x, floor_y = self.width() / 2, self.height() * 0.76
        grid_pen = QPen(QColor("#26304b"), 1)
        painter.setPen(grid_pen)
        for offset in range(-5, 6):
            painter.drawLine(
                QPointF(center_x + offset * self.width() * 0.14, floor_y),
                QPointF(center_x + offset * self.width() * 0.36, self.height()),
            )
        for row in range(6):
            y = floor_y + row * row * self.height() * 0.008
            painter.drawLine(0, int(y), self.width(), int(y))

        vertices, edges = self._mesh()
        projected = [self._project(vertex) for vertex in vertices]
        for axis, color in (
            ((1.55, 0, 0), QColor("#ff668a")),
            ((0, 1.55, 0), QColor("#53e5b3")),
            ((0, 0, 1.55), QColor("#60a5fa")),
        ):
            start, _ = self._project((0, 0, 0))
            end, _ = self._project(axis)
            painter.setPen(QPen(color, 2))
            painter.drawLine(start, end)

        for first, second in sorted(
            edges, key=lambda edge: (projected[edge[0]][1] + projected[edge[1]][1]) / 2
        ):
            depth = (projected[first][1] + projected[second][1]) / 2
            alpha = max(80, min(235, int(150 + depth * 45)))
            painter.setPen(QPen(QColor(132, 117, 255, alpha), 1.25))
            painter.drawLine(projected[first][0], projected[second][0])

        painter.setPen(QColor("#aeb6d1"))
        painter.drawText(18, 28, f"{self.shape}  ·  drag to orbit  ·  wheel to zoom")
        painter.end()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._last_pos = event.position()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._last_pos is not None:
            delta = event.position() - self._last_pos
            self.yaw += delta.x() * 0.009
            self.pitch = max(-1.35, min(1.35, self.pitch + delta.y() * 0.009))
            self._last_pos = event.position()
            self.update()
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._last_pos = None
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event) -> None:
        self.zoom = max(0.55, min(1.8, self.zoom + event.angleDelta().y() / 1200))
        self.update()
        event.accept()
