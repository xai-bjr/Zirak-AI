import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

from zirak_ai_professional.studio import (
    CODE_ROLES,
    Scene3DWidget,
    detect_total_memory_bytes,
    format_model_size,
    model_hardware_guidance,
    prompt_with_code_role,
)


def test_code_roles_add_task_specific_guidance_without_changing_user_request():
    original = "Build a settings panel."
    for role, (_title, language, _guidance) in CODE_ROLES.items():
        prepared = prompt_with_code_role(original, role)
        assert original in prepared
        assert language in prepared
        assert "Code task profile" in prepared

    assert prompt_with_code_role(original, "unknown") == original


def test_scene_preview_renders_supported_3d_meshes_and_resets():
    app = QApplication.instance() or QApplication([])
    scene = Scene3DWidget()
    scene.resize(520, 360)
    for shape in ("Cube", "Sphere", "Torus"):
        scene.set_shape(shape)
        vertices, edges = scene._mesh()
        assert vertices
        assert edges
        assert scene._project(vertices[0])[0].isNull() is False

        image = QImage(scene.size(), QImage.Format.Format_ARGB32)
        image.fill(0)
        scene.render(image)
        assert image.pixelColor(20, 20).alpha() == 255

    scene.yaw = 2.4
    scene.zoom = 1.7
    scene.reset_camera()
    assert scene.yaw == -0.55
    assert scene.zoom == 1.0
    scene.set_spinning(True)
    assert scene._timer.isActive()
    scene.set_spinning(False)
    assert not scene._timer.isActive()
    scene.close()
    app.processEvents()


def test_model_size_and_hardware_guidance_are_cautious():
    assert format_model_size(1024**3) == "1.0 GB"
    assert format_model_size(None) == "Size not reported"
    assert "reasonable fit" in model_hardware_guidance(2, 8)
    assert "memory pressure" in model_hardware_guidance(5, 8)
    assert "memory-heavy" in model_hardware_guidance(9, 8)
    assert "context length" in model_hardware_guidance(None, 8)
    assert detect_total_memory_bytes() is None or detect_total_memory_bytes() > 0
