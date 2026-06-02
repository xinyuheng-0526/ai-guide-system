"""
Blender 脚本：修改 Ready Player Me 头发，披发盖耳
使用方法：
1. Blender 打开
2. File → Import → glTF 2.0 (.glb) → 选择 avatar.glb
3. 切换到 Scripting 工作区
4. 新建脚本，粘贴此代码，点击运行
5. File → Export → glTF 2.0 (.glb) → 覆盖原 avatar.glb
"""

import bpy
import bmesh
import mathutils

# 选中头发mesh
hair = bpy.data.objects.get('Wolf3D_Hair')
if not hair:
    print("ERROR: Wolf3D_Hair not found!")
else:
    print(f"Found hair: {hair.name}, vertices: {len(hair.data.vertices)}")

    # 进入编辑模式
    bpy.context.view_layer.objects.active = hair
    bpy.ops.object.mode_set(mode='EDIT')

    bm = bmesh.from_edit_mesh(hair.data)

    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        abs_x = abs(x)

        # === 两侧：往外扩盖住耳朵 ===
        if abs_x > 0.06 and z > -0.05:
            # 越靠外扩展越多
            factor = 1.0 + 0.15 * ((abs_x - 0.06) / 0.10)
            factor = min(factor, 1.20)
            v.co.x *= factor

        # === 两侧往下延长 ===
        if abs_x > 0.05 and z > -0.05 and z < 0.08:
            v.co.z -= 0.025

        # === 后面头发延长 ===
        if z < -0.04 and abs_x > 0.03:
            v.co.z -= 0.03

        # === 整体稍微大一点 ===
        # (在原点附近缩放)

    bmesh.update_edit_mesh(hair.data)
    bpy.ops.object.mode_set(mode='OBJECT')

    print("Hair modified! Now export as GLB.")
