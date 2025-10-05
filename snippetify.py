import argparse
from pathlib import Path
from typing import List, Dict, Any, Tuple
from pygments import highlight
from pygments.lexers import get_lexer_by_name, guess_lexer_for_filename
from pygments.formatters.img import ImageFormatter
from pygments.styles import get_all_styles

try:
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    import tkinter.font as tkfont
except Exception:
    tk = None
    ttk = None
    filedialog = None
    messagebox = None
    tkfont = None


EXECUTABLE_EXTS = {
    ".exe", ".dll", ".sys", ".com", ".msi", ".msp", ".ocx", ".drv",
    ".so", ".dylib", ".app", ".bin", ".vcd"
}


def map_theme_alias(theme: str) -> str:
    """Normalize a user-provided theme name to a known style.

    Accepts a few friendly aliases and falls back to "monokai".
    """
    t = (theme or "").strip().lower()
    if t in {"abbys", "abyss"}:
        return "monokai"
    return theme or "monokai"


def is_probably_executable(path: Path, head: bytes) -> bool:
    """Skip obviously non-text files to keep rendering fast and safe."""
    if path.suffix.lower() in EXECUTABLE_EXTS:
        return True
    if head.startswith(b"MZ"):
        return True
    if head.startswith(b"\x7fELF"):
        return True
    macho_magics = [b"\xcf\xfa\xed\xfe", b"\xfe\xed\xfa\xcf", b"\xca\xfe\xba\xbe"]
    if any(head.startswith(m) for m in macho_magics):
        return True
    return False


def is_text_content(data: bytes) -> bool:
    """Heuristically detect if bytes are text-like."""
    if not data:
        return True
    if b"\x00" in data:
        return False
    ctrl = sum(1 for b in data if b < 9 or (13 < b < 32))
    return (ctrl / max(1, len(data))) < 0.02


def preprocess_text(s: str) -> str:
    """Normalize newlines and tabs for consistent output."""
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    s = s.expandtabs(4)
    return s


def build_formatter(base_kwargs: Dict[str, Any]) -> ImageFormatter:
    """Build an ImageFormatter, trying a few common fonts if needed."""
    try:
        return ImageFormatter(**base_kwargs)
    except Exception:
        pass
    candidates = [
        "Consolas",
        "Cascadia Mono",
        "Fira Code",
        "DejaVu Sans Mono",
        "Courier New",
        "Lucida Console",
    ]
    for name in candidates:
        try:
            kw = dict(base_kwargs)
            kw["font_name"] = name
            if "font_size" not in kw or kw["font_size"] is None:
                kw["font_size"] = 14
            fmt = ImageFormatter(**kw)
            return fmt
        except Exception:
            continue
    return ImageFormatter(style=base_kwargs.get("style", "monokai"), line_numbers=base_kwargs.get("line_numbers", True))


def render_file_to_png(src: Path, out_dir: Path, theme: str, line_numbers: bool, fmt_overrides: Dict[str, Any]) -> Path:
    """Render a single file to a PNG and return the output path."""
    raw = src.read_bytes()
    head = raw[:32]
    if is_probably_executable(src, head):
        raise RuntimeError("Executable file")
    if len(raw) > 2_000_000:
        raise RuntimeError("File too large to render")
    if not is_text_content(raw[:20000]):
        raise RuntimeError("Non-text file")
    text = preprocess_text(raw.decode("utf-8", errors="ignore"))
    try:
        lexer = guess_lexer_for_filename(str(src), text)
    except Exception:
        lexer = get_lexer_by_name("text")

    fmt_kwargs: Dict[str, Any] = {"style": theme, "line_numbers": line_numbers}
    fmt_kwargs.update({k: v for k, v in fmt_overrides.items() if v is not None})

    formatter = build_formatter(fmt_kwargs)

    data = highlight(text, lexer, formatter)
    out_path = out_dir / (src.stem + ".png")
    out_path.write_bytes(data)
    return out_path


