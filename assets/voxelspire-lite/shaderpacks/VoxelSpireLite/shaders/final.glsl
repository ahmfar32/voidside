
#version 330 core

in vec2 vUV;
uniform sampler2D colortex0;
layout(location = 0) out vec4 fragColor;

void main() {
    fragColor = texture(colortex0, vUV);
}
