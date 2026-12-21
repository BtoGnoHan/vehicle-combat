"""Placeholder geometry built in code, so no model files are needed yet."""

from panda3d.core import (
    Geom,
    GeomNode,
    GeomTriangles,
    GeomVertexData,
    GeomVertexFormat,
    GeomVertexWriter,
    LineSegs,
    NodePath,
    Vec3,
    Vec4,
)

# Each face: (normal, four corners counter-clockwise when seen from outside).
# Corners are in "unit box" space (-1..1) and get scaled to the real size.
_FACES = (
    (Vec3(0, 0, 1), ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))),  # top
    (Vec3(0, 0, -1), ((-1, 1, -1), (1, 1, -1), (1, -1, -1), (-1, -1, -1))),  # bottom
    (Vec3(0, -1, 0), ((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1))),  # back (-Y)
    (Vec3(0, 1, 0), ((1, 1, -1), (-1, 1, -1), (-1, 1, 1), (1, 1, 1))),  # front (+Y)
    (Vec3(-1, 0, 0), ((-1, 1, -1), (-1, -1, -1), (-1, -1, 1), (-1, 1, 1))),  # left
    (Vec3(1, 0, 0), ((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1))),  # right
)


def make_box(name: str, size_x: float, size_y: float, size_z: float, color: Vec4) -> NodePath:
    """Create a solid box centred on its origin. Sizes are full width/length/height."""
    vdata = GeomVertexData(name, GeomVertexFormat.get_v3n3c4(), Geom.UH_static)
    vdata.set_num_rows(24)
    vertex = GeomVertexWriter(vdata, "vertex")
    normal = GeomVertexWriter(vdata, "normal")
    colour = GeomVertexWriter(vdata, "color")
    triangles = GeomTriangles(Geom.UH_static)

    half_x, half_y, half_z = size_x / 2.0, size_y / 2.0, size_z / 2.0
    for face_index, (face_normal, corners) in enumerate(_FACES):
        for corner_x, corner_y, corner_z in corners:
            vertex.add_data3(corner_x * half_x, corner_y * half_y, corner_z * half_z)
            normal.add_data3(face_normal)
            colour.add_data4(color)
        first = face_index * 4
        triangles.add_vertices(first, first + 1, first + 2)
        triangles.add_vertices(first, first + 2, first + 3)

    geom = Geom(vdata)
    geom.add_primitive(triangles)
    node = GeomNode(name)
    node.add_geom(geom)
    return NodePath(node)


def make_grid(name: str, half_count: int, spacing: float, color: Vec4) -> NodePath:
    """Create a flat line grid on the XY plane (helps you see movement)."""
    lines = LineSegs(name)
    lines.set_color(color)
    lines.set_thickness(1.0)
    extent = half_count * spacing
    for index in range(-half_count, half_count + 1):
        offset = index * spacing
        lines.move_to(offset, -extent, 0.0)
        lines.draw_to(offset, extent, 0.0)
        lines.move_to(-extent, offset, 0.0)
        lines.draw_to(extent, offset, 0.0)
    grid = NodePath(lines.create())
    grid.set_light_off()
    return grid


def make_axes(name: str, length: float) -> NodePath:
    """Create X (red), Y (green), Z (blue) axis lines at the origin."""
    lines = LineSegs(name)
    lines.set_thickness(3.0)
    lines.set_color(1.0, 0.2, 0.2, 1.0)
    lines.move_to(0.0, 0.0, 0.0)
    lines.draw_to(length, 0.0, 0.0)
    lines.set_color(0.2, 1.0, 0.2, 1.0)
    lines.move_to(0.0, 0.0, 0.0)
    lines.draw_to(0.0, length, 0.0)
    lines.set_color(0.3, 0.5, 1.0, 1.0)
    lines.move_to(0.0, 0.0, 0.0)
    lines.draw_to(0.0, 0.0, length)
    axes = NodePath(lines.create())
    axes.set_light_off()
    return axes
