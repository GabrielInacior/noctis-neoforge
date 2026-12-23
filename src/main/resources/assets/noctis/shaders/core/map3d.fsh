#version 330

#moj_import <minecraft:dynamictransforms.glsl>

// The 3D world map (docs/MAP3D.md): merged faces get their blocks back here, as a grain per block and a fine line between blocks when they
// are big enough on screen. The alpha byte of the colour is the face: 1 top, 2 west, 3 north, 4 east, 5 south; plus 8 for the leaves of a
// giant canopy, which get a tint a tree wide so that the crowns read apart. TextureMat[2].xz is the tile's corner.

in vec4 vertexColor;
in vec3 blockPos;

out vec4 fragColor;

void main() {
    int face = int(vertexColor.a * 255.0 + 0.5);
    float tint = 1.0;
    if (face > 8) {
        face -= 8;
        vec2 patch_ = floor((blockPos.xz + TextureMat[2].xz) / 7.0);
        tint = 0.86 + 0.28 * fract(sin(dot(patch_, vec2(41.31, 289.17))) * 15731.743);
    }
    vec3 inward = face == 1 ? vec3(0.0, -0.5, 0.0) : face == 2 ? vec3(0.5, 0.0, 0.0) : face == 3 ? vec3(0.0, 0.0, 0.5) : face == 4 ? vec3(-0.5, 0.0, 0.0) : vec3(0.0, 0.0, -0.5);
    vec2 uv = face == 1 ? blockPos.xz : (face == 2 || face == 4) ? blockPos.zy : blockPos.xy;
    vec2 width = fwidth(uv);
    float size = max(width.x, width.y);
    vec3 cell = floor(blockPos + inward);
    float hash = fract(sin(dot(cell, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
    vec3 rgb = vertexColor.rgb * tint * (1.0 + (hash - 0.5) * 0.13 * clamp(1.6 - size * 2.0, 0.0, 1.0));
    if (size < 0.33) {
        vec2 near = min(fract(uv), 1.0 - fract(uv)) / width;
        float line = 1.0 - clamp(min(near.x, near.y), 0.0, 1.0);
        rgb *= 1.0 - 0.14 * line * clamp((0.33 - size) * 5.0, 0.0, 1.0);
    }
    fragColor = vec4(rgb, 1.0) * ColorModulator;
}
