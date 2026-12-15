#version 330

// Noctis colour grade: lift/gain, contrast, saturation, a split tint by luminance and a vignette.
uniform sampler2D InSampler;

in vec2 texCoord;

layout(std140) uniform SamplerInfo {
    vec2 OutSize;
    vec2 InSize;
};

layout(std140) uniform GradeConfig {
    vec3 Lift;
    vec3 Gain;
    vec3 ShadowTint;
    vec3 HighlightTint;
    // Minecraft writes every vec3 as 16 bytes, so the next float starts on a new row; GLSL would
    // pack it into the vec3's last 4 bytes. This padding keeps both sides aligned.
    float AlignPad;
    float Contrast;
    float Saturation;
    float Vignette;
    float Bloom;
};

out vec4 fragColor;

const vec3 Luma = vec3(0.2126, 0.7152, 0.0722);

void main() {
    vec3 c = texture(InSampler, texCoord).rgb;
    // A cheap glow: brighten bright pixels from a small cross of neighbours.
    vec2 t = 1.0 / InSize;
    vec3 glow = vec3(0.0);
    for (int i = 1; i <= 3; i++) {
        float d = float(i) * 2.0;
        glow += max(texture(InSampler, texCoord + vec2(t.x * d, 0.0)).rgb - 0.62, 0.0);
        glow += max(texture(InSampler, texCoord - vec2(t.x * d, 0.0)).rgb - 0.62, 0.0);
        glow += max(texture(InSampler, texCoord + vec2(0.0, t.y * d)).rgb - 0.62, 0.0);
        glow += max(texture(InSampler, texCoord - vec2(0.0, t.y * d)).rgb - 0.62, 0.0);
    }
    c += glow * Bloom / 12.0;
    // Lift and gain.
    c = Lift + c * (Gain - Lift);
    // Contrast around mid grey.
    c = (c - 0.5) * Contrast + 0.5;
    // Saturation.
    float l = dot(c, Luma);
    c = mix(vec3(l), c, Saturation);
    // Split toning: shadows lean one way, highlights another.
    l = clamp(dot(c, Luma), 0.0, 1.0);
    c += ShadowTint * (1.0 - l) * 0.35 + HighlightTint * l * 0.35;
    // Vignette.
    vec2 v = texCoord - 0.5;
    c *= 1.0 - Vignette * dot(v, v) * 2.2;
    fragColor = vec4(clamp(c, 0.0, 1.0), 1.0);
}
