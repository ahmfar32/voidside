
#version 330 core

in vec2 vUV;
in vec2 vLightMapUV;
in vec4 vColor;

uniform sampler2D gtexture;
uniform sampler2D lightmap;

layout(location = 0) out vec4 colortex0;

void main() {
    vec4 tex = texture(gtexture, vUV) * vColor;
    if (tex.a < 0.1) discard;
    vec3 light = texture(lightmap, vLightMapUV).rgb;
    colortex0 = vec4(tex.rgb * max(light, vec3(0.6)), tex.a);
}
