"""Main window assembly for the CNC CAM and G-code simulator."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QLabel,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QStatusBar,
    QStyle,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from core.cam_generator import CamGenerator
from core.dxf_reader import DxfReader, DxfReadResult
from core.gcode_parser import GCodeParseResult, GCodeParser
from core.simulator import GCodeSimulator, SimulationResult
from ui.canvas_widget import SimulationCanvasWidget
from ui.control_panel import ControlPanelWidget
from ui.demo_effect import DemoEffectController
from ui.editor_widget import GCodeEditorWidget
from ui.simulation_info_dialog import SimulationInfoDialog
from ui.style import APP_STYLE


class MainWindow(QMainWindow):
    """Industrial-style desktop shell for CNC CAM and G-code workflows."""

    def __init__(self) -> None:
        """Build the menu bar, work area, parameter panel, and status bar."""
        super().__init__()
        self.setWindowTitle("CNC CAM 与 G代码仿真分析软件")
        self.resize(1280, 820)
        self.setMinimumSize(1100, 720)

        self.editor = GCodeEditorWidget(self)
        self.canvas = SimulationCanvasWidget(self)
        self.control_panel = ControlPanelWidget(self)
        self.gcode_parser = GCodeParser()
        self.simulator = GCodeSimulator()
        self.dxf_reader = DxfReader()
        self.cam_generator = CamGenerator()
        self.demo_effects = DemoEffectController(self.canvas)
        self.current_dxf_result: DxfReadResult | None = None
        self.latest_simulation_info: dict[str, str] | None = None
        self.status_label = QLabel("就绪")

        self._build_actions()
        self._build_menu()
        self._build_toolbar()
        self._build_central_widget()
        self._build_status_bar()
        self._connect_signals()
        self._apply_style()

    def _build_actions(self) -> None:
        """Create reusable actions for menus and future toolbars."""
        self.import_dxf_action = QAction(
            self.style().standardIcon(QStyle.StandardPixmap.SP_DialogOpenButton),
            "导入DXF",
            self,
        )
        self.import_gcode_action = QAction("导入G代码", self)
        self.save_gcode_action = QAction(
            self.style().standardIcon(QStyle.StandardPixmap.SP_DialogSaveButton),
            "保存G代码",
            self,
        )
        self.generate_gcode_action = QAction(
            self.style().standardIcon(QStyle.StandardPixmap.SP_FileIcon),
            "生成G代码",
            self,
        )
        self.start_simulation_action = QAction(
            self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPlay),
            "开始仿真",
            self,
        )
        self.pause_simulation_action = QAction("暂停", self)
        self.reset_action = QAction(
            self.style().standardIcon(QStyle.StandardPixmap.SP_BrowserReload),
            "重置视图",
            self,
        )
        self.zoom_in_action = QAction(
            self.style().standardIcon(QStyle.StandardPixmap.SP_ArrowUp),
            "放大",
            self,
        )
        self.zoom_out_action = QAction(
            self.style().standardIcon(QStyle.StandardPixmap.SP_ArrowDown),
            "缩小",
            self,
        )
        self.fit_view_action = QAction(
            self.style().standardIcon(QStyle.StandardPixmap.SP_DialogApplyButton),
            "适配视图",
            self,
        )
        self.simulation_info_action = QAction(
            self.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogInfoView),
            "仿真信息",
            self,
        )
        self.easter_egg_action = QAction(
            self.style().standardIcon(QStyle.StandardPixmap.SP_MediaVolume),
            "播放彩蛋",
            self,
        )
        self.about_action = QAction("关于软件", self)

    def _build_menu(self) -> None:
        """Create the application menu bar."""
        file_menu = self.menuBar().addMenu("文件")
        file_menu.addAction(self.import_dxf_action)
        file_menu.addAction(self.import_gcode_action)
        file_menu.addSeparator()
        file_menu.addAction(self.save_gcode_action)

        simulation_menu = self.menuBar().addMenu("仿真")
        simulation_menu.addAction(self.start_simulation_action)
        simulation_menu.addAction(self.pause_simulation_action)
        simulation_menu.addAction(self.reset_action)

        help_menu = self.menuBar().addMenu("帮助")
        help_menu.addAction(self.about_action)

    def _build_toolbar(self) -> None:
        """Create a compact engineering workflow toolbar."""
        toolbar = QToolBar("工程工具栏", self)
        toolbar.setObjectName("mainToolbar")
        toolbar.setMovable(False)
        toolbar.setFloatable(False)
        toolbar.setIconSize(QSize(18, 18))
        toolbar.setContentsMargins(8, 4, 8, 4)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, toolbar)

        toolbar.addWidget(self._toolbar_button(self.import_dxf_action, "secondaryToolButton"))
        toolbar.addWidget(self._toolbar_button(self.save_gcode_action, "secondaryToolButton"))
        toolbar.addSeparator()
        toolbar.addWidget(self._toolbar_button(self.generate_gcode_action, "primaryToolButton"))
        toolbar.addWidget(self._toolbar_button(self.start_simulation_action, "primaryToolButton"))
        toolbar.addSeparator()
        toolbar.addWidget(self._toolbar_button(self.reset_action, "secondaryToolButton"))
        toolbar.addWidget(self._toolbar_button(self.fit_view_action, "secondaryToolButton"))
        toolbar.addWidget(self._toolbar_button(self.simulation_info_action, "secondaryToolButton"))
        toolbar.addSeparator()
        toolbar.addWidget(self._toolbar_button(self.zoom_in_action, "secondaryToolButton"))
        toolbar.addWidget(self._toolbar_button(self.zoom_out_action, "secondaryToolButton"))
        toolbar.addWidget(self._toolbar_button(self.easter_egg_action, "secondaryToolButton"))

    def _toolbar_button(self, action: QAction, object_name: str) -> QToolButton:
        """Return one consistent icon-and-text toolbar button."""
        button = QToolButton(self)
        button.setDefaultAction(action)
        button.setObjectName(object_name)
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        button.setMinimumHeight(34)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        return button

    def _build_central_widget(self) -> None:
        """Arrange editor, canvas, and controls in a resizable layout."""
        root = QWidget(self)
        root.setObjectName("centralSurface")
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(14, 14, 14, 10)
        root_layout.setSpacing(12)

        splitter = QSplitter(Qt.Orientation.Horizontal, root)
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(self._wrap_panel("G代码编辑区", self.editor))
        splitter.addWidget(self._wrap_panel("二维仿真画布", self.canvas))
        splitter.setStretchFactor(0, 35)
        splitter.setStretchFactor(1, 65)
        splitter.setSizes([450, 840])

        self.control_panel.setMinimumHeight(170)
        self.control_panel.setMaximumHeight(240)
        root_layout.addWidget(splitter, 7)
        root_layout.addWidget(self.control_panel, 3)
        self.setCentralWidget(root)

    def _build_status_bar(self) -> None:
        """Create a status bar for current system feedback."""
        status = QStatusBar(self)
        status.addWidget(self.status_label, 1)
        self.setStatusBar(status)

    def _connect_signals(self) -> None:
        """Wire UI actions to first-stage placeholder behavior."""
        self.import_dxf_action.triggered.connect(self._import_dxf)
        self.import_gcode_action.triggered.connect(self._import_gcode)
        self.save_gcode_action.triggered.connect(self._save_gcode)
        self.generate_gcode_action.triggered.connect(self._generate_gcode)
        self.start_simulation_action.triggered.connect(self._start_simulation)
        self.pause_simulation_action.triggered.connect(self._pause_simulation)
        self.reset_action.triggered.connect(self._reset_view)
        self.zoom_in_action.triggered.connect(self.canvas.zoom_in)
        self.zoom_out_action.triggered.connect(self.canvas.zoom_out)
        self.fit_view_action.triggered.connect(self._fit_view)
        self.simulation_info_action.triggered.connect(self._show_simulation_info)
        self.easter_egg_action.triggered.connect(self._play_easter_egg)
        self.about_action.triggered.connect(self._show_about)

    def _wrap_panel(self, title: str, content: QWidget) -> QFrame:
        """Wrap a main work widget with a consistent panel title."""
        frame = QFrame(self)
        frame.setObjectName("workPanel")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(12, 10, 12, 12)
        layout.setSpacing(8)

        label = QLabel(title, frame)
        label.setObjectName("panelTitle")
        layout.addWidget(label)
        layout.addWidget(content, 1)
        return frame

    def _import_dxf(self) -> None:
        """Select, read, and preview a DXF file on the canvas."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "导入DXF文件",
            "",
            "DXF 文件 (*.dxf);;所有文件 (*.*)",
        )
        if not file_path:
            self._set_status("已取消导入DXF")
            return
        self._load_dxf_file(Path(file_path))

    def _load_dxf_file(self, file_path: Path) -> None:
        """Read one DXF file and update the drawing preview."""
        try:
            result = self.dxf_reader.read(file_path)
        except ValueError as exc:
            message = str(exc)
            self.current_dxf_result = None
            QMessageBox.warning(self, "DXF导入失败", message)
            self._set_status(f"DXF导入失败：{message}")
            return

        self._update_dxf_info(result)
        if result.entity_count == 0:
            self.canvas.reset_view()
            self.current_dxf_result = result
            self._set_status("DXF中未发现支持的图元")
            return

        self.current_dxf_result = result
        self.canvas.draw_dxf_geometry(result)
        warning_text = f"，警告 {len(result.warnings)} 条" if result.warnings else ""
        self._set_status(f"DXF导入成功：{result.summary()}{warning_text}")

    def _import_gcode(self) -> None:
        """Load a G-code text file into the editor."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "导入G代码文件",
            "",
            "G代码文件 (*.nc *.gcode *.tap *.txt);;所有文件 (*.*)",
        )
        if not file_path:
            self._set_status("已取消导入G代码")
            return
        try:
            content = Path(file_path).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            content = Path(file_path).read_text(encoding="gbk")
        except OSError as exc:
            QMessageBox.warning(self, "导入失败", f"无法读取文件：{exc}")
            self._set_status("G代码导入失败")
            return

        self.editor.set_text(content)
        self._set_status(f"已导入G代码：{Path(file_path).name}")

    def _generate_gcode(self) -> None:
        """Generate Fanuc-style G-code from the currently imported DXF geometry."""
        if self.current_dxf_result is None:
            self._set_status("请先导入DXF图纸")
            return
        if self.current_dxf_result.entity_count == 0:
            self._set_status("未发现可生成刀路的图元")
            return

        try:
            parameters = self.control_panel.parameters()
            generated = self.cam_generator.generate(
                self.current_dxf_result,
                parameters,
            )
        except ValueError as exc:
            message = str(exc)
            if "未发现可生成刀路的图元" in message:
                self._set_status("未发现可生成刀路的图元")
            else:
                self._set_status(f"CAM参数错误：{message}")
            return
        except Exception as exc:
            QMessageBox.warning(self, "G代码生成失败", f"生成过程中发生错误：{exc}")
            self._set_status("G代码生成失败")
            return

        self.editor.set_text(generated.text)
        self.control_panel.mode_label.setText(f"{self._short_mode(generated.machining_mode)} G代码生成")
        self.control_panel.parse_status_label.setText("已生成")
        self.control_panel.current_line_label.setText(
            f"轮廓 {generated.path_count} 条 / 代码 {generated.line_count} 行"
        )
        self._set_status(
            f"G代码生成成功：模式：{self._short_mode(generated.machining_mode)}，"
            f"轮廓数：{generated.path_count}，"
            f"图元数：{generated.entity_count}，"
            f"代码行数：{generated.line_count}，"
            f"是否归零：{'是' if generated.zero_origin else '否'}"
        )

    def _save_gcode(self) -> None:
        """Save the current editor content to a selected file."""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "保存G代码文件",
            "",
            "G代码文件 (*.nc);;文本文件 (*.txt);;所有文件 (*.*)",
        )
        if not file_path:
            self._set_status("已取消保存G代码")
            return
        try:
            Path(file_path).write_text(self.editor.text(), encoding="utf-8")
        except OSError as exc:
            QMessageBox.warning(self, "保存失败", f"无法保存文件：{exc}")
            self._set_status("G代码保存失败")
            return

        self._set_status(f"已保存G代码：{Path(file_path).name}")

    def _start_simulation(self) -> None:
        """Parse editor G-code, simulate tool paths, and update the canvas."""
        if not self.editor.text().strip():
            self.canvas.reset_view()
            self.control_panel.parse_status_label.setText("未解析")
            self.latest_simulation_info = None
            self._set_status("没有可仿真的G代码")
            return

        try:
            parse_result = self.gcode_parser.parse(self.editor.text())
            simulation_result = self.simulator.simulate(
                parse_result,
                plane=self._simulation_plane_from_result(parse_result),
            )
        except Exception as exc:
            QMessageBox.warning(self, "仿真失败", f"仿真过程中发生错误：{exc}")
            self.control_panel.parse_status_label.setText("失败")
            self.latest_simulation_info = None
            self._set_status("G代码仿真失败")
            return

        self._update_simulation_info(parse_result, simulation_result)
        if not parse_result.commands:
            self.canvas.reset_view()
            self.latest_simulation_info = None
            self._set_status("没有可仿真的G代码")
            return
        if parse_result.motion_count == 0:
            self.canvas.reset_view()
            self.latest_simulation_info = None
            self._set_status("未发现运动指令")
            return

        self.canvas.draw_toolpath(simulation_result)
        self._set_status(self._simulation_status_text(parse_result, simulation_result))

    def _play_easter_egg(self) -> None:
        """Play optional demo image and audio effects from the quick action panel."""
        effect_messages = self._run_demo_effects()
        if effect_messages:
            self._set_status("；".join(effect_messages))
            return
        self._set_status("彩蛋已播放")

    def _pause_simulation(self) -> None:
        """Placeholder pause action for the simulation module."""
        self._set_status("暂停功能将在仿真阶段实现")

    def _reset_view(self) -> None:
        """Restore the canvas to its latest automatic view range."""
        self.canvas.fit_to_content()
        self._set_status("视图已恢复到自动适配范围")

    def _fit_view(self) -> None:
        """Fit the canvas to the latest generated or imported content."""
        self.canvas.fit_to_content()
        self._set_status("画布已适配当前内容")

    def _show_simulation_info(self) -> None:
        """Open the latest simulation information in a modal dialog."""
        dialog = SimulationInfoDialog(self.latest_simulation_info, self)
        dialog.exec()

    def _show_about(self) -> None:
        """Show basic project information."""
        QMessageBox.information(
            self,
            "关于软件",
            "CNC CAM 与 G代码仿真分析软件\n\n"
            "Version 1.0\n\n"
            "功能：\n"
            "DXF解析\n"
            "车削CAM\n"
            "铣削CAM\n"
            "G代码生成\n"
            "G代码仿真\n"
            "G2/G3支持\n"
            "EXE部署支持",
        )

    def _update_simulation_info(
        self,
        parse_result: GCodeParseResult,
        simulation_result: SimulationResult,
    ) -> None:
        """Update the bottom information panel from parser and simulator output."""
        position = simulation_result.final_position
        self.control_panel.current_position_label.setText(
            f"X{position.x:.3f}  Y{position.y:.3f}  Z{position.z:.3f}"
        )
        self.control_panel.current_line_label.setText(self._current_line_text(parse_result))
        self.control_panel.path_length_label.setText(
            f"{simulation_result.total_path_length:.3f} mm"
        )
        self.control_panel.parse_status_label.setText(
            "有警告" if parse_result.warnings else "成功"
        )
        if simulation_result.plane == "XZ":
            self.control_panel.current_position_label.setText(
                f"X{position.x:.3f}  Z{position.z:.3f}"
            )
            self.control_panel.mode_label.setText("车削仿真")
        else:
            self.control_panel.mode_label.setText("铣削仿真")
        self.control_panel.entity_count_label.setText("0")
        self.control_panel.drawing_bounds_label.setText("无")
        self.latest_simulation_info = self._simulation_info_dict(parse_result, simulation_result)

    def _update_dxf_info(self, result: DxfReadResult) -> None:
        """Update the bottom information panel for DXF preview mode."""
        self.control_panel.current_position_label.setText("当前模式 DXF图纸预览")
        self.control_panel.current_line_label.setText("DXF图纸预览")
        self.control_panel.path_length_label.setText("不适用")
        self.control_panel.parse_status_label.setText(
            "有警告" if result.warnings else "成功"
        )
        self.control_panel.mode_label.setText("DXF图纸预览")
        self.control_panel.entity_count_label.setText(str(result.entity_count))
        self.control_panel.drawing_bounds_label.setText(self._dxf_bounds_text(result))

    def _current_line_text(self, result: GCodeParseResult) -> str:
        """Format parsed line counts for the information panel."""
        if not result.commands:
            return "无有效G代码"
        return f"有效 {result.valid_line_count} / 总 {result.total_line_count} 行"

    def _current_command_text(self, result: GCodeParseResult) -> str:
        """Format the last parsed command line for the simulation info dialog."""
        if not result.commands:
            return "无有效G代码"
        command = result.commands[-1]
        return f"第 {command.line_number} 行 / {command.raw_line}"

    def _simulation_info_dict(
        self,
        parse_result: GCodeParseResult,
        simulation_result: SimulationResult,
    ) -> dict[str, str]:
        """Build the latest simulation information for the dialog."""
        position = simulation_result.final_position
        if simulation_result.plane == "XZ":
            coordinate_text = f"X{position.x:.3f}  Z{position.z:.3f}"
            mode_text = "车削仿真"
        else:
            coordinate_text = f"X{position.x:.3f}  Y{position.y:.3f}  Z{position.z:.3f}"
            mode_text = "铣削仿真"

        entity_count = self.current_dxf_result.entity_count if self.current_dxf_result else 0
        drawing_bounds = self._dxf_bounds_text(self.current_dxf_result) if self.current_dxf_result else "无"
        return {
            "当前坐标": coordinate_text,
            "当前行": self._current_command_text(parse_result),
            "路径长度": f"{simulation_result.total_path_length:.3f} mm",
            "解析状态": "有警告" if parse_result.warnings else "成功",
            "当前模式": mode_text,
            "图元数量": str(entity_count),
            "图纸范围": drawing_bounds,
            "代码行数": f"有效 {parse_result.valid_line_count} / 总 {parse_result.total_line_count} 行",
            "警告数量": str(len(parse_result.warnings)),
        }

    def _dxf_bounds_text(self, result: DxfReadResult) -> str:
        """Format DXF bounds for the information panel."""
        if result.bounds is None:
            return "无"
        min_x, min_y, max_x, max_y = result.bounds
        return f"X{min_x:.3f}~{max_x:.3f}  Y{min_y:.3f}~{max_y:.3f}"

    def _current_simulation_plane(self) -> str:
        """Return the plot plane implied by the current machining mode."""
        return "XZ" if self.control_panel.parameters().machining_mode == "车削模式" else "XY"

    def _simulation_plane_from_result(self, parse_result: GCodeParseResult) -> str:
        """Use explicit G17/G18 plane commands first, then fall back to the UI mode."""
        plane = self._current_simulation_plane()
        for command in parse_result.commands:
            if command.command == "G17":
                plane = "XY"
            elif command.command == "G18":
                plane = "XZ"
        return plane

    def _short_mode(self, machining_mode: str) -> str:
        """Return a compact machining mode label for status messages."""
        return "车削" if machining_mode == "车削模式" else "铣削"

    def _simulation_status_text(
        self,
        parse_result: GCodeParseResult,
        simulation_result: SimulationResult,
    ) -> str:
        """Format the status bar text for a completed simulation."""
        warning_text = (
            f"存在 {len(parse_result.warnings)} 条警告"
            if parse_result.warnings
            else "警告 0 条"
        )
        return (
            "仿真完成："
            f"运动指令 {parse_result.motion_count} 条，"
            f"路径长度 {simulation_result.total_path_length:.3f} mm，"
            f"{warning_text}"
        )

    def _set_status(self, message: str) -> None:
        """Update both the status label and the Qt status tip area."""
        self.status_label.setText(message)
        self.statusBar().showMessage(message, 5000)

    def _run_demo_effects(self) -> list[str]:
        """Trigger optional image/audio effects without interrupting the workflow."""
        try:
            return self.demo_effects.play_easter_egg()
        except Exception as exc:
            return [f"演示效果已跳过：{exc}"]

    def _apply_style(self) -> None:
        """Apply a clean industrial software look with readable contrast."""
        self.setStyleSheet(APP_STYLE)
