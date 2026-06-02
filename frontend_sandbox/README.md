# CNC CAM 前端沙盒原型

这是一个浏览器中的界面优化原型，用来验证 CNC CAM 与 G代码仿真软件的新信息架构和视觉方向。

运行方式：

```powershell
cd frontend_sandbox
py -m http.server 5177
```

然后打开：

```text
http://localhost:5177
```

当前包含：

- 三栏工程工作站布局
- DXF 文件、图层、工序与机床状态侧栏
- 二维刀路 canvas 画布
- G代码编辑器
- CAM 参数检查器
- 仿真时间线、播放进度与状态指标
- 基础交互：仿真播放、模式切换、参数联动、画布工具选中、状态提示
