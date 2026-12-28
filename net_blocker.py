import ctypes
import hashlib
import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from ctypes import wintypes
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

RULE_PREFIX = "NetBlocker"
ICON_FILENAME = "icon.ico"
MAX_PATH_DISPLAY_LEN = 58

# Системные папки, которые нельзя блокировать целиком
FORBIDDEN_DIRS = {
    "c:\\windows",
    "c:\\windows\\system32",
    "c:\\program files",
    "c:\\program files (x86)",
    "c:\\users",
}

# Тёмно-фиолетовая палитра
COLORS = {
    "bg": "#12101B",
    "card": "#1B1728",
    "list_bg": "#151220",
    "border": "#2E2647",
    "accent": "#7C3AED",
    "accent_hover": "#6D28D9",
    "secondary": "#27213B",
    "secondary_hover": "#342C4F",
    "text": "#F3F0FF",
    "muted": "#9A90B8",
    "blocked_bg": "#3A1826",
    "blocked_fg": "#F87171",
    "allowed_bg": "#14302A",
    "allowed_fg": "#34D399",
}

# Словарь переводов (по умолчанию EN)
TRANSLATIONS = {
    "en": {
        "title": "NetBlocker — Windows Firewall Folder Blocker",
        "folder_label": "Program folder:",
        "folder_placeholder": "No folder selected (or drag & drop here)",
        "browse_btn": "Browse...",
        "subfolders_cb": "Include all .exe files in subfolders",
        "found_title": "Found executable files (.exe)",
        "search_placeholder": "Search .exe...",
        "filter_all": "All",
        "filter_blocked": "Blocked",
        "filter_allowed": "Allowed",
        "select_all": "Select all",
        "deselect_all": "Deselect all",
        "empty_list": "List is empty.\nSelect a folder or drag & drop a folder / .exe file here.",
        "no_matches": "No files match your search or filter.",
        "status_ready": "Ready. Select a program folder or drag & drop it here.",
        "status_scanning": "Scanning and checking Windows Firewall...",
        "status_found": "Found .exe files: {total}  |  Blocked: {blocked}",
        "status_blocking": "Blocking ({idx}/{total}): {name}",
        "status_unblocking": "Unblocking ({idx}/{total}): {name}",
        "block_btn": "Block selected .exe",
        "unblock_btn": "Unblock selected .exe",
        "badge_blocked": "Blocked",
        "badge_allowed": "Allowed",
        "badge_checking": "Checking...",
        "err_danger_title": "Unsafe folder",
        "err_root_msg": "You cannot select the root of a drive:\n{folder}\n\nPlease select a specific program folder.",
        "err_sys_msg": "You selected a system folder:\n{folder}\n\nBlocking all .exe files here may break Windows.",
        "err_drop_msg": "Please drop a folder or .exe file(s).",
        "confirm_title": "Confirmation",
        "confirm_block": "Block incoming and outgoing internet access for {count} selected file(s)?",
        "done_title": "Done",
        "done_errors_title": "Completed with errors",
        "done_block": "Done! Blocked files: {ok} of {total}.",
        "done_unblock": "Done! Firewall rules removed for {total} file(s).",
        "no_selected": "No files selected. Check at least one .exe file.",
    },
    "ru": {
        "title": "NetBlocker — Блокировщик доступа в интернет (Windows Firewall)",
        "folder_label": "Папка с программой:",
        "folder_placeholder": "Папка не выбрана (или перетащите её сюда)",
        "browse_btn": "Выбрать папку...",
        "subfolders_cb": "Включить все .exe во вложенных подпапках",
        "found_title": "Найденные исполняемые файлы (.exe)",
        "search_placeholder": "Поиск .exe...",
        "filter_all": "Все",
        "filter_blocked": "Заблокированы",
        "filter_allowed": "Открыты",
        "select_all": "Выбрать все",
        "deselect_all": "Снять все",
        "empty_list": "Список пуст.\nВыберите папку или перетащите папку / .exe файл прямо в это окно.",
        "no_matches": "По вашему запросу ничего не найдено.",
        "status_ready": "Готов к работе. Выберите папку или перетащите её в окно.",
        "status_scanning": "Сканирование и проверка Брандмауэра Windows...",
        "status_found": "Найдено .exe файлов: {total}  |  Заблокировано: {blocked}",
        "status_blocking": "Блокировка ({idx}/{total}): {name}",
        "status_unblocking": "Разблокировка ({idx}/{total}): {name}",
        "block_btn": "Заблокировать выбранные",
        "unblock_btn": "Разблокировать выбранные",
        "badge_blocked": "Заблокирован",
        "badge_allowed": "Доступ открыт",
        "badge_checking": "Проверка...",
        "err_danger_title": "Опасная папка",
        "err_root_msg": "Нельзя выбирать корневую директорию диска:\n{folder}\n\nВыберите конкретную папку с нужной программой.",
        "err_sys_msg": "Вы выбрали системную папку:\n{folder}\n\nБлокировка всех .exe в этой папке может нарушить работу Windows.",
        "err_drop_msg": "Перетащите папку или один/несколько файлов .exe.",
        "confirm_title": "Подтверждение",
        "confirm_block": "Заблокировать входящий и исходящий интернет-трафик для {count} выбранных файлов?",
        "done_title": "Успешно",
        "done_errors_title": "Завершено с ошибками",
        "done_block": "Готово! Заблокировано файлов: {ok} из {total}.",
        "done_unblock": "Готово! Правила блокировки удалены для {total} файлов.",
        "no_selected": "Файлы не выбраны. Отметьте галочкой хотя бы один .exe.",
    },
}


