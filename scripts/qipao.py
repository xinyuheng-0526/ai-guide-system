"""
Blender 脚本：将上下装合并改造为旗袍样式
用法: blender --background --python qipao.py
"""
import bpy
import bmesh
import math

INPUT_GLB = r'D:\ai-guide-system\frontend\public\assets\avatar\avatar.glb'
OUTPUT_GLB = INPUT_GLB

# ── 1. 导入模型 ──
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=INPUT_GLB)

# ── 2. 定位衣服和身体 ──
top_obj = bpy.data.objects.get('Wolf3D_Outfit_Top')
bottom_obj = bpy.data.objects.get('Wolf3D_Outfit_Bottom')
body_obj = bpy.data.objects.get('Wolf3D_Body')

if not top_obj or not bottom_obj:
    print("ERROR: 找不到衣服对象")
    import sys; sys.exit(1)

# 记录上下装的Z范围
top_z_min = min(v.co.z for v in top_obj.data.vertices)
top_z_max = max(v.co.z for v in top_obj.data.vertices)
bottom_z_max = max(v.co.z for v in bottom_obj.data.vertices)
waist_z = (top_z_min + bottom_z_max) / 2  # 腰部Z坐标

print(f"上装Z: [{top_z_min:.3f}, {top_z_max:.3f}]")
print(f"下装Z上限: {bottom_z_max:.3f}")
print(f"腰部Z: {waist_z:.3f}")

# ── 3. 收集骨骼 ──
armature = None
for obj in bpy.data.objects:
    if obj.type == 'ARMATURE':
        armature = obj
        break

# ── 4. 删除原下装 ──
bottom_mat = bottom_obj.data.materials[0] if bottom_obj.data.materials else None
bottom_mesh_data = bottom_obj.data
bpy.data.objects.remove(bottom_obj, do_unlink=True)
bpy.data.meshes.remove(bottom_mesh_data)
print("已删除原下装")

# ── 5. 修改上装：向下延伸成旗袍长裙 ──
mesh = top_obj.data
bm = bmesh.new()
bm.from_mesh(mesh)

# 找到上装最底部一圈顶点（Z最小的一圈）
bottom_ring_verts = []
for v in bm.verts:
    if v.co.z < top_z_min + 0.04:
        bottom_ring_verts.append(v)

print(f"底部环有 {len(bottom_ring_verts)} 个顶点")

# 旗袍下摆目标Z（膝盖附近，约原下装底部）
hem_z = 0.45
extend_dist = top_z_min - hem_z

# 对底部环的每个顶点向下extrude，分3段形成修身效果
steps = 4
current_ring = bottom_ring_verts

for step in range(steps):
    t = (step + 1) / steps  # 0→1
    target_z = top_z_min - extend_dist * t

    # 修身程度：腰部收窄，下摆微微展开
    if t < 0.3:
        # 上段：收腰
        scale = 0.88
    elif t < 0.7:
        # 中段：最窄（腰线）
        scale = 0.82
    else:
        # 下段：旗袍下摆微展开
        scale = 0.90

    # 计算中心点
    cx = sum(v.co.x for v in current_ring) / len(current_ring)
    cy = sum(v.co.y for v in current_ring) / len(current_ring)

    new_ring = []
    for v in current_ring:
        # 缩放X和Y（水平方向收窄/展开）
        new_x = cx + (v.co.x - cx) * scale
        new_y = cy + (v.co.y - cy) * scale
        new_v = bm.verts.new((new_x, new_y, target_z))
        new_ring.append(new_v)

    bm.verts.ensure_lookup_table()

    # 连接上下两环形成面
    n = len(current_ring)
    for i in range(n):
        i_next = (i + 1) % n
        try:
            bm.faces.new([current_ring[i], current_ring[i_next],
                          new_ring[i_next], new_ring[i]])
        except:
            pass

    current_ring = new_ring

# 底部封口（旗袍下摆）
n = len(current_ring)
for i in range(n):
    i_next = (i + 1) % n
    try:
        bm.faces.new([current_ring[i], current_ring[i_next]])
    except:
        pass

bm.to_mesh(mesh)
bm.free()
mesh.update()

# 重新计算法线
bpy.context.view_layer.objects.active = top_obj
bpy.ops.object.select_all(action='DESELECT')
top_obj.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT')

# 平滑着色
bpy.ops.object.shade_smooth()

# ── 6. 更新旗袍材质 ──
if top_obj.data.materials:
    mat = top_obj.data.materials[0]
    if mat and mat.use_nodes:
        bsdf = mat.node_tree.nodes.get('Principled BSDF')
        if bsdf:
            # 旗袍经典色：深红/酒红色
            bsdf.inputs['Base Color'].default_value = (0.65, 0.08, 0.08, 1)
            bsdf.inputs['Roughness'].default_value = 0.45
            if 'Metallic' in bsdf.inputs:
                bsdf.inputs['Metallic'].default_value = 0.05

print(f"旗袍改造完成: {len(mesh.vertices)} 顶点, {len(mesh.polygons)} 面")

# ── 7. 绑定到骨骼 ──
if armature:
    top_obj.parent = armature
    # 确保有Armature modifier
    has_armature = False
    for mod in top_obj.modifiers:
        if mod.type == 'ARMATURE':
            has_armature = True
            break
    if not has_armature:
        mod = top_obj.modifiers.new('Armature', 'ARMATURE')
        mod.object = armature

# ── 8. 导出 ──
bpy.ops.export_scene.gltf(
    filepath=OUTPUT_GLB,
    export_format='GLB',
    export_animations=True,
)

print(f"✓ 旗袍模型已导出: {OUTPUT_GLB}")
