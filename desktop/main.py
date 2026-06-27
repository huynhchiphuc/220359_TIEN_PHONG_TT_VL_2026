import os
import sys
import shutil
import threading
import queue
import time
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk

# ── Dynamic Import Resolution ────────────────────────────────────────────────
# Add the backend folder to sys.path so we can import 'app.services.*'
desktop_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.dirname(desktop_dir)
backend_dir = os.path.join(root_dir, 'backend', 'api_base_public')

if os.path.exists(backend_dir):
    sys.path.insert(0, backend_dir)
else:
    # If compiled as standalone executable, app folder will be at sys._MEIPASS
    if hasattr(sys, '_MEIPASS'):
        sys.path.insert(0, sys._MEIPASS)

IMPORT_ERROR_MSG = ""
try:
    from app.services.comic.comic_book_auto_fill import create_comic_book_from_images
    from app.services.comic.comic_layout_simple import process_comic_layout
    ENGINES_AVAILABLE = True
except ImportError as err:
    import traceback
    IMPORT_ERROR_MSG = traceback.format_exc()
    print(f"Error loading comic engines: {err}")
    ENGINES_AVAILABLE = False


# ── Color Palette (Catppuccin Mocha Theme) ───────────────────────────────────
BG_MAIN = "#1e1e2e"       # Main window background
BG_SIDE = "#11111b"       # Sidebar background
BG_CARD = "#181825"       # Settings card backgrounds
BG_INPUT = "#313244"      # Inputs & listbox background
FG_TEXT = "#cdd6f4"       # Default text color
FG_MUTED = "#8992b0"      # Subtitles and muted labels
ACCENT_BLUE = "#89b4fa"   # Primary action color (blue)
ACCENT_GREEN = "#a6e3a1"  # Success status
ACCENT_RED = "#f38ba8"    # Error status
BTN_HOVER = "#b4befe"     # Hover color for primary buttons
BTN_SECONDARY = "#45475a" # Background for normal buttons


class TextRedirector:
    """Thread-safe stdout/stderr redirector to Tkinter log queue."""
    def __init__(self, log_queue):
        self.log_queue = log_queue
        self.original_stdout = sys.stdout

    def write(self, text):
        self.log_queue.put(text)
        if self.original_stdout:
            try:
                self.original_stdout.write(text)
            except:
                pass

    def flush(self):
        if self.original_stdout:
            try:
                self.original_stdout.flush()
            except:
                pass


class ComicCraftApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ComicCraft AI - Automatic Panel Generator")
        self.geometry("1280x820")
        self.configure(bg=BG_MAIN)
        self.minsize(1100, 750)

        # Application state
        self.selected_files = []
        self.generated_pages = []
        self.current_preview_idx = 0
        self.is_running = False
        self.log_queue = queue.Queue()

        # Set default output folder inside workspace
        self.default_output_dir = os.path.join(root_dir, "outputs", "comic_desktop")
        os.makedirs(self.default_output_dir, exist_ok=True)

        # Style configurations
        self.setup_styles()

        # Build UI layout
        self.build_ui()

        # Start log polling
        self.poll_logs()

        # Redirect prints
        sys.stdout = TextRedirector(self.log_queue)
        sys.stderr = TextRedirector(self.log_queue)

        # Warn if engines are not loaded
        if not ENGINES_AVAILABLE:
            self.write_log(f"⚠️ LỖI: Không import được comic engines!\n{IMPORT_ERROR_MSG}\n", is_error=True)
            messagebox.showerror("Lỗi Import", f"Không tìm thấy thư viện Comic Engine.\n\nChi tiết lỗi:\n{IMPORT_ERROR_MSG}\n\nVui lòng kiểm tra lại môi trường ảo (venv) và cấu trúc thư mục backend.")

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        
        # Configure scrollbar styling
        style.configure("TScrollbar", gripcount=0, background=BG_INPUT, troughcolor=BG_MAIN, bordercolor=BG_INPUT, arrowcolor=FG_TEXT)
        style.configure("Horizontal.TProgressbar", thickness=15, troughcolor=BG_INPUT, background=ACCENT_BLUE, bordercolor=BG_MAIN)

    def build_ui(self):
        # Master grid weights
        self.grid_columnconfigure(0, weight=0) # Sidebar
        self.grid_columnconfigure(1, weight=1) # Main area
        self.grid_rowconfigure(0, weight=1)

        # ── 1. SIDEBAR (SETTINGS PANEL) ──────────────────────────────────────
        sidebar = tk.Frame(self, bg=BG_SIDE, width=340, padx=15, pady=15, bd=0)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)

        # Logo and Title
        lbl_logo = tk.Label(sidebar, text="📚 ComicCraft AI", font=("Segoe UI", 16, "bold"), fg=ACCENT_BLUE, bg=BG_SIDE)
        lbl_logo.pack(anchor="w", pady=(0, 2))
        lbl_sub = tk.Label(sidebar, text="DESKTOP PANEL GENERATOR", font=("Segoe UI", 8, "bold"), fg=FG_MUTED, bg=BG_SIDE)
        lbl_sub.pack(anchor="w", pady=(0, 20))

        # Scrollable Settings Container
        settings_canvas = tk.Canvas(sidebar, bg=BG_SIDE, highlightthickness=0, borderwidth=0)
        settings_scroll = ttk.Scrollbar(sidebar, orient="vertical", command=settings_canvas.yview)
        self.settings_frame = tk.Frame(settings_canvas, bg=BG_SIDE)
        
        self.settings_frame.bind(
            "<Configure>",
            lambda e: settings_canvas.configure(scrollregion=settings_canvas.bbox("all"))
        )
        settings_canvas.create_window((0, 0), window=self.settings_frame, anchor="nw", width=300)
        settings_canvas.configure(yscrollcommand=settings_scroll.set)
        
        settings_canvas.pack(side="left", fill="both", expand=True)
        settings_scroll.pack(side="right", fill="y")

        # Let's bind mousewheel to settings canvas
        def _on_mousewheel(event):
            settings_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        settings_canvas.bind_all("<MouseWheel>", _on_mousewheel)

        self.populate_settings(self.settings_frame)

        # ── 2. MAIN WORKSPACE ────────────────────────────────────────────────
        workspace = tk.Frame(self, bg=BG_MAIN, padx=15, pady=15)
        workspace.grid(row=0, column=1, sticky="nsew")
        
        workspace.grid_columnconfigure(0, weight=2, minsize=400) # File list & logs
        workspace.grid_columnconfigure(1, weight=1, minsize=350) # Preview & actions
        workspace.grid_rowconfigure(0, weight=1)

        # ── Left Column of Workspace: File manager & Logs ────────────────────
        left_col = tk.Frame(workspace, bg=BG_MAIN)
        left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left_col.grid_columnconfigure(0, weight=1)
        left_col.grid_rowconfigure(0, weight=3) # File list card
        left_col.grid_rowconfigure(1, weight=2) # Log console

        # Files Manager Card
        card_files = tk.Frame(left_col, bg=BG_CARD, padx=15, pady=15, highlightthickness=1, highlightbackground=BG_INPUT)
        card_files.grid(row=0, column=0, sticky="nsew", pady=(0, 10))
        card_files.grid_columnconfigure(0, weight=1)
        card_files.grid_rowconfigure(1, weight=1)

        lbl_files_title = tk.Label(card_files, text="📸 QUẢN LÝ ẢNH NGUỒN", font=("Segoe UI", 11, "bold"), fg=FG_TEXT, bg=BG_CARD)
        lbl_files_title.grid(row=0, column=0, sticky="w", pady=(0, 10))

        # Files Listbox + Scrollbar
        list_frame = tk.Frame(card_files, bg=BG_INPUT)
        list_frame.grid(row=1, column=0, sticky="nsew", pady=(0, 10))
        list_frame.grid_columnconfigure(0, weight=1)
        list_frame.grid_rowconfigure(0, weight=1)

        self.lst_files = tk.Listbox(
            list_frame, bg=BG_INPUT, fg=FG_TEXT, selectbackground=ACCENT_BLUE,
            selectforeground=BG_SIDE, bd=0, highlightthickness=0,
            font=("Segoe UI", 9), selectmode=tk.SINGLE
        )
        self.lst_files.grid(row=0, column=0, sticky="nsew")

        scroll_files = ttk.Scrollbar(list_frame, orient="vertical", command=self.lst_files.yview)
        scroll_files.grid(row=0, column=1, sticky="ns")
        self.lst_files.config(yscrollcommand=scroll_files.set)

        # Action Buttons for Files
        btns_frame = tk.Frame(card_files, bg=BG_CARD)
        btns_frame.grid(row=2, column=0, sticky="ew")

        btn_add = self.create_button(btns_frame, "Thêm ảnh...", self.add_images, is_primary=True)
        btn_add.grid(row=0, column=0, padx=(0, 5), pady=2, sticky="ew")
        
        btn_add_dir = self.create_button(btns_frame, "Thêm thư mục...", self.add_folder)
        btn_add_dir.grid(row=0, column=1, padx=(0, 5), pady=2, sticky="ew")

        btn_up = self.create_button(btns_frame, "▲ Lên", lambda: self.move_item(-1))
        btn_up.grid(row=0, column=2, padx=(0, 5), pady=2, sticky="ew")

        btn_down = self.create_button(btns_frame, "▼ Xuống", lambda: self.move_item(1))
        btn_down.grid(row=0, column=3, padx=(0, 5), pady=2, sticky="ew")

        btn_sort = self.create_button(btns_frame, "A→Z", self.sort_files)
        btn_sort.grid(row=0, column=4, padx=(0, 5), pady=2, sticky="ew")

        btn_rev = self.create_button(btns_frame, "Đảo ngược", self.reverse_files)
        btn_rev.grid(row=0, column=5, padx=(0, 5), pady=2, sticky="ew")

        btn_rem = self.create_button(btns_frame, "Xóa", self.remove_selected_file, bg=ACCENT_RED)
        btn_rem.grid(row=0, column=6, padx=(0, 5), pady=2, sticky="ew")

        btn_clear = self.create_button(btns_frame, "Xóa tất cả", self.clear_all_files, bg=ACCENT_RED)
        btn_clear.grid(row=0, column=7, pady=2, sticky="ew")

        for col in range(8):
            btns_frame.grid_columnconfigure(col, weight=1)

        # Log Console Card
        card_logs = tk.Frame(left_col, bg=BG_CARD, padx=15, pady=15, highlightthickness=1, highlightbackground=BG_INPUT)
        card_logs.grid(row=1, column=0, sticky="nsew")
        card_logs.grid_columnconfigure(0, weight=1)
        card_logs.grid_rowconfigure(1, weight=1)

        lbl_logs_title = tk.Label(card_logs, text="💻 CONSOLE HỆ THỐNG", font=("Segoe UI", 11, "bold"), fg=FG_TEXT, bg=BG_CARD)
        lbl_logs_title.grid(row=0, column=0, sticky="w", pady=(0, 5))

        self.txt_logs = tk.Text(
            card_logs, bg=BG_SIDE, fg=ACCENT_GREEN, font=("Consolas", 9),
            bd=0, highlightthickness=1, highlightbackground=BG_INPUT,
            insertbackground="white", state=tk.DISABLED
        )
        self.txt_logs.grid(row=1, column=0, sticky="nsew", pady=(0, 5))
        
        scroll_logs = ttk.Scrollbar(card_logs, orient="vertical", command=self.txt_logs.yview)
        scroll_logs.grid(row=1, column=1, sticky="ns", pady=(0, 5))
        self.txt_logs.config(yscrollcommand=scroll_logs.set)

        # ── Right Column of Workspace: Preview & Export ─────────────────────
        right_col = tk.Frame(workspace, bg=BG_MAIN)
        right_col.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        right_col.grid_columnconfigure(0, weight=1)
        right_col.grid_rowconfigure(0, weight=1) # Preview card
        right_col.grid_rowconfigure(1, weight=0) # Action controls

        # Preview Card
        self.card_preview = tk.Frame(right_col, bg=BG_CARD, padx=15, pady=15, highlightthickness=1, highlightbackground=BG_INPUT)
        self.card_preview.grid(row=0, column=0, sticky="nsew", pady=(0, 10))
        self.card_preview.grid_columnconfigure(0, weight=1)
        self.card_preview.grid_rowconfigure(1, weight=1)

        lbl_prev_title = tk.Label(self.card_preview, text="🖼️ BẢN XEM TRƯỚC TRANG", font=("Segoe UI", 11, "bold"), fg=FG_TEXT, bg=BG_CARD)
        lbl_prev_title.grid(row=0, column=0, sticky="w", pady=(0, 5))

        self.lbl_image_viewer = tk.Label(self.card_preview, text="Chưa có trang nào được tạo.\nHãy chọn ảnh và nhấn 'BẮT ĐẦU VẼ TRUYỆN'!", 
                                         font=("Segoe UI", 10), fg=FG_MUTED, bg=BG_INPUT, relief="flat")
        self.lbl_image_viewer.grid(row=1, column=0, sticky="nsew", pady=(0, 10))

        # Preview Nav buttons
        nav_frame = tk.Frame(self.card_preview, bg=BG_CARD)
        nav_frame.grid(row=2, column=0, sticky="ew")
        nav_frame.grid_columnconfigure(0, weight=1)
        nav_frame.grid_columnconfigure(1, weight=2)
        nav_frame.grid_columnconfigure(2, weight=1)

        self.btn_prev = self.create_button(nav_frame, "◀ Trang trước", self.prev_page)
        self.btn_prev.grid(row=0, column=0, sticky="w")
        self.btn_prev.config(state=tk.DISABLED)

        self.lbl_page_num = tk.Label(nav_frame, text="Trang 0 / 0", font=("Segoe UI", 10, "bold"), fg=FG_TEXT, bg=BG_CARD)
        self.lbl_page_num.grid(row=0, column=1)

        self.btn_next = self.create_button(nav_frame, "Trang sau ▶", self.next_page)
        self.btn_next.grid(row=0, column=2, sticky="e")
        self.btn_next.config(state=tk.DISABLED)

        # Action Panel Card
        card_actions = tk.Frame(right_col, bg=BG_CARD, padx=15, pady=15, highlightthickness=1, highlightbackground=BG_INPUT)
        card_actions.grid(row=1, column=0, sticky="ew")
        card_actions.grid_columnconfigure(0, weight=1)

        # Output folder picker
        out_picker_frame = tk.Frame(card_actions, bg=BG_CARD)
        out_picker_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        out_picker_frame.grid_columnconfigure(1, weight=1)

        lbl_out = tk.Label(out_picker_frame, text="Lưu tại:", font=("Segoe UI", 9, "bold"), fg=FG_TEXT, bg=BG_CARD)
        lbl_out.grid(row=0, column=0, padx=(0, 5), sticky="w")

        self.ent_output_dir = tk.Entry(out_picker_frame, bg=BG_INPUT, fg=FG_TEXT, bd=0, highlightthickness=1, 
                                       highlightbackground=BG_INPUT, font=("Segoe UI", 9))
        self.ent_output_dir.insert(0, self.default_output_dir)
        self.ent_output_dir.grid(row=0, column=1, sticky="ew", padx=(0, 5))

        btn_browse_out = self.create_button(out_picker_frame, "...", self.browse_output_dir)
        btn_browse_out.grid(row=0, column=2, sticky="e")

        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(card_actions, variable=self.progress_var, maximum=100, style="Horizontal.TProgressbar")
        self.progress_bar.grid(row=1, column=0, sticky="ew", pady=(0, 10))

        # Start button
        self.btn_generate = self.create_button(card_actions, "🚀 BẮT ĐẦU VẼ TRUYỆN TRANH", self.start_generation, is_primary=True, font=("Segoe UI", 12, "bold"))
        self.btn_generate.grid(row=2, column=0, sticky="ew", pady=(0, 10))

        # Exports row
        exports_frame = tk.Frame(card_actions, bg=BG_CARD)
        exports_frame.grid(row=3, column=0, sticky="ew")
        exports_frame.grid_columnconfigure(0, weight=1)
        exports_frame.grid_columnconfigure(1, weight=1)
        exports_frame.grid_columnconfigure(2, weight=1)

        self.btn_pdf = self.create_button(exports_frame, "📄 Xuất PDF", self.export_pdf)
        self.btn_pdf.grid(row=0, column=0, padx=(0, 5), sticky="ew")
        self.btn_pdf.config(state=tk.DISABLED)

        self.btn_zip = self.create_button(exports_frame, "📦 Nén ZIP", self.export_zip)
        self.btn_zip.grid(row=0, column=1, padx=(0, 5), sticky="ew")
        self.btn_zip.config(state=tk.DISABLED)

        btn_open_folder = self.create_button(exports_frame, "📁 Mở Folder", self.open_output_folder)
        btn_open_folder.grid(row=0, column=2, sticky="ew")

        # Bind resize event to automatically resize preview image
        self.card_preview.bind("<Configure>", lambda e: self.show_current_preview())

    def populate_settings(self, p):
        # Helper to create frame sections
        def create_section(title):
            section = tk.Frame(p, bg=BG_SIDE, pady=8)
            section.pack(fill="x")
            lbl = tk.Label(section, text=title.upper(), font=("Segoe UI", 9, "bold"), fg=ACCENT_BLUE, bg=BG_SIDE)
            lbl.pack(anchor="w")
            div = tk.Frame(section, height=1, bg=BG_INPUT)
            div.pack(fill="x", pady=(2, 5))
            return section

        # Section 1: Core Settings
        create_section("Cấu hình chính")

        # Layout mode
        lbl_mode = tk.Label(p, text="Chế độ Layout:", font=("Segoe UI", 9), fg=FG_TEXT, bg=BG_SIDE)
        lbl_mode.pack(anchor="w", pady=(0, 2))
        self.var_mode = tk.StringVar(value="advanced")
        cb_mode = ttk.Combobox(p, textvariable=self.var_mode, values=["advanced", "simple"], state="readonly")
        cb_mode.pack(fill="x", pady=(0, 10))
        cb_mode.bind("<<ComboboxSelected>>", self.toggle_mode_settings)

        # Panels per page
        lbl_panels = tk.Label(p, text="Số khung hình tối đa mỗi trang (1-10):", font=("Segoe UI", 9), fg=FG_TEXT, bg=BG_SIDE)
        lbl_panels.pack(anchor="w", pady=(0, 2))
        self.var_panels = tk.IntVar(value=5)
        self.sld_panels = tk.Scale(p, from_=1, to=10, orient="horizontal", variable=self.var_panels,
                                   bg=BG_SIDE, fg=FG_TEXT, highlightthickness=0, troughcolor=BG_INPUT, activebackground=ACCENT_BLUE)
        self.sld_panels.pack(fill="x", pady=(0, 10))

        # Aspect Ratio
        lbl_aspect = tk.Label(p, text="Tỉ lệ trang:", font=("Segoe UI", 9), fg=FG_TEXT, bg=BG_SIDE)
        lbl_aspect.pack(anchor="w", pady=(0, 2))
        self.var_aspect = tk.StringVar(value="A5 (148×210mm)")
        self.aspect_presets = {
            "A5 (148×210mm)": "a5",
            "A4 (210×297mm)": "a4",
            "A6 (105×148mm)": "a6",
            "9:16 (Màn hình dọc)": "9:16",
            "12:16 (Máy tính bảng)": "12:16",
            "16:9 (Màn hình ngang)": "16:9",
            "Tự động (Dựa trên ảnh đầu vào)": "auto"
        }
        cb_aspect = ttk.Combobox(p, textvariable=self.var_aspect, values=list(self.aspect_presets.keys()), state="readonly")
        cb_aspect.pack(fill="x", pady=(0, 10))

        # Reading Direction
        lbl_direction = tk.Label(p, text="Hướng đọc truyện:", font=("Segoe UI", 9), fg=FG_TEXT, bg=BG_SIDE)
        lbl_direction.pack(anchor="w", pady=(0, 2))
        self.var_direction = tk.StringVar(value="Trái sang Phải (LTR - Phương Tây)")
        self.direction_presets = {
            "Trái sang Phải (LTR - Phương Tây)": "ltr",
            "Phải sang Trái (RTL - Manga Nhật)": "rtl"
        }
        cb_dir = ttk.Combobox(p, textvariable=self.var_direction, values=list(self.direction_presets.keys()), state="readonly")
        cb_dir.pack(fill="x", pady=(0, 10))

        # Section 2: Advanced Settings
        self.adv_section = create_section("Cấu hình nâng cao (Advanced)")

        # Diagonal Probability
        self.lbl_diag = tk.Label(p, text="Xác suất đường cắt chéo (0% - 100%):", font=("Segoe UI", 9), fg=FG_TEXT, bg=BG_SIDE)
        self.lbl_diag.pack(anchor="w", pady=(0, 2))
        self.var_diag = tk.IntVar(value=30)
        self.sld_diag = tk.Scale(p, from_=0, to=100, orient="horizontal", variable=self.var_diag,
                                 bg=BG_SIDE, fg=FG_TEXT, highlightthickness=0, troughcolor=BG_INPUT, activebackground=ACCENT_BLUE)
        self.sld_diag.pack(fill="x", pady=(0, 10))

        # Tilt degrees
        self.lbl_tilt = tk.Label(p, text="Độ nghiêng khung (Manga style 1° - 3°):", font=("Segoe UI", 9), fg=FG_TEXT, bg=BG_SIDE)
        self.lbl_tilt.pack(anchor="w", pady=(0, 2))
        self.var_tilt = tk.DoubleVar(value=2.0)
        self.sld_tilt = tk.Scale(p, from_=1.0, to=3.0, resolution=0.1, orient="horizontal", variable=self.var_tilt,
                                 bg=BG_SIDE, fg=FG_TEXT, highlightthickness=0, troughcolor=BG_INPUT, activebackground=ACCENT_BLUE)
        self.sld_tilt.pack(fill="x", pady=(0, 10))

        # Section 3: Extra options
        create_section("Tùy chọn khác")

        # Smart crop check
        self.var_smart_crop = tk.BooleanVar(value=True)
        self.chk_crop = tk.Checkbutton(p, text="Sử dụng Smart Crop (Nhận diện mặt)", variable=self.var_smart_crop,
                                       bg=BG_SIDE, fg=FG_TEXT, activebackground=BG_SIDE, activeforeground=FG_TEXT,
                                       selectcolor=BG_CARD)
        self.chk_crop.pack(anchor="w", pady=2)

        # Bubble outside check
        self.var_bubbles = tk.BooleanVar(value=True)
        self.chk_bubbles = tk.Checkbutton(p, text="Vẽ bóng thoại lấn ra ngoài khung", variable=self.var_bubbles,
                                         bg=BG_SIDE, fg=FG_TEXT, activebackground=BG_SIDE, activeforeground=FG_TEXT,
                                         selectcolor=BG_CARD)
        self.chk_bubbles.pack(anchor="w", pady=2)

        # Analyze shot type check
        self.var_shot = tk.BooleanVar(value=False)
        self.chk_shot = tk.Checkbutton(p, text="Phân tích cự ly hình ảnh (Shot Type)", variable=self.var_shot,
                                       bg=BG_SIDE, fg=FG_TEXT, activebackground=BG_SIDE, activeforeground=FG_TEXT,
                                       selectcolor=BG_CARD)
        self.chk_shot.pack(anchor="w", pady=2)

        # DPI
        lbl_dpi = tk.Label(p, text="Độ phân giải DPI kết quả:", font=("Segoe UI", 9), fg=FG_TEXT, bg=BG_SIDE)
        lbl_dpi.pack(anchor="w", pady=(8, 2))
        self.var_dpi = tk.StringVar(value="150 (Web)")
        cb_dpi = ttk.Combobox(p, textvariable=self.var_dpi, values=["96 (Màn hình)", "150 (Web)", "300 (In ấn)"], state="readonly")
        cb_dpi.pack(fill="x", pady=(0, 10))

    def toggle_mode_settings(self, event=None):
        mode = self.var_mode.get()
        if mode == "simple":
            # Hide Advanced options
            self.lbl_diag.pack_forget()
            self.sld_diag.pack_forget()
            self.lbl_tilt.pack_forget()
            self.sld_tilt.pack_forget()
            self.chk_bubbles.pack_forget()
        else:
            # Show Advanced options
            self.lbl_diag.pack(anchor="w", pady=(0, 2), before=self.chk_crop)
            self.sld_diag.pack(fill="x", pady=(0, 10), before=self.chk_crop)
            self.lbl_tilt.pack(anchor="w", pady=(0, 2), before=self.chk_crop)
            self.sld_tilt.pack(fill="x", pady=(0, 10), before=self.chk_crop)
            self.chk_bubbles.pack(anchor="w", pady=2, before=self.chk_shot)

    # ── Custom Widgets Helper ────────────────────────────────────────────────
    def create_button(self, parent, text, command, is_primary=False, bg=None, font=("Segoe UI", 9, "bold")):
        color = ACCENT_BLUE if is_primary else BTN_SECONDARY
        text_color = BG_SIDE if is_primary else FG_TEXT
        if bg:
            color = bg
            text_color = "white"

        btn = tk.Button(
            parent, text=text, command=command, font=font, bg=color, fg=text_color,
            activebackground=BTN_HOVER, activeforeground=BG_SIDE, relief="flat", bd=0,
            padx=10, pady=6, cursor="hand2"
        )
        
        # Hover effect
        def on_enter(e):
            if btn['state'] != tk.DISABLED:
                btn['background'] = BTN_HOVER if is_primary else "#585b70"
        def on_leave(e):
            if btn['state'] != tk.DISABLED:
                btn['background'] = color
                
        btn.bind("<Enter>", on_enter)
        btn.bind("<Leave>", on_leave)
        return btn

    # ── File List Actions ────────────────────────────────────────────────────
    def add_images(self):
        files = filedialog.askopenfilenames(
            title="Chọn ảnh",
            filetypes=[("Image Files", "*.jpg *.jpeg *.png *.webp *.bmp")]
        )
        if files:
            for f in files:
                abs_p = os.path.abspath(f)
                if abs_p not in self.selected_files:
                    self.selected_files.append(abs_p)
            self.update_files_listbox()

    def add_folder(self):
        folder = filedialog.askdirectory(title="Chọn thư mục ảnh")
        if folder:
            valid_exts = (".jpg", ".jpeg", ".png", ".webp", ".bmp")
            files = sorted([
                os.path.abspath(os.path.join(folder, f))
                for f in os.listdir(folder)
                if f.lower().endswith(valid_exts)
            ], key=lambda x: [int(part) if part.isdigit() else part.lower() for part in x.split("_")]) # natural sorting helper
            
            added_count = 0
            for f in files:
                if f not in self.selected_files:
                    self.selected_files.append(f)
                    added_count += 1
            self.update_files_listbox()
            self.write_log(f"📁 Đã thêm {added_count} ảnh từ thư mục '{folder}'\n")

    def move_item(self, direction):
        """Move selected listbox file up or down."""
        try:
            sel = self.lst_files.curselection()
            if not sel:
                return
            idx = sel[0]
            new_idx = idx + direction
            if 0 <= new_idx < len(self.selected_files):
                # Swap in python array
                self.selected_files[idx], self.selected_files[new_idx] = self.selected_files[new_idx], self.selected_files[idx]
                self.update_files_listbox()
                self.lst_files.selection_set(new_idx)
                self.lst_files.see(new_idx)
        except Exception as e:
            print(f"Error moving item: {e}")

    def sort_files(self):
        def natural_key(string):
            import re
            return [int(text) if text.isdigit() else text.lower() for text in re.split(r'(\d+)', string)]
        self.selected_files.sort(key=natural_key)
        self.update_files_listbox()
        self.write_log("Sorted list box A-Z\n")

    def reverse_files(self):
        self.selected_files.reverse()
        self.update_files_listbox()
        self.write_log("Reversed list box files\n")

    def remove_selected_file(self):
        try:
            sel = self.lst_files.curselection()
            if not sel:
                return
            idx = sel[0]
            removed = self.selected_files.pop(idx)
            self.update_files_listbox()
            self.write_log(f"❌ Đã xóa khỏi danh sách: {os.path.basename(removed)}\n")
        except Exception as e:
            print(f"Error removing: {e}")

    def clear_all_files(self):
        if not self.selected_files:
            return
        if messagebox.askyesno("Xác nhận", f"Bạn có chắc chắn muốn xóa toàn bộ {len(self.selected_files)} ảnh khỏi danh sách?"):
            self.selected_files = []
            self.update_files_listbox()
            self.write_log("🧹 Đã dọn dẹp toàn bộ danh sách ảnh.\n")

    def update_files_listbox(self):
        self.lst_files.delete(0, tk.END)
        for i, f in enumerate(self.selected_files, 1):
            name = os.path.basename(f)
            self.lst_files.insert(tk.END, f"[{i:03d}] {name} ({f})")

    # ── Console Logger ───────────────────────────────────────────────────────
    def write_log(self, text, is_error=False, is_success=False):
        self.txt_logs.config(state=tk.NORMAL)
        
        # Color tags
        tag = "normal"
        if is_error:
            tag = "error"
        elif is_success:
            tag = "success"

        self.txt_logs.insert(tk.END, text, tag)
        self.txt_logs.tag_config("error", foreground=ACCENT_RED)
        self.txt_logs.tag_config("success", foreground=ACCENT_GREEN)
        self.txt_logs.tag_config("normal", foreground=FG_TEXT)
        
        self.txt_logs.see(tk.END)
        self.txt_logs.config(state=tk.DISABLED)

    def poll_logs(self):
        """Poll the queue for log messages and write them to text widget."""
        try:
            while True:
                msg = self.log_queue.get_nowait()
                self.write_log(msg)
                self.log_queue.task_done()
        except queue.Empty:
            pass
        self.after(100, self.poll_logs)

    # ── Page Preview Pane ────────────────────────────────────────────────────
    def load_generated_pages(self, pages):
        self.generated_pages = pages
        self.current_preview_idx = 0
        if pages:
            self.btn_prev.config(state=tk.NORMAL)
            self.btn_next.config(state=tk.NORMAL)
            self.btn_pdf.config(state=tk.NORMAL)
            self.btn_zip.config(state=tk.NORMAL)
            self.show_current_preview()
        else:
            self.btn_prev.config(state=tk.DISABLED)
            self.btn_next.config(state=tk.DISABLED)
            self.btn_pdf.config(state=tk.DISABLED)
            self.btn_zip.config(state=tk.DISABLED)
            self.lbl_image_viewer.config(image="", text="Chưa có trang nào được tạo.")
            self.lbl_page_num.config(text="Trang 0 / 0")

    def show_current_preview(self):
        if not self.generated_pages:
            return
        
        page_path = self.generated_pages[self.current_preview_idx]
        
        # Calculate maximum possible width/height based on label size
        lbl_w = max(100, self.lbl_image_viewer.winfo_width())
        lbl_h = max(100, self.lbl_image_viewer.winfo_height())
        
        try:
            img = Image.open(page_path)
            # Preserve aspect ratio to fit container bounds
            img.thumbnail((lbl_w, lbl_h - 10), Image.Resampling.LANCZOS)
            
            tk_img = ImageTk.PhotoImage(img)
            self.lbl_image_viewer.config(image=tk_img, text="")
            self.lbl_image_viewer.image = tk_img # keep reference
            
            total = len(self.generated_pages)
            self.lbl_page_num.config(text=f"Trang {self.current_preview_idx + 1} / {total}")
        except Exception as e:
            print(f"Error loading preview: {e}")
            self.lbl_image_viewer.config(image="", text=f"Lỗi tải xem trước trang: {e}")

    def next_page(self):
        if not self.generated_pages:
            return
        if self.current_preview_idx < len(self.generated_pages) - 1:
            self.current_preview_idx += 1
            self.show_current_preview()

    def prev_page(self):
        if not self.generated_pages:
            return
        if self.current_preview_idx > 0:
            self.current_preview_idx -= 1
            self.show_current_preview()

    # ── Comic Generator Thread Execution ─────────────────────────────────────
    def browse_output_dir(self):
        folder = filedialog.askdirectory(title="Chọn thư mục lưu kết quả")
        if folder:
            self.ent_output_dir.delete(0, tk.END)
            self.ent_output_dir.insert(0, os.path.abspath(folder))

    def set_ui_state(self, enabled=True):
        state = tk.NORMAL if enabled else tk.DISABLED
        self.btn_generate.config(state=state)
        self.ent_output_dir.config(state=state)
        # Enable/disable settings list and knobs
        self.sld_panels.config(state=state)
        self.sld_diag.config(state=state)
        self.sld_tilt.config(state=state)
        self.chk_crop.config(state=state)
        self.chk_bubbles.config(state=state)
        self.chk_shot.config(state=state)

    def start_generation(self):
        if not ENGINES_AVAILABLE:
            messagebox.showerror("Lỗi", "Không thể chạy vì Comic Engine không sẵn sàng.")
            return

        if not self.selected_files:
            messagebox.showwarning("Cảnh báo", "Vui lòng thêm ít nhất 1 ảnh nguồn vào danh sách.")
            return

        output_dir = os.path.abspath(self.ent_output_dir.get().strip())
        if not output_dir:
            messagebox.showwarning("Cảnh báo", "Vui lòng chọn thư mục lưu kết quả.")
            return

        self.is_running = True
        self.set_ui_state(False)
        self.progress_var.set(10)
        self.write_log("\n" + "="*50 + "\n", is_success=True)
        self.write_log("🚀 TIẾN TRÌNH GHÉP TRUYỆN TRANH ĐANG KHỞI CHẠY\n", is_success=True)
        self.write_log("="*50 + "\n")

        # Run background thread
        thread = threading.Thread(target=self.run_generation_thread, args=(output_dir,))
        thread.daemon = True
        thread.start()

    def run_generation_thread(self, output_dir):
        # Create temp folder inside output_dir for ordered source images
        temp_input_dir = os.path.join(output_dir, "_temp_ordered_inputs")
        if os.path.exists(temp_input_dir):
            shutil.rmtree(temp_input_dir)
        os.makedirs(temp_input_dir, exist_ok=True)

        try:
            # 1. Copy source files in order
            self.log_queue.put("📂 Đang chuẩn bị và sao chép ảnh nguồn theo thứ tự sắp xếp...\n")
            for idx, file_path in enumerate(self.selected_files):
                ext = Path(file_path).suffix
                # Rename sequentially to force the engine natural sort ordering
                new_name = f"{idx+1:04d}{ext}"
                dest_path = os.path.join(temp_input_dir, new_name)
                shutil.copy2(file_path, dest_path)
            
            self.progress_var.set(30)
            time.sleep(0.5)

            # 2. Extract options
            mode = self.var_mode.get()
            panels = self.var_panels.get()
            aspect = self.aspect_presets.get(self.var_aspect.get(), "a5")
            direction = self.direction_presets.get(self.var_direction.get(), "ltr")
            smart_crop = self.var_smart_crop.get()
            bubbles = self.var_bubbles.get()
            shot = self.var_shot.get()
            
            # DPI parsing
            dpi_str = self.var_dpi.get()
            target_dpi = 150
            if "96" in dpi_str: target_dpi = 96
            elif "300" in dpi_str: target_dpi = 300

            # 3. Invoke engine
            generated = []
            if mode == "simple":
                self.log_queue.put(f"🎨 Đang chạy chế độ SIMPLE GRID (Aspect: {aspect}, Panels/Page: {panels}, DPI: {target_dpi})...\n")
                
                # Math ratios for Simple Mode page dimensions
                aspect_ratio_map = {
                    "a5": (148, 210), "a4": (210, 297), "a6": (105, 148),
                    "9:16": (9, 16), "12:16": (12, 16), "16:9": (16, 9), "auto": (9, 16)
                }
                aspect_w, aspect_h = aspect_ratio_map.get(aspect, (9, 16))
                
                # Standard web resolution baseline: 2K long side
                base_resolution = 2000
                if target_dpi == 96: base_resolution = 1200
                elif target_dpi == 300: base_resolution = 4000

                page_width = base_resolution if aspect_w < aspect_h else int(base_resolution * aspect_w / aspect_h)
                page_height = int(base_resolution * aspect_h / aspect_w) if aspect_w < aspect_h else base_resolution

                output_filename = os.path.join(output_dir, "page.jpg")
                
                generated = process_comic_layout(
                    input_folder=temp_input_dir,
                    output_filename=output_filename,
                    page_width=page_width,
                    margin=35,
                    gap=25,
                    page_height=page_height,
                    panels_per_page=panels,
                    use_smart_crop=smart_crop,
                    adaptive_layout=True,
                    analyze_shot_type=shot,
                    reading_direction=direction,
                    draw_border=True
                )
            else:
                self.log_queue.put(f"🧠 Đang chạy chế độ ADVANCED (Aspect: {aspect}, Panels/Page: {panels}, DPI: {target_dpi})...\n")
                diag_prob = self.var_diag.get() / 100.0
                tilt = self.var_tilt.get()
                
                # Convert 'a5', 'a4' presets to ratio string
                presets_mapping = {
                    "a5": "148:210", "a4": "210:297", "a6": "105:148",
                    "9:16": "9:16", "12:16": "12:16", "16:9": "16:9", "auto": "auto"
                }
                aspect_ratio_str = presets_mapping.get(aspect, "148:210")

                generated = create_comic_book_from_images(
                    image_folder=temp_input_dir,
                    output_folder=output_dir,
                    panels_per_page=panels,
                    diagonal_prob=diag_prob,
                    adaptive_layout=True,
                    use_smart_crop=smart_crop,
                    reading_direction=direction,
                    analyze_shot_type=shot,
                    auto_page_size=True,
                    target_dpi=target_dpi,
                    aspect_ratio=aspect_ratio_str,
                    draw_speech_bubbles_outside=bubbles,
                    max_diagonal_angle=tilt
                )

            # Ensure we filter out any invalid paths or output messages
            if generated:
                self.generated_pages = [os.path.abspath(p) for p in generated if os.path.exists(p)]
            else:
                # Fallback: scan output folder for page_*.png or page_*.jpg
                self.generated_pages = []
                for p in sorted(Path(output_dir).glob("page_*.*")):
                    self.generated_pages.append(str(p.resolve()))

            self.progress_var.set(90)
            time.sleep(0.5)

            if self.generated_pages:
                self.log_queue.put(f"✅ Hoàn tất! Đã tạo thành công {len(self.generated_pages)} trang truyện tranh.\n")
                self.log_queue.put(f"📁 Kết quả lưu tại: {output_dir}\n")
                self.after(0, lambda: self.load_generated_pages(self.generated_pages))
            else:
                self.log_queue.put("⚠️ Không tìm thấy ảnh trang kết quả nào được xuất ra.\n")

        except Exception as e:
            self.log_queue.put(f"❌ LỖI trong quá trình ghép trang: {e}\n")
            import traceback
            self.log_queue.put(traceback.format_exc())
            self.after(0, lambda: messagebox.showerror("Lỗi Generation", f"Quá trình ghép trang thất bại:\n{e}"))
        finally:
            # Clean up temp folder
            try:
                shutil.rmtree(temp_input_dir)
            except:
                pass
            
            self.progress_var.set(100)
            self.is_running = False
            self.after(0, lambda: self.set_ui_state(True))

    # ── Exporting Features ───────────────────────────────────────────────────
    def export_pdf(self):
        if not self.generated_pages:
            return
        
        pdf_path = filedialog.asksaveasfilename(
            title="Lưu file PDF",
            defaultextension=".pdf",
            filetypes=[("PDF Document", "*.pdf")],
            initialfile="comic_book.pdf"
        )
        if not pdf_path:
            return

        try:
            self.write_log(f"📄 Đang tạo PDF tại: {pdf_path}...\n")
            images = []
            for p in self.generated_pages:
                img = Image.open(p).convert("RGB")
                images.append(img)
            
            if images:
                first = images[0]
                first.save(
                    pdf_path,
                    format="PDF",
                    save_all=True,
                    append_images=images[1:]
                )
                self.write_log("✅ Đã xuất file PDF thành công!\n", is_success=True)
                messagebox.showinfo("Thành công", "Đã xuất file PDF truyện tranh thành công!")
        except Exception as e:
            self.write_log(f"❌ Lỗi xuất PDF: {e}\n", is_error=True)
            messagebox.showerror("Lỗi PDF", f"Không thể xuất file PDF:\n{e}")

    def export_zip(self):
        if not self.generated_pages:
            return
        
        zip_path = filedialog.asksaveasfilename(
            title="Lưu file ZIP",
            defaultextension=".zip",
            filetypes=[("ZIP Archive", "*.zip")],
            initialfile="comic_pages.zip"
        )
        if not zip_path:
            return

        try:
            import zipfile
            self.write_log(f"📦 Đang tạo ZIP tại: {zip_path}...\n")
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for idx, p in enumerate(self.generated_pages, 1):
                    ext = Path(p).suffix
                    zipf.write(p, arcname=f"page_{idx:03d}{ext}")
            
            self.write_log("✅ Đã xuất file ZIP thành công!\n", is_success=True)
            messagebox.showinfo("Thành công", "Đã lưu trữ trang truyện thành file ZIP thành công!")
        except Exception as e:
            self.write_log(f"❌ Lỗi nén ZIP: {e}\n", is_error=True)
            messagebox.showerror("Lỗi ZIP", f"Không thể tạo file ZIP:\n{e}")

    def open_output_folder(self):
        output_dir = os.path.abspath(self.ent_output_dir.get().strip())
        if os.path.exists(output_dir):
            os.startfile(output_dir)
        else:
            messagebox.showwarning("Cảnh báo", "Thư mục đầu ra chưa được tạo.")


if __name__ == "__main__":
    app = ComicCraftApp()
    app.mainloop()
