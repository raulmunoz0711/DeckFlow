# NEW: Video and 3D grading — nominal geometry and actual captured textures.
from app.grading import encode_preview


def build_card_model(front, back):
    # Nominal dimensions, not measured physical thickness or depth.
    return {
        "width_mm": 63.0,
        "height_mm": 88.0,
        "thickness_mm": 0.3,
        "front_texture": encode_preview(front),
        "back_texture": encode_preview(back),
        "geometry_type": "nominal_textured_mesh",
        "edges_measured": False,
    }