class ToolTip:
    """Всплывающая подсказка с полным путём при наведении на элемент."""

    def __init__(self, widget, text: str, delay: int = 350):
        self.widget = widget
        self.text = text
        self.delay = delay
        self.tip_window: tk.Toplevel | None = None
        self.after_id: str | None = None

        targets = [widget]
        for attr in ("_text_label", "_canvas"):
            sub = getattr(widget, attr, None)
            if sub is not None:
                targets.append(sub)

        for target in targets:
            target.bind("<Enter>", self._schedule, add="+")
            target.bind("<Leave>", self._hide, add="+")
            target.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, event=None):
        self._cancel()
        self.after_id = self.widget.after(self.delay, self._show)

    def _cancel(self):
        if self.after_id:
            try:
                self.widget.after_cancel(self.after_id)
            except Exception:
                pass
            self.after_id = None

    def _show(self):
        if self.tip_window or not self.text:
            return
        try:
            x = self.widget.winfo_pointerx() + 14
            y = self.widget.winfo_pointery() + 18
        except Exception:
            return

        tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_attributes("-topmost", True)
        tw.wm_geometry(f"+{x}+{y}")

        frame = tk.Frame(tw, bg=COLORS["border"], padx=1, pady=1)
        frame.pack()
        label = tk.Label(
            frame,
            text=self.text,
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=("Consolas", 9),
            padx=8,
            pady=4,
            justify="left",
        )
        label.pack()
        self.tip_window = tw

    def _hide(self, event=None):
        self._cancel()
        if self.tip_window:
            try:
                self.tip_window.destroy()
            except Exception:
                pass
            self.tip_window = None


def truncate_path(path_str: str, max_len: int = MAX_PATH_DISPLAY_LEN) -> str:
    """Сокращает длинный путь через '...', сохраняя начало и имя .exe файла."""
    if len(path_str) <= max_len:
        return path_str

    filename = os.path.basename(path_str)
    if len(filename) + 6 >= max_len:
        return path_str[: max_len - 3] + "..."

    keep_start = max_len - len(filename) - 4
    if keep_start < 6:
        return "..." + os.sep + filename

    return f"{path_str[:keep_start]}...{os.sep}{filename}"


def resource_path(filename: str) -> str:
    """Возвращает путь к ресурсу как при запуске .py, так и внутри PyInstaller .exe."""
    base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, filename)


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def relaunch_as_admin():
    params = " ".join(f'"{arg}"' for arg in sys.argv)
    ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, None, 1)
    sys.exit(0)


def run_netsh(args: list[str]) -> tuple[bool, str]:
    creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    result = subprocess.run(
        ["netsh"] + args,
        capture_output=True,
        text=True,
        creationflags=creation_flags,
    )
    output = (result.stdout + "\n" + result.stderr).strip()
    return result.returncode == 0, output


