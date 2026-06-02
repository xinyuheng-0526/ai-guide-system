"""Generate a head GLB with morph targets for TalkingHead compatibility."""
import numpy as np
import struct
import json

def create_sphere(radius, w_segs=48, h_segs=32):
    verts, norms, uvs, idxs = [], [], [], []
    for y in range(h_segs + 1):
        for x in range(w_segs + 1):
            u, v = x / w_segs, y / h_segs
            theta, phi = u * 2 * np.pi, v * np.pi
            nx = np.sin(phi) * np.cos(theta)
            ny = np.cos(phi)
            nz = np.sin(phi) * np.sin(theta)
            verts.append([radius * nx, radius * ny, radius * nz])
            norms.append([nx, ny, nz])
            uvs.append([u, v])
    for y in range(h_segs):
        for x in range(w_segs):
            a = y * (w_segs + 1) + x
            b = a + w_segs + 1
            idxs.extend([a, b, a + 1, b, b + 1, a + 1])
    return (np.array(verts, np.float32), np.array(norms, np.float32),
            np.array(uvs, np.float32), np.array(idxs, np.uint16))


def deform_face(verts):
    """Deform sphere into rough head shape."""
    for i in range(len(verts)):
        x, y, z = verts[i]
        # Flatten back of head
        if z < -0.05:
            verts[i][2] *= 0.85
        # Narrow chin
        if y < -0.06:
            r = np.sqrt(x*x)
            verts[i][0] *= max(0.5, 1.0 - 0.4 * abs(y + 0.06) / 0.05)
        # Wider forehead
        if y > 0.05:
            verts[i][0] *= 1.05
        # Slight nose bump
        if abs(x) < 0.015 and -0.01 < y < 0.04 and z > 0.06:
            verts[i][2] += 0.012 * (1 - abs(x)/0.015) * (1 - abs(y-0.015)/0.025)
        # Flatten face front slightly
        if z > 0.05:
            verts[i][2] *= 0.97
    return verts