def collect_all_files(root: Path) -> List[Path]:
    """Gather files under a root, skipping common executable types."""
    files: List[Path] = []
    for p in root.rglob("*"):
        if p.is_file():
            if p.suffix.lower() in EXECUTABLE_EXTS:
                continue
            files.append(p)
    return sorted(files)


def run_render(root: Path, out_dir: Path, theme: str, line_numbers: bool, fmt_overrides: Dict[str, Any]) -> List[Tuple[str, str]]:
    """Render all text-like files under a folder; return [(src, out)]."""
    out_dir.mkdir(parents=True, exist_ok=True)
    files = collect_all_files(root)
    mappings: List[Tuple[str, str]] = []
    for f in files:
        try:
            out = render_file_to_png(f, out_dir, theme, line_numbers, fmt_overrides)
            mappings.append((f.name, out.name))
        except Exception:
            continue
    return mappings


def launch_gui() -> None:
    """Open a bold, colorful GUI for picking folders and rendering images."""
    if tk is None:
        print("Tkinter is not available in this Python environment.")
        return

    root_win = tk.Tk()
    root_win.title("✨ Snippetify — Code → Cute Images ✨")
    root_win.geometry("880x560")
    try:
        root_win.iconify(); root_win.deiconify()
    except Exception:
        pass

    app_bg = "#fefbe7"       # soft lemon cream
    accent = "#ffd84d"       # lemon yellow
    accent2 = "#b8f35a"      # lemon-lime
    surface = "#fff5b8"      # pale yellow panel
    text_on_surface = "#1e1f12"  # dark olive text
    root_win.configure(bg=app_bg)

    root_dir_var = tk.StringVar(value="")
    out_dir_var = tk.StringVar(value="")
    theme_var = tk.StringVar(value="")
    lines_var = tk.BooleanVar(value=True)
    font_name_var = tk.StringVar(value="")
    font_size_var = tk.StringVar(value="")
    line_fg_var = tk.StringVar(value="")
    line_bg_var = tk.StringVar(value="")
    image_pad_var = tk.StringVar(value="")

    styles = [""] + sorted(list(get_all_styles())) + ["abyss", "abbys"]
    fonts = [""]
    try:
        if tkfont is not None:
            fonts += sorted(set(tkfont.families()))
    except Exception:
        pass
    sizes = [""] + [str(s) for s in (8,9,10,11,12,13,14,16,18,20,22,24,28,32)]
    color_presets = ["", "#000000", "#FFFFFF", "#888888", "#AAAAAA", "#CCCCCC", "#FFCC00", "#00CCFF", "#FF6699"]
    pad_presets = [""] + [str(p) for p in (8,12,16,20,24,28,32,40)]

    recent_roots: List[str] = []
    recent_outs: List[str] = []

    def browse_root():
        sel = filedialog.askdirectory()
        if sel:
            root_dir_var.set(sel)
            if sel not in recent_roots:
                recent_roots.insert(0, sel)

    def browse_out():
        sel = filedialog.askdirectory()
        if sel:
            out_dir_var.set(sel)
            if sel not in recent_outs:
                recent_outs.insert(0, sel)

    def _is_valid_hex_color(value: str) -> bool:
        v = value.strip()
        if not v:
            return False
        if v.startswith("#"):
            v = v[1:]
        if len(v) not in (3, 6):
            return False
        try:
            int(v, 16)
            return True
        except ValueError:
            return False

    def parse_overrides() -> Dict[str, Any]:
        o: Dict[str, Any] = {}
        fn = font_name_var.get().strip()
        if fn:
            o["font_name"] = fn
        fs = font_size_var.get().strip()
        if fs:
            try:
                o["font_size"] = int(fs)
            except ValueError:
                pass
        lfg = line_fg_var.get().strip()
        if _is_valid_hex_color(lfg):
            o["line_number_fg"] = lfg if lfg.startswith("#") else f"#{lfg}"
        lbg = line_bg_var.get().strip()
        if _is_valid_hex_color(lbg):
            o["line_number_bg"] = lbg if lbg.startswith("#") else f"#{lbg}"
        ip = image_pad_var.get().strip()
        if ip:
            try:
                o["image_pad"] = int(ip)
            except ValueError:
                pass
        return o

    def do_run():
        try:
            root_path = Path(root_dir_var.get().strip() or ".").resolve()
            out_val = out_dir_var.get().strip() or "snippets"
            out_path = Path(out_val)
            if not out_path.is_absolute():
                out_path = (root_path / out_path)
            theme_input = theme_var.get().strip() or "abbys"
            theme = map_theme_alias(theme_input)
            overrides = parse_overrides()
            mappings = run_render(root_path, out_path, theme, lines_var.get(), overrides)
            log_box.configure(state="normal")
            log_box.delete("1.0", "end")
            if mappings:
                for src_name, out_name in mappings:
                    log_box.insert("end", f"{src_name} -> {out_name}\n")
            else:
                log_box.insert("end", "No files rendered.\n")
            log_box.configure(state="disabled")
            try:
                messagebox.showinfo("Snippetify", f"Generated {len(mappings)} file(s).")
            except Exception:
                pass
        except Exception as e:
            try:
                messagebox.showerror("Snippetify", str(e))
            except Exception:
                pass

    try:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background=app_bg)
        style.configure("Surface.TFrame", background=surface)
        style.configure("TLabel", background=app_bg, foreground=text_on_surface, font=("Segoe UI", 10))
        style.configure("Header.TLabel", background=app_bg, foreground="#2b2c18", font=("Segoe UI Semibold", 14))
        style.configure("TCheckbutton", background=app_bg, foreground=text_on_surface)
        style.configure("TSeparator", background=accent)
        style.configure("TButton", background=accent, foreground="#2b2c18", font=("Segoe UI", 10, "bold"), padding=6)
        style.map("TButton",
                  background=[("active", accent2)],
                  foreground=[("active", "#2b2c18")])
        style.configure("TCombobox", fieldbackground=surface, background=surface, foreground="#2b2c18")
    except Exception:
        pass

    header = tk.Frame(root_win, bg=app_bg)
    header.pack(fill="x")
    gradient = tk.Canvas(header, height=10, highlightthickness=0, bg=app_bg)
    gradient.pack(fill="x")
    try:
        width_steps = 64
        for i in range(width_steps):
            t = i / width_steps
            r0,g0,b0 = (0xff, 0xeb, 0x99)
            r1,g1,b1 = (0xb8, 0xf3, 0x5a)
            r = int(r0 + (r1 - r0) * t)
            g = int(g0 + (g1 - g0) * t)
            b = int(b0 + (b1 - b0) * t)
            color = f"#{r:02x}{g:02x}{b:02x}"
            x0 = int(i * (880 / width_steps))
            x1 = int((i + 1) * (880 / width_steps))
            gradient.create_rectangle(x0, 0, x1, 10, outline="", fill=color)
    except Exception:
        pass
    title = ttk.Label(header, text="✨ Snippetify", style="Header.TLabel")
    subtitle = ttk.Label(header, text="Turn your files into shareable, colorful images", style="TLabel")
    title.pack(pady=(8, 0))
    subtitle.pack(pady=(0, 8))

    frm = ttk.Frame(root_win, padding=12, style="Surface.TFrame")
    frm.pack(fill="both", expand=True, padx=10, pady=10)

    ttk.Label(frm, text="📂 Root folder").grid(row=0, column=0, sticky="w")
    cb_root = ttk.Entry(frm, textvariable=root_dir_var, width=60)
    cb_root.grid(row=0, column=1, sticky="we")
    ttk.Button(frm, text="Browse", command=browse_root).grid(row=0, column=2, padx=6)

    ttk.Label(frm, text="🖼 Output dir").grid(row=1, column=0, sticky="w")
    cb_out = ttk.Entry(frm, textvariable=out_dir_var, width=60)
    cb_out.grid(row=1, column=1, sticky="we")
    ttk.Button(frm, text="Browse", command=browse_out).grid(row=1, column=2, padx=6)

    ttk.Label(frm, text="🎨 Theme").grid(row=2, column=0, sticky="w")
    cb_theme = ttk.Combobox(frm, textvariable=theme_var, values=[""] + sorted(list(get_all_styles())) + ["abyss", "abbys"], width=30)
    cb_theme.grid(row=2, column=1, sticky="w")

    ttk.Checkbutton(frm, text="Line numbers", variable=lines_var).grid(row=3, column=1, sticky="w")

    ttk.Separator(frm, orient="horizontal").grid(row=4, column=0, columnspan=3, sticky="ew", pady=8)

    ttk.Label(frm, text="🅰 Font name").grid(row=5, column=0, sticky="w")
    cb_font = ttk.Combobox(frm, textvariable=font_name_var, values=fonts, width=30)
    cb_font.grid(row=5, column=1, sticky="w")

    ttk.Label(frm, text="🔠 Font size").grid(row=6, column=0, sticky="w")
    cb_fsize = ttk.Combobox(frm, textvariable=font_size_var, values=sizes, width=10)
    cb_fsize.grid(row=6, column=1, sticky="w")

    ttk.Label(frm, text="#️⃣ Line no. FG").grid(row=7, column=0, sticky="w")
    cb_lfg = ttk.Entry(frm, textvariable=line_fg_var, width=20)
    cb_lfg.grid(row=7, column=1, sticky="w")

    ttk.Label(frm, text="#️⃣ Line no. BG").grid(row=8, column=0, sticky="w")
    cb_lbg = ttk.Entry(frm, textvariable=line_bg_var, width=20)
    cb_lbg.grid(row=8, column=1, sticky="w")

    ttk.Label(frm, text="🧃 Image pad").grid(row=9, column=0, sticky="w")
    cb_ip = ttk.Combobox(frm, textvariable=image_pad_var, values=pad_presets, width=10)
    cb_ip.grid(row=9, column=1, sticky="w")

    ttk.Button(frm, text="Make Images ✨", command=do_run).grid(row=10, column=1, pady=10, sticky="w")

    log_box = tk.Text(frm, height=10, state="disabled", bg="#fffce6", fg="#2b2c18", insertbackground="#2b2c18")
    log_box.grid(row=11, column=0, columnspan=3, sticky="nsew")

    frm.columnconfigure(1, weight=1)
    frm.rowconfigure(11, weight=1)

    root_win.mainloop()


