XFAi Image Agent · 私有化便携包说明
====================================

本目录为 Wave1 便携交付形态（设计 §3.1）。

一、目录布局
----------------------
XFAiImageAgent-portable/
  App/
  orchestrator/
  data/
  workflows/
  README-私有化.txt
  启动.bat
  健康检查.bat

二、约束
--------
- 不写死 C:\uff1b默认 data/ 相对便携根（XFAI_DATA_ROOT）。
- 路径含空格/中文：脚本均已加引号。
- ComfyUI **不强制打进便携包**；请自备本机/内网 Comfy，在设置/首次引导填 Base URL。
- 生成主路径默认不出公网云出图。

三、端口
--------
- orchestrator  http://127.0.0.1:8101
- UI (Vite)     http://127.0.0.1:3101
- Comfy         常见 8000 / 8188