def gen_morph(verts, kind):
    d = np.zeros_like(verts)
    for i, (x, y, z) in enumerate(verts):
        if kind == 'jawOpen':
            if y < -0.03:
                d[i][1] = -0.025
                if abs(x) < 0.04:
                    d[i][2] = 0.008
        elif kind == 'eyeBlinkLeft':
            if abs(x + 0.035) < 0.025 and abs(y - 0.05) < 0.015:
                d[i][1] = -0.012
        elif kind == 'eyeBlinkRight':
            if abs(x - 0.035) < 0.025 and abs(y - 0.05) < 0.015:
                d[i][1] = -0.012
        elif kind == 'mouthSmileLeft':
            if x < -0.015 and abs(y + 0.03) < 0.015:
                d[i][0], d[i][1] = -0.008, 0.004
        elif kind == 'mouthSmileRight':
            if x > 0.015 and abs(y + 0.03) < 0.015:
                d[i][0], d[i][1] = 0.008, 0.004
        elif kind == 'browInnerUp':
            if abs(y - 0.08) < 0.012 and abs(x) < 0.025:
                d[i][1] = 0.008
        elif kind == 'mouthPucker':
            if abs(y + 0.03) < 0.02 and abs(x) < 0.03:
                d[i][2] = 0.012
        elif kind == 'mouthFunnel':
            r = np.sqrt(x*x + (y+0.03)**2)
            if r < 0.03:
                d[i][2] = 0.015
        elif kind == 'eyeLookDownLeft':
            if abs(x + 0.035) < 0.02 and abs(y - 0.05) < 0.012:
                d[i][1] = -0.005
        elif kind == 'eyeLookDownRight':
            if abs(x - 0.035) < 0.02 and abs(y - 0.05) < 0.012:
                d[i][1] = -0.005
        elif kind == 'eyeLookUpLeft':
            if abs(x + 0.035) < 0.02 and abs(y - 0.05) < 0.012:
                d[i][1] = 0.005
        elif kind == 'eyeLookUpRight':
            if abs(x - 0.035) < 0.02 and abs(y - 0.05) < 0.012:
                d[i][1] = 0.005
        elif kind == 'eyeSquintLeft':
            if abs(x + 0.035) < 0.025 and abs(y - 0.05) < 0.015:
                d[i][1] = -0.006
        elif kind == 'eyeSquintRight':
            if abs(x - 0.035) < 0.025 and abs(y - 0.05) < 0.015:
                d[i][1] = -0.006
        elif kind == 'browDownLeft':
            if abs(x + 0.025) < 0.02 and abs(y - 0.08) < 0.01:
                d[i][1] = -0.006
        elif kind == 'browDownRight':
            if abs(x - 0.025) < 0.02 and abs(y - 0.08) < 0.01:
                d[i][1] = -0.006
        elif kind == 'headRotateX':
            # Subtle pitch
            d[i][1] += z * 0.3
            d[i][2] -= y * 0.3
        elif kind == 'headRotateY':
            # Subtle yaw
            d[i][0] += z * 0.3
            d[i][2] -= x * 0.3
        elif kind == 'headRotateZ':
            # Subtle roll
            d[i][0] += y * 0.2
            d[i][1] -= x * 0.2
        elif kind == 'bodyRotateX':
            d[i][1] += z * 0.15
            d[i][2] -= y * 0.15
        elif kind == 'bodyRotateY':
            d[i][0] += z * 0.15
            d[i][2] -= x * 0.15
        elif kind == 'bodyRotateZ':
            d[i][0] += y * 0.1
            d[i][1] -= x * 0.1
        elif kind.startswith('viseme_'):
            v = kind[7:]
            if y < -0.02:
                if v in ('aa', 'E', 'O'):
                    d[i][1] = -0.025
                    d[i][2] = 0.006
                elif v == 'PP':
                    d[i][2] = -0.004
                elif v == 'U':
                    d[i][0] *= 0.5
                    d[i][2] = 0.01
                elif v == 'I':
                    d[i][0] *= 1.3
                    d[i][1] = -0.008
                elif v in ('SS', 'TH', 'CH', 'DD'):
                    d[i][1] = -0.012
                elif v == 'FF':
                    d[i][2] = -0.006
                elif v == 'kk':
                    d[i][1] = -0.018
                elif v in ('nn', 'RR'):
                    d[i][1] = -0.008
    return d