def cli_main() -> None:
    parser = argparse.ArgumentParser(description="Render files under ROOT into PNG snippet images")
    parser.add_argument("root", nargs="?", default=None, help="Root directory to scan; if omitted, launch GUI")
    parser.add_argument("--out", default=None, help="Output directory (default: snippets under root)")
    parser.add_argument("--theme", default=None, help="Pygments style (default alias: abbys)")
    parser.add_argument("--no-lines", action="store_true", help="Disable line numbers")
    parser.add_argument("--font-name", default=None, help="Optional font name for ImageFormatter")
    parser.add_argument("--font-size", type=int, default=None, help="Optional font size")
    parser.add_argument("--line-fg", default=None, help="Optional line-number foreground color (e.g. #888888)")
    parser.add_argument("--line-bg", default=None, help="Optional line-number background color")
    parser.add_argument("--image-pad", type=int, default=None, help="Optional image padding")
    parser.add_argument("--gui", action="store_true", help="Force launch GUI")
    args = parser.parse_args()

    if args.gui or args.root is None:
        launch_gui()
        return

    root = Path((args.root or ".")).resolve()
    out_dir = Path(args.out or "snippets")
    if not out_dir.is_absolute():
        out_dir = root / out_dir
    theme = map_theme_alias(args.theme or "abbys")
    overrides: Dict[str, Any] = {
        "font_name": args.font_name,
        "font_size": args.font_size,
        "line_number_fg": args.line_fg,
        "line_number_bg": args.line_bg,
        "image_pad": args.image_pad,
    }
    mappings = run_render(root, out_dir, theme, not args.no_lines, overrides)
    for src_name, out_name in mappings:
        print(f"{src_name} -> {out_name}")


if __name__ == "__main__":
    cli_main()
