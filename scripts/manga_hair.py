"""
Blender 脚本：将 Ready Player Me 模型的头发替换为漫画风格尖刺头发
用法: blender --background --python manga_hair.py
"""
import bpy
import bmesh
import math
from mathutils import Vector
import os

INPUT_GLB = r'D:\ai-guide-system\frontend\public\assets\avatar\avatar.glb'
OUTPUT_GLB = INPUT_GLB  # 覆盖原文件

HEAD_TOP_Z = 1.750
HEAD_CENTER_XY = (0.0, -0.06)
SPIKE_ROWS = 10
SPIKE_COLS = 12

# ── 1. 导入原模型 ──
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=INPUT_GLB)

# ── 2. 定位头发和头部 ──
orig_hair = bpy.data.objects.get('Wolf3D_Hair')
head_obj = bpy.data.objects.get('Wolf3D_Head')
if not orig_hair or not head_obj:
    print("ERROR: 找不到头发或头部对象")
    import sys; sys.exit(1)

head_co = head_obj.data.vertices[0].co.copy()
print(f"头部参考点: {head_co}")

# ── 3. 收集骨骼信息 ──
armature = None
for obj in bpy.data.objects:
    if obj.type == 'ARMATURE':
        armature = obj
        break

# ── 4. 删除原头发 ──
hair_mat = orig_hair.data.materials[0] if orig_hair.data.materials else None
mesh_data = orig_hair.data
bpy.data.objects.remove(orig_hair, do_unlink=True)
bpy.data.meshes.remove(mesh_data)
print("已删除原头发")

# ── 5. 创建漫画风格头发 ──
bm = bmesh.new()

rows = SPIKE_ROWS
cols = SPIKE_COLS
verts_grid = []

for r in range(rows + 1):
    row = []
    for c in range(cols):
        # 从头顶往下分布，包裹头部两侧和后方
        t = r / rows  # 0 = 头顶, 1 = 下方
        angle = (c / cols) * 2 * math.pi

        if t < 0.25:
            # 头顶区域：圆形覆盖
            radius = t * 0.13
        elif t < 0.6:
            # 中上部：开始覆盖侧面
            radius = 0.033 + (t - 0.25) * 0.23
        else:
            # 下部：最大覆盖，向后延伸
            radius = 0.115 + (t - 0.6) * 0.06

        x = head_co.x + math.cos(angle) * radius * 0.95
        y = head_co.y + math.sin(angle) * radius * 1.05

        # 高度从头顶往下
        if t < 0.2:
            z = HEAD_TOP_Z + 0.012 - t * 0.03
        elif t < 0.5:
            z = HEAD_TOP_Z - 0.006 - (t - 0.2) * 0.35
        else:
            z = HEAD_TOP_Z - 0.111 - (t - 0.5) * 0.50

        row.append(bm.verts.new((x, y, z)))
    verts_grid.append(row)

bm.verts.ensure_lookup_table()

# 生成面（网格连接）
for r in range(rows):
    for c in range(cols):
        c_next = (c + 1) % cols
        if r + 1 <= rows:
            try:
                bm.faces.new([
                    verts_grid[r][c],
                    verts_grid[r][c_next],
                    verts_grid[r + 1][c_next],
                    verts_grid[r + 1][c]
                ])
            except:
                pass

# 顶部封口
top_center = bm.verts.new((head_co.x, head_co.y, HEAD_TOP_Z + 0.018))
bm.verts.ensure_lookup_table()
for c in range(cols):
    c_next = (c + 1) % cols
    try:
        bm.faces.new([top_center, verts_grid[0][c_next], verts_grid[0][c]])
    except:
        pass

# 底部封口
for c in range(cols):
    c_next = (c + 1) % cols
    try:
        bm.faces.new([verts_grid[rows][c], verts_grid[rows][c_next]])
    except:
        pass

mesh = bpy.data.meshes.new('MangaHair')
bm.to_mesh(mesh)
bm.free()

hair_obj = bpy.data.objects.new('Wolf3D_Hair', mesh)
bpy.context.collection.objects.link(hair_obj)
bpy.context.view_layer.objects.active = hair_obj

# 光滑着色
bpy.ops.object.select_all(action='DESELECT')
hair_obj.select_set(True)
bpy.ops.object.shade_smooth()

# ── 6. 复制原头发的顶点组 + 绑定权重 ──
if head_obj.vertex_groups:
    for vg in head_obj.vertex_groups:
        hair_obj.vertex_groups.new(name=vg.name)
    # 将所有顶点绑定到 Head 骨骼，权重 1.0
    head_vg = hair_obj.vertex_groups.get('Head')
    if head_vg:
        all_indices = [v.index for v in mesh.vertices]
        head_vg.add(all_indices, 1.0, 'REPLACE')
    # Spine2 也给一点权重，防止交界处穿模
    spine_vg = hair_obj.vertex_groups.get('Spine2')
    if spine_vg:
        bottom_verts = [v.index for v in mesh.vertices if v.co.z < HEAD_TOP_Z - 0.35]
        spine_vg.add(bottom_verts, 0.3, 'ADD')

# ── 7. 材质 ──
mat = bpy.data.materials.new(name='Wolf3D_Hair')
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get('Principled BSDF')
if bsdf:
    bsdf.inputs['Base Color'].default_value = (0.06, 0.02, 0.01, 1)  # 深棕黑
    bsdf.inputs['Roughness'].default_value = 0.35
    if 'Metallic' in bsdf.inputs:
        bsdf.inputs['Metallic'].default_value = 0.08

mesh.materials.clear()
mesh.materials.append(mat)

# ── 8. 添加 Clouds 纹理做 Displace → 尖刺效果 ──
tex = bpy.data.textures.new('MangaHairTex', type='CLOUDS')
tex.noise_scale = 0.28
tex.noise_depth = 4
tex.noise_type = 'HARD_NOISE'

mod = hair_obj.modifiers.new('Spiky', 'DISPLACE')
mod.texture = tex
mod.direction = 'Z'
mod.strength = 0.055
mod.mid_level = 0.18

# ── 9. 绑定到骨骼 ──
if armature:
    hair_obj.parent = armature
    # 复制头部的 Armature modifier
    for src_mod in head_obj.modifiers:
        if src_mod.type == 'ARMATURE':
            new_mod = hair_obj.modifiers.new('Armature', 'ARMATURE')
            new_mod.object = armature
            break

# ── 10. 导出 ──
bpy.ops.export_scene.gltf(
    filepath=OUTPUT_GLB,
    export_format='GLB',
    export_animations=True,
)

print(f"✓ 漫画风格头发已导出: {OUTPUT_GLB}")
print(f"  顶点: {len(mesh.vertices)}, 面: {len(mesh.polygons)}")