def get_blocked_programs_from_firewall() -> set[str]:
    """Получает список всех .exe, для которых есть активное запрещающее правило в Windows Firewall."""
    creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    ps_cmd = (
        "Get-NetFirewallRule -Action Block -Enabled True -ErrorAction SilentlyContinue | "
        "Get-NetFirewallApplicationFilter -ErrorAction SilentlyContinue | "
        "Select-Object -ExpandProperty Program"
    )
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            capture_output=True,
            text=True,
            creationflags=creation_flags,
        )
        blocked = set()
        for line in result.stdout.splitlines():
            raw = line.strip()
            if not raw or raw.lower() == "any":
                continue
            expanded = os.path.expandvars(raw)
            try:
                blocked.add(str(Path(expanded).resolve()).lower())
            except Exception:
                blocked.add(expanded.lower())
        return blocked
    except Exception:
        return set()


def make_rule_name(direction: str, exe_path: Path) -> str:
    path_hash = hashlib.md5(str(exe_path).lower().encode("utf-8")).hexdigest()[:8]
    return f"{RULE_PREFIX} [{direction.upper()}] {exe_path.name} ({path_hash})"


class NetBlockerApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")

        self.lang = "en"
        self.target_dir: Path | None = None
        self.exe_items: list[dict] = []
        self.include_subfolders = ctk.BooleanVar(value=True)
        self.search_var = ctk.StringVar(value="")
        self.filter_mode = "all"  # "all" | "blocked" | "allowed"
        self.is_busy = False
        self._drop_queue: queue.Queue = queue.Queue()

        self.title(self.t("title"))
        self.geometry("840x640")
        self.minsize(740, 540)
        self.configure(fg_color=COLORS["bg"])

        self.after(300, self._set_icons)
        self.after(350, self._setup_drag_and_drop)
        self.after(100, self._poll_drop_queue)

        self._build_ui()
        self._apply_language()

    def _set_icons(self):
        ico_file = resource_path(ICON_FILENAME)
        if not os.path.exists(ico_file):
            return
        try:
            self.update_idletasks()
            user32 = ctypes.windll.user32
            hwnd = user32.GetParent(self.winfo_id())

            sm_w, sm_h = user32.GetSystemMetrics(49), user32.GetSystemMetrics(50)
            big_w, big_h = user32.GetSystemMetrics(11), user32.GetSystemMetrics(12)

            hicon_small = user32.LoadImageW(0, ico_file, 1, sm_w, sm_h, 0x00000010)
            hicon_big = user32.LoadImageW(0, ico_file, 1, big_w, big_h, 0x00000010)

            if hicon_small:
                user32.SendMessageW(hwnd, 0x0080, 0, hicon_small)
            if hicon_big:
                user32.SendMessageW(hwnd, 0x0080, 1, hicon_big)
        except Exception:
            pass

    def _setup_drag_and_drop(self):
        try:
            self.update_idletasks()
            user32 = ctypes.WinDLL("user32", use_last_error=True)
            shell32 = ctypes.WinDLL("shell32", use_last_error=True)
            comctl32 = ctypes.WinDLL("comctl32", use_last_error=True)

            user32.GetParent.argtypes = [wintypes.HWND]
            user32.GetParent.restype = wintypes.HWND

            user32.ChangeWindowMessageFilterEx.argtypes = [
                wintypes.HWND, wintypes.UINT, wintypes.DWORD, ctypes.c_void_p
            ]
            user32.ChangeWindowMessageFilterEx.restype = wintypes.BOOL

            shell32.DragAcceptFiles.argtypes = [wintypes.HWND, wintypes.BOOL]
            shell32.DragAcceptFiles.restype = None

            shell32.DragQueryFileW.argtypes = [
                wintypes.HANDLE, wintypes.UINT, wintypes.LPWSTR, wintypes.UINT
            ]
            shell32.DragQueryFileW.restype = wintypes.UINT

            shell32.DragFinish.argtypes = [wintypes.HANDLE]
            shell32.DragFinish.restype = None

            SUBCLASSPROC = ctypes.WINFUNCTYPE(
                ctypes.c_ssize_t,  # LRESULT
                wintypes.HWND,     # hWnd
                wintypes.UINT,     # uMsg
                wintypes.WPARAM,   # wParam
                wintypes.LPARAM,   # lParam
                ctypes.c_size_t,   # uIdSubclass
                ctypes.c_size_t,   # dwRefData
            )

            comctl32.SetWindowSubclass.argtypes = [
                wintypes.HWND, SUBCLASSPROC, ctypes.c_size_t, ctypes.c_size_t
            ]
            comctl32.SetWindowSubclass.restype = wintypes.BOOL

            comctl32.DefSubclassProc.argtypes = [
                wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
            ]
            comctl32.DefSubclassProc.restype = ctypes.c_ssize_t

            hwnd = user32.GetParent(self.winfo_id()) or self.winfo_id()

            # Обход UIPI (чтобы перетаскивание работало в окне с правами Администратора)
            for msg in (0x0233, 0x004A, 0x0049):
                user32.ChangeWindowMessageFilterEx(hwnd, msg, 1, None)
            shell32.DragAcceptFiles(hwnd, True)

            def _subclass_proc(h, msg, wparam, lparam, uid, ref):
                if msg == 0x0233:  # WM_DROPFILES
                    try:
                        hdrop = wintypes.HANDLE(wparam)
                        count = shell32.DragQueryFileW(hdrop, 0xFFFFFFFF, None, 0)
                        paths = []
                        for i in range(count):
                            length = shell32.DragQueryFileW(hdrop, i, None, 0)
                            buf = ctypes.create_unicode_buffer(length + 1)
                            shell32.DragQueryFileW(hdrop, i, buf, length + 1)
                            if buf.value:
                                paths.append(Path(buf.value).resolve())
                        shell32.DragFinish(hdrop)
                        if paths:
                            self._drop_queue.put(paths)
                    except Exception:
                        pass
                    return 0
                return comctl32.DefSubclassProc(h, msg, wparam, lparam)

            self._dnd_proc = SUBCLASSPROC(_subclass_proc)
            comctl32.SetWindowSubclass(hwnd, self._dnd_proc, 1, 0)
        except Exception:
            pass

    def _poll_drop_queue(self):
        try:
            while not self._drop_queue.empty():
                paths = self._drop_queue.get_nowait()
                if not self.is_busy:
                    self._handle_dropped_paths(paths)
        except Exception:
            pass
        self.after(100, self._poll_drop_queue)

    def _handle_dropped_paths(self, paths: list[Path]):
        dirs = [p for p in paths if p.is_dir()]
        if dirs:
            self._load_folder(dirs[0])
            return

        exes = [p for p in paths if p.is_file() and p.suffix.lower() == ".exe"]
        if exes:
            self.target_dir = exes[0].parent
            self._set_path_text(str(self.target_dir), muted=False)
            self._populate_exe_list(sorted(exes))
            return

        messagebox.showinfo(self.t("confirm_title"), self.t("err_drop_msg"))

    def t(self, key: str, **kwargs) -> str:
        text = TRANSLATIONS[self.lang][key]
        return text.format(**kwargs) if kwargs else text

    def _build_ui(self):
        # Верхняя панель: заголовок папки + переключатель языка
        header_row = ctk.CTkFrame(self, fg_color="transparent")
        header_row.pack(fill="x", padx=20, pady=(16, 4))

        self.folder_label = ctk.CTkLabel(
            header_row, text="", font=("Segoe UI", 13, "bold"), text_color=COLORS["text"]
        )
        self.folder_label.pack(side="left")

        self.lang_switch = ctk.CTkSegmentedButton(
            header_row,
            values=["EN", "RU"],
            command=self.change_language,
            width=84,
            height=26,
            fg_color=COLORS["card"],
            selected_color=COLORS["accent"],
            selected_hover_color=COLORS["accent_hover"],
            unselected_color=COLORS["card"],
            unselected_hover_color=COLORS["secondary"],
            text_color=COLORS["text"],
            font=("Segoe UI", 11, "bold"),
        )
        self.lang_switch.set("EN")
        self.lang_switch.pack(side="right")

        # Строка выбора папки
        path_row = ctk.CTkFrame(self, fg_color="transparent")
        path_row.pack(fill="x", padx=20, pady=(0, 8))

        self.path_entry = ctk.CTkEntry(
            path_row,
            height=38,
            fg_color=COLORS["card"],
            border_color=COLORS["border"],
            text_color=COLORS["muted"],
            font=("Segoe UI", 12),
            corner_radius=8,
        )
        self.path_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.path_entry.configure(state="readonly")

        self.browse_btn = ctk.CTkButton(
            path_row,
            text="",
            command=self.select_folder,
            height=38,
            width=140,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color="#FFFFFF",
            font=("Segoe UI", 12, "bold"),
            corner_radius=8,
        )
        self.browse_btn.pack(side="right")

        # Чекбокс подпапок
        self.subfolders_cb = ctk.CTkCheckBox(
            self,
            text="",
            variable=self.include_subfolders,
            command=self.scan_directory,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            border_color=COLORS["border"],
            text_color=COLORS["text"],
            font=("Segoe UI", 12),
            checkbox_width=20,
            checkbox_height=20,
            corner_radius=5,
        )
        self.subfolders_cb.pack(anchor="w", padx=20, pady=(2, 12))

        # Карточка со списком файлов
        self.list_card = ctk.CTkFrame(
            self,
            fg_color=COLORS["card"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=12,
        )
        self.list_card.pack(fill="both", expand=True, padx=20, pady=(0, 12))

        # Шапка карточки списка
        list_header = ctk.CTkFrame(self.list_card, fg_color="transparent")
        list_header.pack(fill="x", padx=14, pady=(10, 6))

        self.found_label = ctk.CTkLabel(
            list_header, text="", font=("Segoe UI", 13, "bold"), text_color=COLORS["text"]
        )
        self.found_label.pack(side="left")

        self.count_badge = ctk.CTkLabel(
            list_header,
            text="0",
            font=("Segoe UI", 11, "bold"),
            fg_color=COLORS["secondary"],
            text_color=COLORS["text"],
            corner_radius=10,
            width=32,
            height=20,
        )
        self.count_badge.pack(side="left", padx=(8, 0))

        self.toggle_all_btn = ctk.CTkButton(
            list_header,
            text="",
            command=self.toggle_select_all,
            height=24,
            width=96,
            fg_color=COLORS["secondary"],
            hover_color=COLORS["secondary_hover"],
            text_color=COLORS["text"],
            font=("Segoe UI", 11),
            corner_radius=6,
            state="disabled",
        )
        self.toggle_all_btn.pack(side="right")

        # Панель поиска и фильтров
        filter_row = ctk.CTkFrame(self.list_card, fg_color="transparent")
        filter_row.pack(fill="x", padx=14, pady=(0, 8))

        self.search_entry = ctk.CTkEntry(
            filter_row,
            textvariable=self.search_var,
            height=30,
            fg_color=COLORS["list_bg"],
            border_color=COLORS["border"],
            text_color=COLORS["text"],
            placeholder_text_color=COLORS["muted"],
            font=("Segoe UI", 12),
            corner_radius=6,
        )
        self.search_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.search_var.trace_add("write", lambda *_: self._apply_filters())

        self.filter_switch = ctk.CTkSegmentedButton(
            filter_row,
            values=["All", "Blocked", "Allowed"],
            command=self._on_filter_change,
            height=30,
            fg_color=COLORS["list_bg"],
            selected_color=COLORS["accent"],
            selected_hover_color=COLORS["accent_hover"],
            unselected_color=COLORS["list_bg"],
            unselected_hover_color=COLORS["secondary"],
            text_color=COLORS["text"],
            font=("Segoe UI", 11, "bold"),
        )
        self.filter_switch.set("All")
        self.filter_switch.pack(side="right")

        # Скроллируемая область списка
        self.scroll_frame = ctk.CTkScrollableFrame(
            self.list_card,
            fg_color=COLORS["list_bg"],
            corner_radius=8,
            scrollbar_button_color=COLORS["secondary"],
            scrollbar_button_hover_color=COLORS["accent"],
        )
        self.scroll_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        self.empty_label = ctk.CTkLabel(
            self.scroll_frame,
            text="",
            font=("Segoe UI", 13),
            text_color=COLORS["muted"],
            justify="center",
        )
        self.empty_label.pack(pady=100)

        # Прогресс-бар
        self.progress = ctk.CTkProgressBar(
            self,
            height=8,
            corner_radius=4,
            fg_color=COLORS["card"],
            progress_color=COLORS["accent"],
        )
        self.progress.pack(fill="x", padx=20, pady=(0, 8))
        self.progress.set(0)

        # Строка статуса
        self.status_label = ctk.CTkLabel(
            self,
            text="",
            font=("Segoe UI", 12),
            text_color=COLORS["muted"],
            anchor="w",
        )
        self.status_label.pack(fill="x", padx=20, pady=(0, 12))

        # Нижние кнопки действий
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=20, pady=(0, 18))

        self.block_btn = ctk.CTkButton(
            btn_row,
            text="",
            command=self.start_block,
            height=40,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color="#FFFFFF",
            font=("Segoe UI", 13, "bold"),
            corner_radius=8,
            state="disabled",
        )
        self.block_btn.pack(side="left", padx=(0, 10))

        self.unblock_btn = ctk.CTkButton(
            btn_row,
            text="",
            command=self.start_unblock,
            height=40,
            fg_color=COLORS["secondary"],
            hover_color=COLORS["secondary_hover"],
            border_color=COLORS["border"],
            border_width=1,
            text_color=COLORS["text"],
            font=("Segoe UI", 13),
            corner_radius=8,
            state="disabled",
        )
        self.unblock_btn.pack(side="left")

    def change_language(self, value: str):
        self.lang = value.lower()
        self._apply_language()

    def _on_filter_change(self, value: str):
        if value == self.t("filter_blocked"):
            self.filter_mode = "blocked"
        elif value == self.t("filter_allowed"):
            self.filter_mode = "allowed"
        else:
            self.filter_mode = "all"
        self._apply_filters()

    def _apply_language(self):
        self.title(self.t("title"))
        self.folder_label.configure(text=self.t("folder_label"))
        self.browse_btn.configure(text=self.t("browse_btn"))
        self.subfolders_cb.configure(text=self.t("subfolders_cb"))
        self.found_label.configure(text=self.t("found_title"))
        self.search_entry.configure(placeholder_text=self.t("search_placeholder"))
        self.block_btn.configure(text=self.t("block_btn"))
        self.unblock_btn.configure(text=self.t("unblock_btn"))

        filter_values = [self.t("filter_all"), self.t("filter_blocked"), self.t("filter_allowed")]
        self.filter_switch.configure(values=filter_values)
        mode_map = {
            "all": self.t("filter_all"),
            "blocked": self.t("filter_blocked"),
            "allowed": self.t("filter_allowed"),
        }
        self.filter_switch.set(mode_map[self.filter_mode])

        if not self.target_dir:
            self._set_path_text(self.t("folder_placeholder"), muted=True)
            self.status_label.configure(text=self.t("status_ready"))
            if self.empty_label.winfo_exists():
                self.empty_label.configure(text=self.t("empty_list"))
        else:
            blocked_cnt = sum(1 for item in self.exe_items if item["blocked"] is True)
            self.status_label.configure(
                text=self.t("status_found", total=len(self.exe_items), blocked=blocked_cnt)
            )
            if self.empty_label.winfo_exists():
                self.empty_label.configure(
                    text=self.t("no_matches") if self.exe_items else self.t("empty_list")
                )

        self._update_toggle_btn_text()
        for item in self.exe_items:
            self._update_badge(item["badge"], item["blocked"])

    def _set_path_text(self, text: str, muted: bool = False):
        self.path_entry.configure(state="normal")
        self.path_entry.delete(0, "end")
        self.path_entry.insert(0, text)
        self.path_entry.configure(
            state="readonly",
            text_color=COLORS["muted"] if muted else COLORS["text"],
        )

    def _update_badge(self, badge: ctk.CTkLabel, is_blocked: bool | None):
        if is_blocked is None:
            badge.configure(
                text=self.t("badge_checking"),
                fg_color=COLORS["secondary"],
                text_color=COLORS["muted"],
            )
        elif is_blocked:
            badge.configure(
                text=self.t("badge_blocked"),
                fg_color=COLORS["blocked_bg"],
                text_color=COLORS["blocked_fg"],
            )
        else:
            badge.configure(
                text=self.t("badge_allowed"),
                fg_color=COLORS["allowed_bg"],
                text_color=COLORS["allowed_fg"],
            )

    def _get_visible_items(self) -> list[dict]:
        return [item for item in self.exe_items if item["visible"]]

    def _apply_filters(self):
        if not self.exe_items:
            return

        query = self.search_var.get().strip().lower()
        visible_count = 0

        for item in self.exe_items:
            matches_search = not query or (query in item["rel"].lower())
            if self.filter_mode == "blocked":
                matches_filter = item["blocked"] is True
            elif self.filter_mode == "allowed":
                matches_filter = item["blocked"] is False
            else:
                matches_filter = True

            should_show = matches_search and matches_filter
            item["visible"] = should_show

            if should_show:
                visible_count += 1
                if not item["row"].winfo_ismapped():
                    item["row"].pack(fill="x", padx=6, pady=3)
            else:
                if item["row"].winfo_ismapped():
                    item["row"].pack_forget()

        total = len(self.exe_items)
        if visible_count == total:
            self.count_badge.configure(text=str(total))
        else:
            self.count_badge.configure(text=f"{visible_count}/{total}")

        if visible_count == 0:
            self.empty_label.configure(text=self.t("no_matches"))
            if not self.empty_label.winfo_ismapped():
                self.empty_label.pack(pady=100)
        else:
            if self.empty_label.winfo_ismapped():
                self.empty_label.pack_forget()

        self._update_toggle_btn_text()

    def _update_toggle_btn_text(self):
        visible = self._get_visible_items()
        all_checked = bool(visible) and all(item["var"].get() for item in visible)
        self.toggle_all_btn.configure(
            text=self.t("deselect_all") if all_checked else self.t("select_all")
        )

    def toggle_select_all(self):
        visible = self._get_visible_items()
        if not visible:
            return
        all_checked = all(item["var"].get() for item in visible)
        new_state = not all_checked
        for item in visible:
            item["var"].set(new_state)
        self._update_toggle_btn_text()

    def select_folder(self):
        folder_path = filedialog.askdirectory(title=self.t("folder_label"))
        if not folder_path:
            return
        self._load_folder(Path(folder_path).resolve())

    def _load_folder(self, folder: Path):
        if folder.parent == folder:
            messagebox.showerror(
                self.t("err_danger_title"), self.t("err_root_msg", folder=folder)
            )
            return

        normalized = str(folder).lower().rstrip("\\")
        if normalized in FORBIDDEN_DIRS:
            messagebox.showerror(
                self.t("err_danger_title"), self.t("err_sys_msg", folder=folder)
            )
            return

        self.target_dir = folder
        self._set_path_text(str(folder), muted=False)
        self.scan_directory()

    def scan_directory(self):
        if not self.target_dir:
            return

        found: list[Path] = []
        if self.include_subfolders.get():
            for root, _, files in os.walk(self.target_dir):
                for file in files:
                    if file.lower().endswith(".exe"):
                        found.append(Path(root) / file)
        else:
            for item in self.target_dir.iterdir():
                if item.is_file() and item.suffix.lower() == ".exe":
                    found.append(item)

        found.sort()
        self._populate_exe_list(found)

    def _populate_exe_list(self, found: list[Path]):
        for widget in self.scroll_frame.winfo_children():
            if widget is not self.empty_label:
                widget.destroy()
        self.exe_items.clear()

        self.search_var.set("")
        self.count_badge.configure(text=str(len(found)))

        if not found:
            self.empty_label.configure(text=self.t("empty_list"))
            if not self.empty_label.winfo_ismapped():
                self.empty_label.pack(pady=100)
            self.block_btn.configure(state="disabled")
            self.unblock_btn.configure(state="disabled")
            self.toggle_all_btn.configure(state="disabled")
            self.status_label.configure(text=self.t("status_found", total=0, blocked=0))
            return

        if self.empty_label.winfo_ismapped():
            self.empty_label.pack_forget()

        for exe in found:
            try:
                rel = str(exe.relative_to(self.target_dir))
            except Exception:
                rel = exe.name
            display_text = truncate_path(rel, MAX_PATH_DISPLAY_LEN)

            row = ctk.CTkFrame(self.scroll_frame, fg_color="transparent")
            row.pack(fill="x", padx=6, pady=3)

            badge = ctk.CTkLabel(
                row,
                text=self.t("badge_checking"),
                font=("Segoe UI", 11, "bold"),
                fg_color=COLORS["secondary"],
                text_color=COLORS["muted"],
                corner_radius=6,
                width=110,
                height=22,
            )
            badge.pack(side="right", padx=(8, 4))

            var = ctk.BooleanVar(value=True)
            cb = ctk.CTkCheckBox(
                row,
                text=display_text,
                variable=var,
                command=self._update_toggle_btn_text,
                fg_color=COLORS["accent"],
                hover_color=COLORS["accent_hover"],
                border_color=COLORS["border"],
                text_color=COLORS["text"],
                font=("Consolas", 12),
                checkbox_width=18,
                checkbox_height=18,
                corner_radius=4,
            )
            cb.pack(side="left", fill="x", expand=True)

            ToolTip(cb, str(exe))

            self.exe_items.append(
                {
                    "path": exe,
                    "rel": rel,
                    "row": row,
                    "var": var,
                    "badge": badge,
                    "blocked": None,
                    "visible": True,
                }
            )

        self.block_btn.configure(state="normal")
        self.unblock_btn.configure(state="normal")
        self.toggle_all_btn.configure(state="normal")
        self._update_toggle_btn_text()
        self.status_label.configure(text=self.t("status_scanning"))

        threading.Thread(target=self._refresh_firewall_status, daemon=True).start()

    def _refresh_firewall_status(self):
        blocked_set = get_blocked_programs_from_firewall()
        blocked_count = 0

        for item in self.exe_items:
            is_blocked = str(item["path"]).lower() in blocked_set
            item["blocked"] = is_blocked
            if is_blocked:
                blocked_count += 1
            self.after(0, self._update_badge, item["badge"], is_blocked)

        self.after(0, self._apply_filters)
        self.after(
            0,
            lambda: self.status_label.configure(
                text=self.t("status_found", total=len(self.exe_items), blocked=blocked_count)
            ),
        )

    def _set_busy(self, busy: bool):
        self.is_busy = busy
        state = "disabled" if busy else "normal"
        self.block_btn.configure(state=state)
        self.unblock_btn.configure(state=state)
        self.browse_btn.configure(state=state)
        self.toggle_all_btn.configure(state=state)

    def _get_selected_exes(self) -> list[Path]:
        return [item["path"] for item in self.exe_items if item["visible"] and item["var"].get()]

    def start_block(self):
        selected = self._get_selected_exes()
        if not selected:
            messagebox.showinfo(self.t("confirm_title"), self.t("no_selected"))
            return
        if not messagebox.askyesno(
            self.t("confirm_title"), self.t("confirm_block", count=len(selected))
        ):
            return
        threading.Thread(target=self._apply_rules, args=(selected, True), daemon=True).start()

    def start_unblock(self):
        selected = self._get_selected_exes()
        if not selected:
            messagebox.showinfo(self.t("confirm_title"), self.t("no_selected"))
            return
        threading.Thread(target=self._apply_rules, args=(selected, False), daemon=True).start()

    def _apply_rules(self, target_exes: list[Path], block: bool):
        self.after(0, self._set_busy, True)
        self.after(0, lambda: self.progress.set(0))

        total = len(target_exes)
        success_count = 0
        errors = []

        for idx, exe in enumerate(target_exes, start=1):
            key = "status_blocking" if block else "status_unblocking"
            self.after(
                0,
                lambda k=key, i=idx, n=exe.name: self.status_label.configure(
                    text=self.t(k, idx=i, total=total, name=n)
                ),
            )

            exe_ok = True
            for direction in ("out", "in"):
                rule_name = make_rule_name(direction, exe)
                run_netsh(["advfirewall", "firewall", "delete", "rule", f"name={rule_name}"])

                if block:
                    ok, err = run_netsh([
                        "advfirewall", "firewall", "add", "rule",
                        f"name={rule_name}",
                        f"dir={direction}",
                        "action=block",
                        f"program={exe}",
                        "enable=yes",
                        "profile=any",
                    ])
                    if not ok:
                        exe_ok = False
                        errors.append(f"{exe.name} ({direction}): {err}")

            if exe_ok:
                success_count += 1

            self.after(0, lambda v=idx / total: self.progress.set(v))

        self._refresh_firewall_status()
        self.after(0, self._set_busy, False)

        msg = (
            self.t("done_block", ok=success_count, total=total)
            if block
            else self.t("done_unblock", total=total)
        )
        if errors:
            self.after(
                0,
                messagebox.showwarning,
                self.t("done_errors_title"),
                msg + "\n\n" + "\n".join(errors[:5]),
            )
        else:
            self.after(0, messagebox.showinfo, self.t("done_title"), msg)


if __name__ == "__main__":
    if sys.platform != "win32":
        print("This program is for Windows only.")
        sys.exit(1)

    if not is_admin():
        relaunch_as_admin()

    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("NetBlocker.Firewall.App")
    app = NetBlockerApp()
    app.mainloop()
