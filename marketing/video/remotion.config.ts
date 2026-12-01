import { Config } from "@remotion/cli/config";

// WebGL dos dados 3D com a GPU (ANGLE). Sem GPU, o Chrome cai para o SwiftShader (mais lento, mesmo resultado).
Config.setChromiumOpenGlRenderer("angle");
Config.setVideoImageFormat("jpeg");
Config.setJpegQuality(95);