def generate_glb(path):
    verts, norms, uvs, indices = create_sphere(0.1, 48, 32)
    verts[:, 1] *= 1.15
    verts[:, 2] *= 0.92
    verts = deform_face(verts)

    morph_names = [
        # Facial expressions
        'jawOpen', 'eyeBlinkLeft', 'eyeBlinkRight',
        'mouthSmileLeft', 'mouthSmileRight',
        'browInnerUp', 'browDownLeft', 'browDownRight',
        'mouthPucker', 'mouthFunnel',
        'eyeLookDownLeft', 'eyeLookDownRight',
        'eyeLookUpLeft', 'eyeLookUpRight',
        'eyeSquintLeft', 'eyeSquintRight',
        # Head/body rotation morphs
        'headRotateX', 'headRotateY', 'headRotateZ',
        'bodyRotateX', 'bodyRotateY', 'bodyRotateZ',
        'chestInhale',
        # Visemes
        'viseme_aa', 'viseme_E', 'viseme_I', 'viseme_O', 'viseme_U',
        'viseme_PP', 'viseme_SS', 'viseme_TH', 'viseme_DD', 'viseme_FF',
        'viseme_kk', 'viseme_nn', 'viseme_RR', 'viseme_CH',
    ]

    morphs = [gen_morph(verts.copy(), n) for n in morph_names]

    # Build binary
    parts = []
    offsets = {}
    off = 0

    for name, data in [('pos', verts), ('norm', norms), ('uv', uvs), ('idx', indices)]:
        b = data.tobytes()
        offsets[name] = off
        parts.append(b)
        off += len(b)
        pad = (4 - off % 4) % 4
        if pad:
            parts.append(b'\x00' * pad)
            off += pad

    morph_offs = []
    for m in morphs:
        b = m.tobytes()
        morph_offs.append(off)
        parts.append(b)
        off += len(b)
        pad = (4 - off % 4) % 4
        if pad:
            parts.append(b'\x00' * pad)
            off += pad

    bin_data = b''.join(parts)
    n_v, n_i = len(verts), len(indices)
    mn, mx = verts.min(0).tolist(), verts.max(0).tolist()

    # Build glTF
    bvs, accs = [], []
    # Positions
    bvs.append({"buffer": 0, "byteOffset": offsets['pos'], "byteLength": len(verts.tobytes()), "target": 34962})
    accs.append({"bufferView": 0, "componentType": 5126, "count": n_v, "type": "VEC3", "min": mn, "max": mx})
    # Normals
    bvs.append({"buffer": 0, "byteOffset": offsets['norm'], "byteLength": len(norms.tobytes()), "target": 34962})
    accs.append({"bufferView": 1, "componentType": 5126, "count": n_v, "type": "VEC3"})
    # UVs
    bvs.append({"buffer": 0, "byteOffset": offsets['uv'], "byteLength": len(uvs.tobytes()), "target": 34962})
    accs.append({"bufferView": 2, "componentType": 5126, "count": n_v, "type": "VEC2"})
    # Indices
    bvs.append({"buffer": 0, "byteOffset": offsets['idx'], "byteLength": len(indices.tobytes()), "target": 34963})
    idx_acc = len(accs)
    accs.append({"bufferView": 3, "componentType": 5123, "count": n_i, "type": "SCALAR"})

    targets = []
    for i, m in enumerate(morphs):
        bv = len(bvs)
        bvs.append({"buffer": 0, "byteOffset": morph_offs[i], "byteLength": m.nbytes, "target": 34962})
        a = len(accs)
        accs.append({"bufferView": bv, "componentType": 5126, "count": n_v, "type": "VEC3",
                      "min": m.min(0).tolist(), "max": m.max(0).tolist()})
        targets.append({"POSITION": a})

    gltf = {
        "asset": {"version": "2.0", "generator": "ai-guide-system"},
        "scene": 0,
        "scenes": [{"name": "Scene", "nodes": [1]}],
        "nodes": [
            {"name": "Head", "mesh": 0},
            {"name": "Armature", "children": [0]}
        ],
        "meshes": [{
            "name": "Head",
            "primitives": [{
                "attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2},
                "indices": idx_acc, "material": 0, "mode": 4, "targets": targets
            }],
            "weights": [0.0] * len(morph_names)
        }],
        "skins": [{"joints": [1], "skeleton": 1}],
        "materials": [{
            "name": "Skin",
            "pbrMetallicRoughness": {
                "baseColorFactor": [0.92, 0.78, 0.68, 1.0],
                "metallicFactor": 0.0, "roughnessFactor": 0.7
            },
            "doubleSided": True
        }],
        "accessors": accs,
        "bufferViews": bvs,
        "buffers": [{"byteLength": len(bin_data)}]
    }

    j = json.dumps(gltf, separators=(',', ':')).encode('utf-8')
    jp = (4 - len(j) % 4) % 4
    j += b' ' * jp

    total = 12 + 8 + len(j) + 8 + len(bin_data)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, total))
        f.write(struct.pack('<II', len(j), 0x4E4F534A))
        f.write(j)
        f.write(struct.pack('<II', len(bin_data), 0x004E4942))
        f.write(bin_data)

    print(f"Generated: {path} ({total} bytes, {n_v} verts, {len(morph_names)} morphs)")


if __name__ == '__main__':
    generate_glb(r'C:\Users\xinyu\ai-guide-system\frontend\public\assets\avatar\avatar.glb')
