"""Main PySide6 window for PdfEditor with clean top menu bar and left editing sidebar."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QColor,
    QDragEnterEvent,
    QDropEvent,
    QKeySequence,
)
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..core.compressor import compress_pdf, format_size
from ..core.converter import CONVERTIBLE_EXTENSIONS, convert_to_pdf, is_convertible
from ..core.document import PdfDocumentService, parse_page_range
from ..core.i18n import get_i18n, t
from ..core.models import (
    AVAILABLE_FONTS,
    AnnotationItem,
    DocumentEditSession,
    RectNorm,
    ToolKind,
)
from ..core.presets import PRESETS
from . import load_app_icon
from .about_dialog import AboutDialog
from .canvas import PdfCanvasWidget
from .setup_dialog import SetupDialog


class MainWindow(QMainWindow):
    """Primary PDF editor window: clean menu bar on top, all editing controls in left sidebar."""

    def __init__(self, initial_file: Path | None = None) -> None:
        super().__init__()
        self._doc = PdfDocumentService()
        self._session = DocumentEditSession()
        self._page_index: int = 0
        self._zoom: float = 1.0
        self._active_color: str = "#D1242F"
        self._fill_color: str = "#FEE2E2"
        self._current_tool: ToolKind = ToolKind.PAN
        self._continuous_mode: bool = True
        self._page_canvases: list[PdfCanvasWidget] = []
        self._syncing_scroll: bool = False

        self.setWindowIcon(load_app_icon())
        self.resize(1240, 840)
        self.setAcceptDrops(True)

        self._build_menus()
        self._build_ui()
        self._retranslate_ui()
        self._update_controls_state()

        if initial_file is not None:
            self.open_path(initial_file)

    # ------------------------------------------------------------------ Menu bar (top only)

    def _build_menus(self) -> None:
        mb = self.menuBar()

        # File menu
        self._menu_file = mb.addMenu("")
        self._act_open = QAction(self)
        self._act_open.setShortcut(QKeySequence.StandardKey.Open)
        self._act_open.triggered.connect(self._on_open_pdf)
        self._menu_file.addAction(self._act_open)

        self._act_save = QAction(self)
        self._act_save.setShortcut(QKeySequence.StandardKey.Save)
        self._act_save.triggered.connect(self._on_save)
        self._menu_file.addAction(self._act_save)

        self._act_save_as = QAction(self)
        self._act_save_as.setShortcut(QKeySequence("Ctrl+Shift+S"))
        self._act_save_as.triggered.connect(self._on_save_as)
        self._menu_file.addAction(self._act_save_as)

        self._menu_file.addSeparator()

        self._act_convert = QAction(self)
        self._act_convert.triggered.connect(self._on_convert_file)
        self._menu_file.addAction(self._act_convert)

        self._menu_file.addSeparator()

        self._act_exit = QAction(self)
        self._act_exit.setShortcut(QKeySequence.StandardKey.Quit)
        self._act_exit.triggered.connect(self.close)
        self._menu_file.addAction(self._act_exit)

        # Edit menu
        self._menu_edit = mb.addMenu("")
        self._act_undo = QAction(self)
        self._act_undo.setShortcut(QKeySequence.StandardKey.Undo)
        self._act_undo.triggered.connect(self._on_undo)
        self._menu_edit.addAction(self._act_undo)

        self._act_redo = QAction(self)
        self._act_redo.setShortcut(QKeySequence.StandardKey.Redo)
        self._act_redo.triggered.connect(self._on_redo)
        self._menu_edit.addAction(self._act_redo)

        self._menu_edit.addSeparator()

        self._act_clear_page = QAction(self)
        self._act_clear_page.triggered.connect(self._on_clear_page)
        self._menu_edit.addAction(self._act_clear_page)

        # Pages menu
        self._menu_pages = mb.addMenu("")
        self._act_rot_left = QAction(self)
        self._act_rot_left.triggered.connect(lambda: self._on_rotate_page(-90))
        self._menu_pages.addAction(self._act_rot_left)

        self._act_rot_right = QAction(self)
        self._act_rot_right.triggered.connect(lambda: self._on_rotate_page(90))
        self._menu_pages.addAction(self._act_rot_right)

        self._menu_pages.addSeparator()

        self._act_insert_blank = QAction(self)
        self._act_insert_blank.triggered.connect(self._on_insert_blank_page)
        self._menu_pages.addAction(self._act_insert_blank)

        self._act_insert_pdf = QAction(self)
        self._act_insert_pdf.triggered.connect(self._on_insert_pdf_pages)
        self._menu_pages.addAction(self._act_insert_pdf)

        self._act_move_up = QAction(self)
        self._act_move_up.triggered.connect(lambda: self._on_move_page(-1))
        self._menu_pages.addAction(self._act_move_up)

        self._act_move_down = QAction(self)
        self._act_move_down.triggered.connect(lambda: self._on_move_page(1))
        self._menu_pages.addAction(self._act_move_down)

        self._act_delete_page = QAction(self)
        self._act_delete_page.triggered.connect(self._on_delete_page)
        self._menu_pages.addAction(self._act_delete_page)

        self._act_extract_pages = QAction(self)
        self._act_extract_pages.triggered.connect(self._on_extract_pages)
        self._menu_pages.addAction(self._act_extract_pages)

        self._menu_pages.addSeparator()

        self._act_watermark = QAction(self)
        self._act_watermark.triggered.connect(self._on_apply_watermark)
        self._menu_pages.addAction(self._act_watermark)

        self._menu_pages.addSeparator()

        self._act_continuous_view = QAction(self)
        self._act_continuous_view.setCheckable(True)
        self._act_continuous_view.setChecked(True)
        self._act_continuous_view.toggled.connect(self._on_toggle_continuous_view)
        self._menu_pages.addAction(self._act_continuous_view)

        # Tools menu
        self._menu_tools = mb.addMenu("")
        self._downsize_actions: list[tuple[str, QAction]] = []
        for preset in PRESETS:
            act = QAction(self)
            act.triggered.connect(lambda _checked=False, k=preset.key: self._on_downsize_current(k))
            self._menu_tools.addAction(act)
            self._downsize_actions.append((preset.key, act))

        self._menu_tools.addSeparator()

        self._act_windows_integration = QAction(self)
        self._act_windows_integration.triggered.connect(self._on_open_setup)
        self._menu_tools.addAction(self._act_windows_integration)

        # Language menu
        self._menu_lang = mb.addMenu("")
        self._lang_group = QActionGroup(self)
        self._lang_group.setExclusive(True)
        self._act_lang_cs = QAction(self)
        self._act_lang_cs.setCheckable(True)
        self._act_lang_cs.triggered.connect(lambda: self._on_switch_language("cs"))
        self._lang_group.addAction(self._act_lang_cs)
        self._menu_lang.addAction(self._act_lang_cs)

        self._act_lang_en = QAction(self)
        self._act_lang_en.setCheckable(True)
        self._act_lang_en.triggered.connect(lambda: self._on_switch_language("en"))
        self._lang_group.addAction(self._act_lang_en)
        self._menu_lang.addAction(self._act_lang_en)

        # Help menu
        self._menu_help = mb.addMenu("")
        self._act_about = QAction(self)
        self._act_about.triggered.connect(self._on_about)
        self._menu_help.addAction(self._act_about)

    # ------------------------------------------------------------------ Main layout (Left sidebar + Canvas)

    def _build_ui(self) -> None:
        root_widget = QWidget()
        root_layout = QHBoxLayout(root_widget)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        self.setCentralWidget(root_widget)

        # Left scrollable editing sidebar
        self._sidebar_scroll = QScrollArea()
        self._sidebar_scroll.setWidgetResizable(True)
        self._sidebar_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._sidebar_scroll.setFixedWidth(324)
        self._sidebar_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._sidebar_scroll.setStyleSheet(
            "QScrollArea { background: #F6F8FA; border-right: 1px solid #D0D7DE; }"
        )

        self._sidebar = QWidget()
        self._sidebar.setStyleSheet("QWidget { background: #F6F8FA; }")
        side_layout = QVBoxLayout(self._sidebar)
        side_layout.setContentsMargins(10, 10, 14, 12)
        side_layout.setSpacing(10)

        # Section 1: Grouped Tools
        self._grp_tools = QGroupBox()
        tools_root = QVBoxLayout(self._grp_tools)
        tools_root.setSpacing(6)

        self._tool_btn_group = QButtonGroup(self)
        self._tool_btn_group.setExclusive(True)
        self._tool_buttons: dict[ToolKind, QPushButton] = {}

        tool_style = (
            "QPushButton { background: #FFFFFF; color: #1F2328; border: 1px solid #D0D7DE; "
            "border-radius: 5px; padding: 6px 8px; font-size: 12px; text-align: left; }"
            "QPushButton:hover { background: #EEF2F6; }"
            "QPushButton:checked { background: #1F2328; color: #FFFFFF; border-color: #1F2328; font-weight: 600; }"
        )
        redact_style = (
            "QPushButton { background: #FFFFFF; color: #1F2328; border: 1px solid #F3B3B8; "
            "border-radius: 5px; padding: 6px 8px; font-size: 12px; text-align: left; }"
            "QPushButton:hover { background: #FFF1F2; }"
            "QPushButton:checked { background: #B42318; color: #FFFFFF; border-color: #B42318; font-weight: 600; }"
        )
        sub_lbl_style = "color: #59636E; font-size: 11px; font-weight: 600; margin-top: 2px;"
        redact_lbl_style = "color: #B42318; font-size: 11px; font-weight: 600; margin-top: 4px;"

        def make_tool_btn(kind: ToolKind, destructive: bool = False) -> QPushButton:
            btn = QPushButton()
            btn.setCheckable(True)
            btn.setStyleSheet(redact_style if destructive else tool_style)
            btn.clicked.connect(lambda _checked=False, k=kind: self._select_tool(k))
            self._tool_btn_group.addButton(btn)
            self._tool_buttons[kind] = btn
            return btn

        def make_divider() -> QFrame:
            line = QFrame()
            line.setFrameShape(QFrame.Shape.HLine)
            line.setStyleSheet("color: #E5E7EB;")
            return line

        # Subgroup 1: Page
        self._lbl_grp_page = QLabel()
        self._lbl_grp_page.setStyleSheet(sub_lbl_style)
        tools_root.addWidget(self._lbl_grp_page)
        grid_page = QGridLayout()
        grid_page.setSpacing(6)
        grid_page.setColumnStretch(0, 1)
        grid_page.setColumnStretch(1, 1)
        grid_page.addWidget(make_tool_btn(ToolKind.PAN), 0, 0)
        grid_page.addWidget(make_tool_btn(ToolKind.SELECT), 0, 1)
        grid_page.addWidget(make_tool_btn(ToolKind.CROP), 1, 0)
        grid_page.addWidget(make_tool_btn(ToolKind.IMAGE), 1, 1)
        tools_root.addLayout(grid_page)

        tools_root.addWidget(make_divider())

        # Subgroup 2: Shapes & Lines
        self._lbl_grp_shapes = QLabel()
        self._lbl_grp_shapes.setStyleSheet(sub_lbl_style)
        tools_root.addWidget(self._lbl_grp_shapes)
        grid_shapes = QGridLayout()
        grid_shapes.setSpacing(6)
        grid_shapes.setColumnStretch(0, 1)
        grid_shapes.setColumnStretch(1, 1)
        grid_shapes.addWidget(make_tool_btn(ToolKind.FREEHAND), 0, 0)
        grid_shapes.addWidget(make_tool_btn(ToolKind.LINE), 0, 1)
        grid_shapes.addWidget(make_tool_btn(ToolKind.ARROW), 1, 0)
        grid_shapes.addWidget(make_tool_btn(ToolKind.RECT), 1, 1)
        grid_shapes.addWidget(make_tool_btn(ToolKind.ELLIPSE), 2, 0)
        grid_shapes.addWidget(make_tool_btn(ToolKind.POLYGON), 2, 1)
        tools_root.addLayout(grid_shapes)

        tools_root.addWidget(make_divider())

        # Subgroup 3: Text & Markup
        self._lbl_grp_text = QLabel()
        self._lbl_grp_text.setStyleSheet(sub_lbl_style)
        tools_root.addWidget(self._lbl_grp_text)
        grid_text = QGridLayout()
        grid_text.setSpacing(6)
        grid_text.setColumnStretch(0, 1)
        grid_text.setColumnStretch(1, 1)
        grid_text.addWidget(make_tool_btn(ToolKind.TEXT), 0, 0)
        grid_text.addWidget(make_tool_btn(ToolKind.HIGHLIGHT), 0, 1)
        tools_root.addLayout(grid_text)

        tools_root.addWidget(make_divider())

        # Subgroup 4: Permanent Erase (Irreversible)
        self._lbl_grp_redact = QLabel()
        self._lbl_grp_redact.setStyleSheet(redact_lbl_style)
        tools_root.addWidget(self._lbl_grp_redact)
        grid_redact = QGridLayout()
        grid_redact.setSpacing(6)
        grid_redact.setColumnStretch(0, 1)
        grid_redact.setColumnStretch(1, 1)
        grid_redact.addWidget(make_tool_btn(ToolKind.REDACT_BLACK, destructive=True), 0, 0)
        grid_redact.addWidget(make_tool_btn(ToolKind.REDACT_WHITE, destructive=True), 0, 1)
        tools_root.addLayout(grid_redact)

        self._tool_buttons[ToolKind.PAN].setChecked(True)
        side_layout.addWidget(self._grp_tools)

        # Section 2: Line & Shape properties (context-sensitive)
        self._grp_shape = QGroupBox()
        shape_layout = QVBoxLayout(self._grp_shape)
        shape_layout.setSpacing(8)

        self._color_btn = QPushButton()
        self._color_btn.clicked.connect(self._on_pick_color)
        shape_layout.addWidget(self._color_btn)

        self._stroke_row_widget = QWidget()
        width_row = QHBoxLayout(self._stroke_row_widget)
        width_row.setContentsMargins(0, 0, 0, 0)
        self._stroke_lbl = QLabel()
        self._stroke_spin = QSpinBox()
        self._stroke_spin.setRange(1, 24)
        self._stroke_spin.setValue(3)
        self._stroke_spin.valueChanged.connect(self._sync_all_canvases_settings)
        width_row.addWidget(self._stroke_lbl)
        width_row.addWidget(self._stroke_spin)
        shape_layout.addWidget(self._stroke_row_widget)

        self._fill_check = QCheckBox()
        self._fill_check.toggled.connect(self._on_fill_toggled)
        shape_layout.addWidget(self._fill_check)

        self._fill_color_btn = QPushButton()
        self._fill_color_btn.clicked.connect(self._on_pick_fill_color)
        self._fill_color_btn.setEnabled(False)
        shape_layout.addWidget(self._fill_color_btn)

        side_layout.addWidget(self._grp_shape)

        # Section 3: Text Style properties (context-sensitive)
        self._grp_text = QGroupBox()
        text_layout = QVBoxLayout(self._grp_text)
        text_layout.setSpacing(8)

        self._text_color_btn = QPushButton()
        self._text_color_btn.clicked.connect(self._on_pick_color)
        text_layout.addWidget(self._text_color_btn)

        font_row = QHBoxLayout()
        self._font_family_lbl = QLabel()
        self._font_combo = QComboBox()
        self._font_combo.addItems(list(AVAILABLE_FONTS))
        self._font_combo.currentTextChanged.connect(self._sync_all_canvases_settings)
        font_row.addWidget(self._font_family_lbl)
        font_row.addWidget(self._font_combo, stretch=1)
        text_layout.addLayout(font_row)

        size_row = QHBoxLayout()
        self._font_size_lbl = QLabel()
        self._font_spin = QSpinBox()
        self._font_spin.setRange(8, 72)
        self._font_spin.setValue(16)
        self._font_spin.valueChanged.connect(self._sync_all_canvases_settings)
        size_row.addWidget(self._font_size_lbl)
        size_row.addWidget(self._font_spin)
        text_layout.addLayout(size_row)

        style_row = QHBoxLayout()
        style_row.setSpacing(6)
        toggle_style = (
            "QPushButton { background: #FFFFFF; border: 1px solid #D0D7DE; border-radius: 4px; "
            "padding: 5px 10px; min-width: 34px; }"
            "QPushButton:checked { background: #1F2328; color: #FFFFFF; border-color: #1F2328; }"
        )
        self._btn_bold = QPushButton()
        self._btn_bold.setCheckable(True)
        self._btn_bold.setStyleSheet(toggle_style + "QPushButton { font-weight: 700; }")
        self._btn_bold.toggled.connect(self._sync_all_canvases_settings)
        style_row.addWidget(self._btn_bold)

        self._btn_italic = QPushButton()
        self._btn_italic.setCheckable(True)
        self._btn_italic.setStyleSheet(toggle_style + "QPushButton { font-style: italic; }")
        self._btn_italic.toggled.connect(self._sync_all_canvases_settings)
        style_row.addWidget(self._btn_italic)

        self._btn_underline = QPushButton()
        self._btn_underline.setCheckable(True)
        self._btn_underline.setStyleSheet(
            toggle_style + "QPushButton { text-decoration: underline; }"
        )
        self._btn_underline.toggled.connect(self._sync_all_canvases_settings)
        style_row.addWidget(self._btn_underline)
        style_row.addStretch()
        text_layout.addLayout(style_row)

        side_layout.addWidget(self._grp_text)

        # Section 4: Page & Zoom navigation
        self._grp_view = QGroupBox()
        view_layout = QVBoxLayout(self._grp_view)
        view_layout.setSpacing(6)

        self._page_lbl = QLabel()
        self._page_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._page_lbl.setStyleSheet("font-weight: 600;")
        view_layout.addWidget(self._page_lbl)

        page_row = QHBoxLayout()
        self._btn_prev_page = QPushButton()
        self._btn_prev_page.clicked.connect(self._on_prev_page)
        self._btn_next_page = QPushButton()
        self._btn_next_page.clicked.connect(self._on_next_page)
        page_row.addWidget(self._btn_prev_page)
        page_row.addWidget(self._btn_next_page)
        view_layout.addLayout(page_row)

        zoom_row = QHBoxLayout()
        self._btn_zoom_out = QPushButton()
        self._btn_zoom_out.clicked.connect(lambda: self._on_zoom_factor(1.0 / 1.15))
        self._btn_zoom_fit = QPushButton()
        self._btn_zoom_fit.clicked.connect(self._on_zoom_fit)
        self._btn_zoom_in = QPushButton()
        self._btn_zoom_in.clicked.connect(lambda: self._on_zoom_factor(1.15))
        zoom_row.addWidget(self._btn_zoom_out)
        zoom_row.addWidget(self._btn_zoom_fit)
        zoom_row.addWidget(self._btn_zoom_in)
        view_layout.addLayout(zoom_row)

        side_layout.addWidget(self._grp_view)

        # Section 5: Page Actions (bottom-left card)
        self._grp_page_ops = QGroupBox()
        ops_grid = QGridLayout(self._grp_page_ops)
        ops_grid.setSpacing(6)
        ops_grid.setColumnStretch(0, 1)
        ops_grid.setColumnStretch(1, 1)

        ops_btn_style = (
            "QPushButton { background: #FFFFFF; color: #1F2328; border: 1px solid #D0D7DE; "
            "border-radius: 5px; padding: 5px 6px; font-size: 12px; }"
            "QPushButton:hover { background: #EEF2F6; }"
            "QPushButton:disabled { color: #9CA3AF; background: #F3F4F6; }"
        )
        ops_danger_style = (
            "QPushButton { background: #FFFFFF; color: #B42318; border: 1px solid #F3B3B8; "
            "border-radius: 5px; padding: 5px 6px; font-size: 12px; }"
            "QPushButton:hover { background: #FFF1F2; }"
            "QPushButton:disabled { color: #9CA3AF; border-color: #D0D7DE; background: #F3F4F6; }"
        )

        self._btn_rot_left = QPushButton("⟲ 90°")
        self._btn_rot_left.setStyleSheet(ops_btn_style)
        self._btn_rot_left.clicked.connect(lambda: self._on_rotate_page(-90))
        ops_grid.addWidget(self._btn_rot_left, 0, 0)

        self._btn_rot_right = QPushButton("⟳ 90°")
        self._btn_rot_right.setStyleSheet(ops_btn_style)
        self._btn_rot_right.clicked.connect(lambda: self._on_rotate_page(90))
        ops_grid.addWidget(self._btn_rot_right, 0, 1)

        self._btn_insert_blank = QPushButton()
        self._btn_insert_blank.setStyleSheet(ops_btn_style)
        self._btn_insert_blank.clicked.connect(self._on_insert_blank_page)
        ops_grid.addWidget(self._btn_insert_blank, 1, 0)

        self._btn_insert_pdf = QPushButton()
        self._btn_insert_pdf.setStyleSheet(ops_btn_style)
        self._btn_insert_pdf.clicked.connect(self._on_insert_pdf_pages)
        ops_grid.addWidget(self._btn_insert_pdf, 1, 1)

        self._btn_move_up = QPushButton()
        self._btn_move_up.setStyleSheet(ops_btn_style)
        self._btn_move_up.clicked.connect(lambda: self._on_move_page(-1))
        ops_grid.addWidget(self._btn_move_up, 2, 0)

        self._btn_move_down = QPushButton()
        self._btn_move_down.setStyleSheet(ops_btn_style)
        self._btn_move_down.clicked.connect(lambda: self._on_move_page(1))
        ops_grid.addWidget(self._btn_move_down, 2, 1)

        self._btn_extract_pages = QPushButton()
        self._btn_extract_pages.setStyleSheet(ops_btn_style)
        self._btn_extract_pages.clicked.connect(self._on_extract_pages)
        ops_grid.addWidget(self._btn_extract_pages, 3, 0)

        self._btn_delete_page = QPushButton()
        self._btn_delete_page.setStyleSheet(ops_danger_style)
        self._btn_delete_page.clicked.connect(self._on_delete_page)
        ops_grid.addWidget(self._btn_delete_page, 3, 1)

        self._btn_watermark = QPushButton()
        self._btn_watermark.setStyleSheet(ops_btn_style)
        self._btn_watermark.clicked.connect(self._on_apply_watermark)
        ops_grid.addWidget(self._btn_watermark, 4, 0, 1, 2)

        side_layout.addWidget(self._grp_page_ops)
        side_layout.addStretch()

        self._sidebar_scroll.setWidget(self._sidebar)
        root_layout.addWidget(self._sidebar_scroll)

        # Right side: Welcome / Document canvas stack
        self._stack = QStackedWidget()
        root_layout.addWidget(self._stack, stretch=1)

        # Page 0: Empty welcome state
        welcome = QWidget()
        welcome_layout = QVBoxLayout(welcome)
        welcome_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        welcome_layout.setSpacing(14)

        self._empty_headline = QLabel()
        self._empty_headline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_headline.setStyleSheet("font-size: 22px; font-weight: 700; color: #1F2328;")
        welcome_layout.addWidget(self._empty_headline)

        self._empty_subtext = QLabel()
        self._empty_subtext.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_subtext.setStyleSheet("font-size: 13px; color: #59636E;")
        welcome_layout.addWidget(self._empty_subtext)

        btn_row = QHBoxLayout()
        btn_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        btn_row.setSpacing(10)

        self._empty_open_btn = QPushButton()
        self._empty_open_btn.setStyleSheet(
            "QPushButton { background: #D1242F; color: #FFFFFF; font-weight: 600; "
            "padding: 10px 20px; border-radius: 6px; border: none; }"
            "QPushButton:hover { background: #A40E26; }"
        )
        self._empty_open_btn.clicked.connect(self._on_open_pdf)
        btn_row.addWidget(self._empty_open_btn)

        self._empty_convert_btn = QPushButton()
        self._empty_convert_btn.setStyleSheet("QPushButton { padding: 10px 18px; }")
        self._empty_convert_btn.clicked.connect(self._on_convert_file)
        btn_row.addWidget(self._empty_convert_btn)

        self._empty_setup_btn = QPushButton()
        self._empty_setup_btn.setStyleSheet("QPushButton { padding: 10px 18px; }")
        self._empty_setup_btn.clicked.connect(self._on_open_setup)
        btn_row.addWidget(self._empty_setup_btn)

        welcome_layout.addLayout(btn_row)
        self._stack.addWidget(welcome)

        # Page 1: Scrollable PDF canvas with floating corner zoom overlay
        self._canvas_host = QWidget()
        host_layout = QVBoxLayout(self._canvas_host)
        host_layout.setContentsMargins(0, 0, 0, 0)
        host_layout.setSpacing(0)

        self._scroll = QScrollArea()
        self._scroll.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        self._scroll.setWidgetResizable(True)
        self._scroll.setStyleSheet("QScrollArea { background: #E5E7EB; border: none; }")
        self._scroll.verticalScrollBar().valueChanged.connect(self._on_scroll_changed)

        self._pages_container = QWidget()
        self._pages_container.setStyleSheet("QWidget { background: #E5E7EB; }")
        self._pages_layout = QVBoxLayout(self._pages_container)
        self._pages_layout.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        self._pages_layout.setContentsMargins(24, 24, 24, 36)
        self._pages_layout.setSpacing(18)
        self._scroll.setWidget(self._pages_container)
        host_layout.addWidget(self._scroll)

        # Floating bottom-right zoom pill (- | 100% | +)
        self._zoom_overlay = QFrame(self._canvas_host)
        self._zoom_overlay.setStyleSheet(
            "QFrame { background: rgba(31, 35, 40, 220); border-radius: 8px; }"
            "QPushButton { background: transparent; color: #FFFFFF; border: none; "
            "font-size: 15px; font-weight: 700; padding: 6px 10px; min-width: 28px; }"
            "QPushButton:hover { background: rgba(255, 255, 255, 35); border-radius: 6px; }"
        )
        zoom_ov_layout = QHBoxLayout(self._zoom_overlay)
        zoom_ov_layout.setContentsMargins(4, 3, 4, 3)
        zoom_ov_layout.setSpacing(2)

        self._ov_zoom_out = QPushButton("−")
        self._ov_zoom_out.clicked.connect(lambda: self._on_zoom_factor(1.0 / 1.15))
        zoom_ov_layout.addWidget(self._ov_zoom_out)

        self._ov_zoom_pct = QPushButton("100%")
        self._ov_zoom_pct.setStyleSheet(
            "QPushButton { font-size: 12px; font-weight: 600; min-width: 46px; padding: 6px 6px; }"
        )
        self._ov_zoom_pct.clicked.connect(self._on_zoom_fit)
        zoom_ov_layout.addWidget(self._ov_zoom_pct)

        self._ov_zoom_in = QPushButton("+")
        self._ov_zoom_in.clicked.connect(lambda: self._on_zoom_factor(1.15))
        zoom_ov_layout.addWidget(self._ov_zoom_in)

        self._zoom_overlay.adjustSize()
        self._zoom_overlay.raise_()

        self._stack.addWidget(self._canvas_host)

        self._update_color_button_style(self._color_btn, self._active_color)
        self._update_color_button_style(self._text_color_btn, self._active_color)
        self._update_color_button_style(self._fill_color_btn, self._fill_color)
        self._update_tool_property_visibility(self._current_tool)

    def _retranslate_ui(self) -> None:
        self._update_window_title()

        self._menu_file.setTitle(t("menu.file"))
        self._act_open.setText(t("menu.file.open"))
        self._act_save.setText(t("menu.file.save"))
        self._act_save_as.setText(t("menu.file.save_as"))
        self._act_convert.setText(t("menu.file.convert_to_pdf"))
        self._act_exit.setText(t("menu.file.exit"))

        self._menu_edit.setTitle(t("menu.edit"))
        self._act_undo.setText(t("menu.edit.undo"))
        self._act_redo.setText(t("menu.edit.redo"))
        self._act_clear_page.setText(t("menu.edit.clear_page"))

        self._menu_pages.setTitle(t("menu.pages"))
        self._act_rot_left.setText(t("menu.pages.rotate_left"))
        self._act_rot_right.setText(t("menu.pages.rotate_right"))
        self._act_insert_blank.setText(t("menu.pages.insert_blank"))
        self._act_insert_pdf.setText(t("menu.pages.insert_pdf"))
        self._act_move_up.setText(t("menu.pages.move_up"))
        self._act_move_down.setText(t("menu.pages.move_down"))
        self._act_delete_page.setText(t("menu.pages.delete"))
        self._act_extract_pages.setText(t("menu.pages.extract"))
        self._act_watermark.setText(t("menu.pages.watermark"))
        self._act_continuous_view.setText(t("menu.pages.continuous_view"))
        self._btn_rot_left.setToolTip(t("menu.pages.rotate_left"))
        self._btn_rot_right.setToolTip(t("menu.pages.rotate_right"))

        self._grp_page_ops.setTitle(t("sidebar.page_ops_section"))
        self._btn_insert_blank.setText(t("page_ops.blank"))
        self._btn_insert_blank.setToolTip(t("menu.pages.insert_blank"))
        self._btn_insert_pdf.setText(t("page_ops.from_pdf"))
        self._btn_insert_pdf.setToolTip(t("menu.pages.insert_pdf"))
        self._btn_move_up.setText(t("page_ops.move_up"))
        self._btn_move_up.setToolTip(t("menu.pages.move_up"))
        self._btn_move_down.setText(t("page_ops.move_down"))
        self._btn_move_down.setToolTip(t("menu.pages.move_down"))
        self._btn_extract_pages.setText(t("page_ops.extract"))
        self._btn_extract_pages.setToolTip(t("menu.pages.extract"))
        self._btn_delete_page.setText(t("page_ops.delete"))
        self._btn_delete_page.setToolTip(t("menu.pages.delete"))
        self._btn_watermark.setText(t("page_ops.watermark"))
        self._btn_watermark.setToolTip(t("menu.pages.watermark"))

        self._menu_tools.setTitle(t("menu.tools"))
        preset_map = {p.key: p for p in PRESETS}
        for key, act in self._downsize_actions:
            act.setText(t("menu.tools.downsize_preset", preset=preset_map[key].label))
        self._act_windows_integration.setText(t("menu.tools.windows_integration"))

        self._menu_lang.setTitle(t("menu.language"))
        self._act_lang_cs.setText(t("menu.language.cs"))
        self._act_lang_en.setText(t("menu.language.en"))
        current_lang = get_i18n().language
        self._act_lang_cs.setChecked(current_lang == "cs")
        self._act_lang_en.setChecked(current_lang == "en")

        self._menu_help.setTitle(t("menu.help"))
        self._act_about.setText(t("menu.help.about"))

        self._grp_tools.setTitle(t("sidebar.tools_section"))
        self._lbl_grp_page.setText(t("sidebar.group.page"))
        self._lbl_grp_shapes.setText(t("sidebar.group.shapes"))
        self._lbl_grp_text.setText(t("sidebar.group.text"))
        self._lbl_grp_redact.setText(t("sidebar.group.redact"))
        self._grp_shape.setTitle(t("sidebar.shape_section"))
        self._grp_text.setTitle(t("sidebar.text_section"))
        self._grp_view.setTitle(t("sidebar.view_section"))

        for kind, btn in self._tool_buttons.items():
            btn.setText(t(f"tool.{kind.value}"))
            btn.setToolTip(t(f"tool.{kind.value}.tip"))

        self._color_btn.setText(t("toolbar.color"))
        self._text_color_btn.setText(t("toolbar.text_color"))
        self._stroke_lbl.setText(t("toolbar.stroke"))
        self._fill_check.setText(t("toolbar.fill_enable"))
        self._fill_color_btn.setText(t("toolbar.fill_color"))
        self._font_family_lbl.setText(t("toolbar.font_family"))
        self._font_size_lbl.setText(t("toolbar.font_size"))
        self._btn_bold.setText(t("toolbar.bold"))
        self._btn_bold.setToolTip(t("toolbar.bold.tip"))
        self._btn_italic.setText(t("toolbar.italic"))
        self._btn_italic.setToolTip(t("toolbar.italic.tip"))
        self._btn_underline.setText(t("toolbar.underline"))
        self._btn_underline.setToolTip(t("toolbar.underline.tip"))

        self._btn_prev_page.setText(t("toolbar.prev_page"))
        self._btn_next_page.setText(t("toolbar.next_page"))
        self._btn_zoom_out.setText(t("toolbar.zoom_out"))
        self._btn_zoom_fit.setText(t("toolbar.zoom_fit"))
        self._btn_zoom_in.setText(t("toolbar.zoom_in"))
        self._ov_zoom_out.setToolTip(t("toolbar.zoom_out"))
        self._ov_zoom_pct.setToolTip(t("toolbar.zoom_fit"))
        self._ov_zoom_in.setToolTip(t("toolbar.zoom_in"))

        self._empty_headline.setText(t("empty.headline"))
        self._empty_subtext.setText(t("empty.subtext"))
        self._empty_open_btn.setText(t("empty.open_button"))
        self._empty_convert_btn.setText(t("empty.convert_button"))
        self._empty_setup_btn.setText(t("empty.setup_button"))

        self._update_page_indicator()
        if not self._doc.is_open:
            self.statusBar().showMessage(t("status.ready"))
        self._fit_sidebar_width()

    def _fit_sidebar_width(self) -> None:
        """Ensure the left sidebar fits every QGroupBox frame plus vertical scrollbar cleanly."""
        self._sidebar.adjustSize()
        needed = self._sidebar.sizeHint().width() + 26
        self._sidebar_scroll.setFixedWidth(max(336, min(380, needed)))

    # ------------------------------------------------------------------ State helpers

    def _update_window_title(self) -> None:
        if self._doc.is_open and self._doc.path is not None:
            key = "app.title_with_file_dirty" if self._session.is_dirty else "app.title_with_file"
            self.setWindowTitle(t(key, filename=self._doc.path.name))
        else:
            self.setWindowTitle(t("app.title"))

    def _update_page_indicator(self) -> None:
        if self._doc.is_open:
            self._page_lbl.setText(
                t(
                    "toolbar.page_indicator",
                    current=self._page_index + 1,
                    total=self._doc.page_count,
                )
            )
        else:
            self._page_lbl.setText(t("toolbar.no_document"))

    def _update_controls_state(self) -> None:
        opened = self._doc.is_open
        self._stack.setCurrentIndex(1 if opened else 0)
        self._act_save.setEnabled(opened)
        self._act_save_as.setEnabled(opened)
        self._act_undo.setEnabled(opened and self._session.can_undo)
        self._act_redo.setEnabled(opened and self._session.can_redo)
        self._act_clear_page.setEnabled(
            opened and not self._session.page_edits(self._page_index).is_empty
        )
        for _key, act in self._downsize_actions:
            act.setEnabled(opened)
        self._act_rot_left.setEnabled(opened)
        self._act_rot_right.setEnabled(opened)
        self._act_insert_blank.setEnabled(opened)
        self._act_insert_pdf.setEnabled(opened)
        self._act_move_up.setEnabled(opened and self._page_index > 0)
        self._act_move_down.setEnabled(opened and self._page_index < self._doc.page_count - 1)
        self._act_delete_page.setEnabled(opened and self._doc.page_count > 1)
        self._act_extract_pages.setEnabled(opened)
        self._act_watermark.setEnabled(opened)
        self._btn_rot_left.setEnabled(opened)
        self._btn_rot_right.setEnabled(opened)
        self._btn_insert_blank.setEnabled(opened)
        self._btn_insert_pdf.setEnabled(opened)
        self._btn_move_up.setEnabled(opened and self._page_index > 0)
        self._btn_move_down.setEnabled(opened and self._page_index < self._doc.page_count - 1)
        self._btn_extract_pages.setEnabled(opened)
        self._btn_delete_page.setEnabled(opened and self._doc.page_count > 1)
        self._btn_watermark.setEnabled(opened)
        self._btn_prev_page.setEnabled(opened and self._page_index > 0)
        self._btn_next_page.setEnabled(opened and self._page_index < self._doc.page_count - 1)
        self._btn_zoom_in.setEnabled(opened)
        self._btn_zoom_out.setEnabled(opened)
        self._btn_zoom_fit.setEnabled(opened)
        self._update_page_indicator()
        self._update_window_title()

    @staticmethod
    def _update_color_button_style(btn: QPushButton, hex_color: str) -> None:
        c = QColor(hex_color)
        luminance = 0.299 * c.red() + 0.587 * c.green() + 0.114 * c.blue()
        text_color = "#1F2328" if luminance > 155 else "#FFFFFF"
        btn.setStyleSheet(
            f"QPushButton {{ background: {hex_color}; color: {text_color}; "
            "font-weight: 600; padding: 6px 10px; border-radius: 4px; border: 1px solid #9CA3AF; }}"
            "QPushButton:disabled { opacity: 0.45; background: #E5E7EB; color: #9CA3AF; }"
        )

    def _apply_canvas_settings(self, canvas: PdfCanvasWidget) -> None:
        canvas.set_tool(self._current_tool)
        canvas.set_color(self._active_color)
        canvas.set_filled(self._fill_check.isChecked())
        canvas.set_fill_color(self._fill_color)
        canvas.set_stroke_width(float(self._stroke_spin.value()))
        canvas.set_font_family(self._font_combo.currentText())
        canvas.set_font_size(float(self._font_spin.value()))
        canvas.set_bold(self._btn_bold.isChecked())
        canvas.set_italic(self._btn_italic.isChecked())
        canvas.set_underline(self._btn_underline.isChecked())

    def _sync_all_canvases_settings(self, *_args) -> None:
        for canvas in self._page_canvases:
            self._apply_canvas_settings(canvas)

    def _clear_page_canvases(self) -> None:
        while self._pages_layout.count():
            item = self._pages_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self._page_canvases.clear()

    def _create_page_canvas(self, page_idx: int) -> PdfCanvasWidget:
        canvas = PdfCanvasWidget()
        self._apply_canvas_settings(canvas)
        canvas.activated.connect(lambda idx=page_idx: self._set_active_page(idx))
        canvas.annotation_created.connect(
            lambda item, idx=page_idx: self._on_annotation_created(idx, item)
        )
        canvas.annotation_moved.connect(
            lambda a_idx, dx, dy, idx=page_idx: self._on_annotation_moved(idx, a_idx, dx, dy)
        )
        canvas.annotation_deleted.connect(
            lambda a_idx, idx=page_idx: self._on_annotation_deleted(idx, a_idx)
        )
        canvas.crop_selected.connect(lambda rect, idx=page_idx: self._on_crop_selected(idx, rect))
        canvas.zoom_requested.connect(self._on_zoom_factor)
        canvas.pan_requested.connect(self._on_pan_delta)
        canvas.status_hint.connect(lambda msg: self.statusBar().showMessage(msg))
        return canvas

    def _canvas_for_page(self, page_idx: int) -> PdfCanvasWidget | None:
        if self._continuous_mode:
            if 0 <= page_idx < len(self._page_canvases):
                return self._page_canvases[page_idx]
            return None
        if self._page_canvases and page_idx == self._page_index:
            return self._page_canvases[0]
        return None

    def _set_active_page(self, page_idx: int) -> None:
        if 0 <= page_idx < self._doc.page_count and page_idx != self._page_index:
            self._page_index = page_idx
            self._update_controls_state()

    def _scroll_to_page(self, page_idx: int) -> None:
        if not self._continuous_mode:
            return
        canvas = self._canvas_for_page(page_idx)
        if canvas is None:
            return
        self._syncing_scroll = True
        try:
            target_y = max(0, canvas.y() - 18)
            self._scroll.verticalScrollBar().setValue(target_y)
        finally:
            self._syncing_scroll = False

    def _on_scroll_changed(self, _value: int) -> None:
        if self._syncing_scroll or not self._continuous_mode or not self._page_canvases:
            return
        vbar = self._scroll.verticalScrollBar()
        view_center = vbar.value() + (self._scroll.viewport().height() // 2)
        best_idx = self._page_index
        best_dist = float("inf")
        for idx, canvas in enumerate(self._page_canvases):
            page_center = canvas.y() + (canvas.height() // 2)
            dist = abs(page_center - view_center)
            if dist < best_dist:
                best_dist = dist
                best_idx = idx
        if best_idx != self._page_index:
            self._page_index = best_idx
            self._update_controls_state()

    def _on_toggle_continuous_view(self, checked: bool) -> None:
        self._continuous_mode = checked
        if self._doc.is_open:
            self._render_current_page()

    def _render_current_page(self) -> None:
        self._clear_page_canvases()
        if not self._doc.is_open:
            return
        dpi = max(48.0, min(320.0, 110.0 * self._zoom))
        indices = range(self._doc.page_count) if self._continuous_mode else [self._page_index]
        for idx in indices:
            pil_img = self._doc.render_page(idx, dpi=dpi)
            canvas = self._create_page_canvas(idx)
            canvas.set_page_image(pil_img, self._session.page_edits(idx), self._zoom)
            self._pages_layout.addWidget(canvas, alignment=Qt.AlignmentFlag.AlignHCenter)
            self._page_canvases.append(canvas)

        self._ov_zoom_pct.setText(f"{int(round(self._zoom * 100))}%")
        self._reposition_zoom_overlay()
        self._update_controls_state()
        if self._continuous_mode and self._page_index > 0:
            QTimer.singleShot(0, lambda idx=self._page_index: self._scroll_to_page(idx))

    def _reposition_zoom_overlay(self) -> None:
        self._zoom_overlay.adjustSize()
        margin = 22
        x = max(8, self._canvas_host.width() - self._zoom_overlay.width() - margin)
        y = max(8, self._canvas_host.height() - self._zoom_overlay.height() - margin)
        self._zoom_overlay.move(x, y)
        self._zoom_overlay.raise_()

    def _on_pan_delta(self, dx: int, dy: int) -> None:
        hbar = self._scroll.horizontalScrollBar()
        vbar = self._scroll.verticalScrollBar()
        hbar.setValue(hbar.value() - dx)
        vbar.setValue(vbar.value() - dy)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if hasattr(self, "_zoom_overlay"):
            self._reposition_zoom_overlay()

    def _confirm_discard_unsaved(self) -> bool:
        if not self._session.is_dirty or not self._doc.is_open or self._doc.path is None:
            return True
        reply = QMessageBox.question(
            self,
            t("dialog.unsaved.title"),
            t("dialog.unsaved.message", filename=self._doc.path.name),
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel,
        )
        if reply == QMessageBox.StandardButton.Save:
            return self._on_save()
        return reply == QMessageBox.StandardButton.Discard

    # ------------------------------------------------------------------ Actions

    def open_path(self, path: Path) -> None:
        if not self._confirm_discard_unsaved():
            return
        try:
            if path.suffix.lower() != ".pdf" and is_convertible(path):
                res = convert_to_pdf(path)
                self.statusBar().showMessage(
                    t(
                        "status.converted",
                        filename=res.output_path.name,
                        size=format_size(res.output_bytes),
                    )
                )
                path = res.output_path

            pages = self._doc.open(path)
            self._session.reset()
            self._page_index = 0
            self._zoom = 1.0
            self._render_current_page()
            self.statusBar().showMessage(t("status.opened", filename=path.name, pages=pages))
        except Exception as exc:
            QMessageBox.critical(self, t("error.title"), t("error.generic", detail=str(exc)))

    def _on_open_pdf(self) -> None:
        selected, _ = QFileDialog.getOpenFileName(
            self,
            t("dialog.open_pdf.title"),
            "",
            t("dialog.open_pdf.filter"),
        )
        if selected:
            self.open_path(Path(selected))

    def _on_save(self) -> bool:
        if not self._doc.is_open or self._doc.path is None:
            return False
        had_redactions = self._session.has_any_redactions()
        try:
            saved = self._doc.save(self._session)
            self._page_index = min(self._page_index, max(0, self._doc.page_count - 1))
            self._render_current_page()
            key = "status.saved_redacted" if had_redactions else "status.saved"
            self.statusBar().showMessage(t(key, filename=saved.name))
            return True
        except Exception as exc:
            QMessageBox.critical(self, t("error.title"), t("error.generic", detail=str(exc)))
            return False

    def _on_save_as(self) -> bool:
        if not self._doc.is_open or self._doc.path is None:
            return False
        selected, _ = QFileDialog.getSaveFileName(
            self,
            t("dialog.save_pdf.title"),
            str(self._doc.path),
            t("dialog.open_pdf.filter"),
        )
        if not selected:
            return False
        had_redactions = self._session.has_any_redactions()
        try:
            saved = self._doc.save(self._session, output_path=Path(selected))
            self._page_index = min(self._page_index, max(0, self._doc.page_count - 1))
            self._render_current_page()
            key = "status.saved_redacted" if had_redactions else "status.saved"
            self.statusBar().showMessage(t(key, filename=saved.name))
            return True
        except Exception as exc:
            QMessageBox.critical(self, t("error.title"), t("error.generic", detail=str(exc)))
            return False

    def _on_convert_file(self) -> None:
        patterns = " ".join(f"*{ext}" for ext in CONVERTIBLE_EXTENSIONS)
        selected, _ = QFileDialog.getOpenFileName(
            self,
            t("dialog.convert.title"),
            "",
            t("dialog.convert.filter", patterns=patterns),
        )
        if selected:
            self.open_path(Path(selected))

    def _on_downsize_current(self, preset_key: str) -> None:
        if not self._doc.is_open or self._doc.path is None:
            return
        if self._session.is_dirty:
            if not self._confirm_discard_unsaved():
                return
        try:
            res = compress_pdf(self._doc.path, preset_key=preset_key)
            self.statusBar().showMessage(
                t(
                    "status.downsized",
                    filename=res.output_path.name,
                    orig=format_size(res.original_bytes),
                    new=format_size(res.compressed_bytes),
                    pct=f"{res.saved_percent:.0f}",
                )
            )
            QMessageBox.information(
                self,
                t("toast.downsized_title"),
                t(
                    "toast.downsized_detail",
                    filename=res.output_path.name,
                    orig=format_size(res.original_bytes),
                    new=format_size(res.compressed_bytes),
                    pct=f"{res.saved_percent:.0f}",
                ),
            )
        except Exception as exc:
            QMessageBox.critical(self, t("error.title"), t("error.generic", detail=str(exc)))

    def _select_tool(self, kind: ToolKind) -> None:
        self._current_tool = kind
        self._sync_all_canvases_settings()
        self._update_tool_property_visibility(kind)

    def _update_tool_property_visibility(self, kind: ToolKind) -> None:
        """Show only the property controls relevant to the active tool."""
        show_shape = kind in (
            ToolKind.FREEHAND,
            ToolKind.RECT,
            ToolKind.ELLIPSE,
            ToolKind.POLYGON,
            ToolKind.LINE,
            ToolKind.ARROW,
            ToolKind.HIGHLIGHT,
        )
        show_fill = kind in (ToolKind.RECT, ToolKind.ELLIPSE, ToolKind.POLYGON)
        show_stroke = kind in (
            ToolKind.FREEHAND,
            ToolKind.RECT,
            ToolKind.ELLIPSE,
            ToolKind.POLYGON,
            ToolKind.LINE,
            ToolKind.ARROW,
        )
        show_text = kind == ToolKind.TEXT

        self._grp_shape.setVisible(show_shape)
        self._stroke_row_widget.setVisible(show_stroke)
        self._fill_check.setVisible(show_fill)
        self._fill_color_btn.setVisible(show_fill)
        self._grp_text.setVisible(show_text)

    def _on_pick_color(self) -> None:
        chosen = QColorDialog.getColor(QColor(self._active_color), self, t("dialog.color.title"))
        if chosen.isValid():
            self._active_color = chosen.name()
            self._sync_all_canvases_settings()
            self._update_color_button_style(self._color_btn, self._active_color)
            self._update_color_button_style(self._text_color_btn, self._active_color)

    def _on_fill_toggled(self, checked: bool) -> None:
        self._fill_color_btn.setEnabled(checked)
        self._sync_all_canvases_settings()
        self._update_color_button_style(self._fill_color_btn, self._fill_color)

    def _on_pick_fill_color(self) -> None:
        chosen = QColorDialog.getColor(QColor(self._fill_color), self, t("dialog.fill_color.title"))
        if chosen.isValid():
            self._fill_color = chosen.name()
            self._sync_all_canvases_settings()
            self._update_color_button_style(self._fill_color_btn, self._fill_color)

    def _on_annotation_created(self, page_idx: int, item: AnnotationItem) -> None:
        self._page_index = page_idx
        self._session.add_annotation(page_idx, item)
        canvas = self._canvas_for_page(page_idx)
        if canvas is not None:
            canvas.set_edits(self._session.page_edits(page_idx))
        self._update_controls_state()
        if item.is_redaction:
            self.statusBar().showMessage(t("status.redaction_added"))

    def _on_annotation_moved(self, page_idx: int, annot_index: int, dx: float, dy: float) -> None:
        self._page_index = page_idx
        self._session.move_annotation(page_idx, annot_index, dx, dy)
        canvas = self._canvas_for_page(page_idx)
        if canvas is not None:
            canvas.set_edits(self._session.page_edits(page_idx))
        self._update_controls_state()

    def _on_annotation_deleted(self, page_idx: int, annot_index: int) -> None:
        self._page_index = page_idx
        self._session.delete_annotation(page_idx, annot_index)
        canvas = self._canvas_for_page(page_idx)
        if canvas is not None:
            canvas.set_edits(self._session.page_edits(page_idx))
        self._update_controls_state()

    def _ensure_saved_before_page_op(self) -> bool:
        if self._session.is_dirty:
            return self._confirm_discard_unsaved()
        return True

    def _on_rotate_page(self, degrees: int) -> None:
        if not self._doc.is_open or not self._ensure_saved_before_page_op():
            return
        try:
            self._doc.rotate_page(self._page_index, degrees)
            self._render_current_page()
            self.statusBar().showMessage(t("status.page_rotated", page=self._page_index + 1))
        except Exception as exc:
            QMessageBox.critical(self, t("error.title"), t("error.generic", detail=str(exc)))

    def _on_insert_blank_page(self) -> None:
        if not self._doc.is_open or not self._ensure_saved_before_page_op():
            return
        try:
            insert_at = self._page_index + 1
            count = self._doc.insert_blank_page(insert_at)
            self._page_index = insert_at
            self._render_current_page()
            self.statusBar().showMessage(t("status.page_inserted", count=count))
        except Exception as exc:
            QMessageBox.critical(self, t("error.title"), t("error.generic", detail=str(exc)))

    def _on_insert_pdf_pages(self) -> None:
        if not self._doc.is_open or not self._ensure_saved_before_page_op():
            return
        selected, _ = QFileDialog.getOpenFileName(
            self,
            t("dialog.insert_pdf.title"),
            "",
            t("dialog.open_pdf.filter"),
        )
        if not selected:
            return
        try:
            insert_at = self._page_index + 1
            count = self._doc.insert_pdf(insert_at, Path(selected))
            self._page_index = insert_at
            self._render_current_page()
            self.statusBar().showMessage(t("status.page_inserted", count=count))
        except Exception as exc:
            QMessageBox.critical(self, t("error.title"), t("error.generic", detail=str(exc)))

    def _on_move_page(self, offset: int) -> None:
        if not self._doc.is_open or not self._ensure_saved_before_page_op():
            return
        target = self._page_index + offset
        if not (0 <= target < self._doc.page_count):
            return
        try:
            self._doc.move_page(self._page_index, target)
            self._page_index = target
            self._render_current_page()
            self.statusBar().showMessage(t("status.page_moved", page=target + 1))
        except Exception as exc:
            QMessageBox.critical(self, t("error.title"), t("error.generic", detail=str(exc)))

    def _on_delete_page(self) -> None:
        if not self._doc.is_open or not self._ensure_saved_before_page_op():
            return
        reply = QMessageBox.question(
            self,
            t("menu.pages.delete"),
            t("dialog.delete_page.confirm", page=self._page_index + 1),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            self._doc.delete_page(self._page_index)
            self._page_index = min(self._page_index, max(0, self._doc.page_count - 1))
            self._render_current_page()
            self.statusBar().showMessage(t("status.page_deleted"))
        except Exception as exc:
            QMessageBox.critical(self, t("error.title"), t("error.generic", detail=str(exc)))

    def _on_extract_pages(self) -> None:
        if (
            not self._doc.is_open
            or self._doc.path is None
            or not self._ensure_saved_before_page_op()
        ):
            return
        spec, ok = QInputDialog.getText(
            self,
            t("dialog.extract.title"),
            t("dialog.extract.prompt"),
            text=f"{self._page_index + 1}",
        )
        if not ok or not spec.strip():
            return
        try:
            indices = parse_page_range(spec, self._doc.page_count)
        except Exception as exc:
            QMessageBox.warning(self, t("error.title"), str(exc))
            return

        default_out = str(self._doc.path.with_name(f"{self._doc.path.stem}_pages.pdf"))
        selected, _ = QFileDialog.getSaveFileName(
            self,
            t("dialog.extract.save_title"),
            default_out,
            t("dialog.open_pdf.filter"),
        )
        if not selected:
            return
        try:
            out = self._doc.extract_pages(indices, Path(selected))
            self.statusBar().showMessage(
                t("status.pages_extracted", count=len(indices), filename=out.name)
            )
        except Exception as exc:
            QMessageBox.critical(self, t("error.title"), t("error.generic", detail=str(exc)))

    def _on_apply_watermark(self) -> None:
        if not self._doc.is_open or not self._ensure_saved_before_page_op():
            return
        text, ok = QInputDialog.getText(
            self,
            t("dialog.watermark.title"),
            t("dialog.watermark.prompt"),
        )
        if not ok or not text.strip():
            return
        try:
            self._doc.apply_watermark(text.strip())
            self._render_current_page()
            self.statusBar().showMessage(t("status.watermark_applied"))
        except Exception as exc:
            QMessageBox.critical(self, t("error.title"), t("error.generic", detail=str(exc)))

    def _on_crop_selected(self, page_idx: int, crop: RectNorm) -> None:
        self._page_index = page_idx
        self._session.set_crop(page_idx, crop)
        canvas = self._canvas_for_page(page_idx)
        if canvas is not None:
            canvas.set_edits(self._session.page_edits(page_idx))
        self._update_controls_state()
        self.statusBar().showMessage(t("status.crop_applied", page=page_idx + 1))

    def _on_undo(self) -> None:
        changed_page = self._session.undo()
        if changed_page is not None:
            self._page_index = changed_page
            canvas = self._canvas_for_page(changed_page)
            if canvas is not None:
                canvas.set_edits(self._session.page_edits(changed_page))
                self._scroll_to_page(changed_page)
                self._update_controls_state()
            else:
                self._render_current_page()

    def _on_redo(self) -> None:
        changed_page = self._session.redo()
        if changed_page is not None:
            self._page_index = changed_page
            canvas = self._canvas_for_page(changed_page)
            if canvas is not None:
                canvas.set_edits(self._session.page_edits(changed_page))
                self._scroll_to_page(changed_page)
                self._update_controls_state()
            else:
                self._render_current_page()

    def _on_clear_page(self) -> None:
        self._session.clear_page(self._page_index)
        canvas = self._canvas_for_page(self._page_index)
        if canvas is not None:
            canvas.set_edits(self._session.page_edits(self._page_index))
            self._update_controls_state()
        else:
            self._render_current_page()

    def _on_prev_page(self) -> None:
        if self._page_index > 0:
            self._page_index -= 1
            if self._continuous_mode:
                self._scroll_to_page(self._page_index)
                self._update_controls_state()
            else:
                self._render_current_page()

    def _on_next_page(self) -> None:
        if self._doc.is_open and self._page_index < self._doc.page_count - 1:
            self._page_index += 1
            if self._continuous_mode:
                self._scroll_to_page(self._page_index)
                self._update_controls_state()
            else:
                self._render_current_page()

    def _on_zoom_factor(self, factor: float) -> None:
        if not self._doc.is_open:
            return
        self._zoom = max(0.35, min(3.0, self._zoom * factor))
        self._render_current_page()

    def _on_zoom_fit(self) -> None:
        if not self._doc.is_open:
            return
        w_pt, _h_pt = self._doc.get_page_size_pt(self._page_index)
        viewport_w = max(200, self._scroll.viewport().width() - 40)
        base_px_at_1 = w_pt * (110.0 / 72.0)
        self._zoom = max(0.35, min(3.0, viewport_w / max(1.0, base_px_at_1)))
        self._render_current_page()

    def _on_switch_language(self, lang: str) -> None:
        if get_i18n().language == lang:
            return
        get_i18n().set_language(lang, persist=True)
        self._retranslate_ui()
        QMessageBox.information(
            self,
            t("dialog.language_changed.title"),
            t("dialog.language_changed.message"),
        )

    def _on_open_setup(self) -> None:
        dlg = SetupDialog(self, show_open_editor=False)
        dlg.exec()

    def _on_about(self) -> None:
        dlg = AboutDialog(self)
        dlg.exec()

    # ------------------------------------------------------------------ Drag & drop / Close

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        for url in event.mimeData().urls():
            local = url.toLocalFile()
            if local:
                self.open_path(Path(local))
                break

    def closeEvent(self, event) -> None:
        if not self._confirm_discard_unsaved():
            event.ignore()
            return
        self._doc.close()
        event.accept()
