#version 330

#moj_import <minecraft:dynamictransforms.glsl>
#moj_import <minecraft:projection.glsl>

// The 3D world map with vertex pulling (docs/MAP3D.md): no vertex buffer, one 8 byte quad in the texel buffer, four vertices from
// gl_VertexID. The same numbers as VoxelMesh.expand, which is the fallback when this does not compile. ModelOffset is (step, lo, step).

uniform samplerBuffer Quads;

out vec4 vertexColor;
out vec3 blockPos;

const int LIGHT[5] = int[](272, 222, 240, 184, 164);
const int RELIEF[4] = int[](256, 206, 160, 292);

void main() {
    int quad = gl_VertexID >> 2, corner = gl_VertexID & 3;
    uvec4 a = uvec4(texelFetch(Quads, quad * 2) * 255.0 + 0.5);
    uvec4 b = uvec4(texelFetch(Quads, quad * 2 + 1) * 255.0 + 0.5);
    uint lo = a.x | (a.y << 8) | (a.z << 16) | (a.w << 24);
    uint hi = b.x | (b.y << 8) | (b.z << 16) | (b.w << 24);
    int face = int(lo & 7u);
    int cx = int((lo >> 3) & 63u), cz = int((lo >> 9) & 63u), cy = int((lo >> 15) & 4095u);
    int c565 = int((lo >> 27) | ((hi & 2047u) << 5));
    int flag = int((hi >> 11) & 1u);
    int leaf = int(hi >> 31) * 8;
    int relief = RELIEF[int((hi >> 29) & 3u)];
    int r5 = (c565 >> 11) & 31, g6 = (c565 >> 5) & 63, b5 = c565 & 31;
    ivec3 rgb = ivec3((r5 << 3) | (r5 >> 2), (g6 << 2) | (g6 >> 4), (b5 << 3) | (b5 >> 2));
    int step = int(ModelOffset.x + 0.5), base = int(floor(ModelOffset.y + 0.5));
    int light, shade;
    ivec3 p;
    if (face == 0) {
        bool corners = ((hi >> 12) & 1u) != 0u;
        int du = corners ? 1 : int((hi >> 13) & 63u) + 1, dv = corners ? 1 : int((hi >> 19) & 63u) + 1;
        int ao = corners ? int((hi >> 13) & 255u) : int((hi >> 25) & 3u) * 85;
        light = ((flag != 0 ? 212 : LIGHT[0]) * relief) >> 8;
        shade = corner == 0 ? ao & 3 : corner == 1 ? (ao >> 6) & 3 : corner == 2 ? (ao >> 4) & 3 : (ao >> 2) & 3;
        p = ivec3((cx + (corner >= 2 ? du : 0)) * step, base + (cy + 1) * step, (cz + (corner == 1 || corner == 2 ? dv : 0)) * step);
    } else {
        int du = int((hi >> 13) & 63u) + 1, dy = int((hi >> 19) & 1023u) + 1;
        bool low = corner == 1 || corner == 2;
        light = (LIGHT[min(face, 4)] * relief) >> 8;
        shade = low && flag != 0 ? 2 : 0;
        bool alongX = face == 1 || face == 3;
        int plane = ((alongX ? cx : cz) + (face == 3 || face == 4 ? 1 : 0)) * step;
        int along = ((alongX ? cz : cx) + (corner >= 2 ? du : 0)) * step;
        int y = base + (cy + (low ? 0 : dy)) * step;
        p = alongX ? ivec3(plane, y, along) : ivec3(along, y, plane);
    }
    int lit = (light * (256 - shade * 26)) >> 8;
    vertexColor = vec4(vec3(min(ivec3(255), (rgb * lit) >> 8)) / 255.0, float(face + 1 + leaf) / 255.0);
    blockPos = vec3(p);
    gl_Position = ProjMat * ModelViewMat * vec4(blockPos, 1.0);
}
