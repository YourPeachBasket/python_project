"""Графический интерфейс приложения
Строит окно tkinter, меню и экраны: редакторы справочников и основных
таблиц (CRUD), текстовые отчёты (выборка, статистика, сводная таблица),
графические отчёты (matplotlib) и экран настроек. Запуск: python main.py
Автор: Христочевская Ксения Андреевна
"""
import os, sys
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, colorchooser, font as tkfont

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR, "Library"))
sys.path.insert(0, os.path.join(BASE_DIR, "Scripts"))
import lib_functions as lf
import app_functions as af

STATE = {
    "root": None,
    "config": None,
    "content_frame": None,
    "status_var": None,
    "tables": {},
    "dirty": set(),    
    "trees": {},
    "title_vars": {},
}

MAX_ROWS_IN_TREE = 200


def main():
    """Точка входа: загружает конфиг, создаёт окно, меню и запускает цикл"""
    config_path = os.path.join(BASE_DIR, "Scripts", "settings.ini")
    STATE["config"] = lf.load_config(config_path)
    af.DATA_DIR = os.path.join(
        BASE_DIR,
        lf.get_setting(STATE["config"], "paths", "data_dir", "Data"),
    )

    root = tk.Tk()
    STATE["root"] = root
    apply_theme(root, STATE["config"])

    build_menu(root)

    STATE["content_frame"] = tk.Frame(root)
    STATE["content_frame"].pack(fill="both", expand=True, padx=12, pady=12)

    build_status_bar(root)
    root.protocol("WM_DELETE_WINDOW", on_close)
    show_welcome()

    root.mainloop()


def apply_theme(root, config):
    """Применяет цвета, шрифт и размеры окна из конфигурации к корню
    Параметры:
        root: корневое окно tkinter
        config: объект configparser.ConfigParser с настройками
    Помимо установки значений по умолчанию через option_add (для будущих
    виджетов) функция рекурсивно перекрашивает уже существующие виджеты,
    чтобы смена темы применялась ко всему окну, а не только к новым элементам
    """
    title = lf.get_setting(config, "window", "title", "Анализ качества вина")
    width = lf.get_setting(config, "window", "width", "1100")
    height = lf.get_setting(config, "window", "height", "700")
    bg = lf.get_setting(config, "appearance", "bg_color", "#FFFFFF")
    fg = lf.get_setting(config, "appearance", "fg_color", "#000000")
    family = lf.get_setting(config, "appearance", "font_family", "Calibri")
    size = lf.get_setting(config, "appearance", "font_size", "11")

    root.title(title)
    root.geometry(f"{width}x{height}")
    root.configure(bg=bg)

    root.option_add("*Font", f"{{{family}}} {size}")
    root.option_add("*Background", bg)
    root.option_add("*Foreground", fg)

    style = ttk.Style()
    style.configure("Treeview", background=bg, foreground=fg,
                    fieldbackground=bg, font=(family, size))
    style.configure("Treeview.Heading", font=(family, size, "bold"))

    _recolor_widget_tree(root, bg, fg)


def _recolor_widget_tree(widget, bg, fg):
    """Рекурсивно задёт цвет фона и текста для виджета и всех его потомков
    Параметры:
        widget: корневой виджет, с которого начинается обход
        bg: цвет фона (строка вида "#RRGGBB")
        fg: цвет текста (строка вида "#RRGGBB")
    Цвет применяется только к классическим (tk) виджетам; ttk-виджеты
    оформляются через ttk.Style и здесь пропускаются. Поля ввода и текстовые
    области оставляют белый фон для читаемости
    """
    cls = widget.winfo_class()
    ttk_classes = {"TButton", "TLabel", "TFrame", "TCombobox",
                   "Treeview", "TScrollbar", "TRadiobutton", "TCheckbutton"}
    try:
        if cls not in ttk_classes:
            if cls in ("Frame", "Labelframe", "Label", "Button",
                       "Checkbutton", "Radiobutton", "Menubutton"):
                widget.configure(bg=bg)
            if cls in ("Label", "Button", "Checkbutton",
                       "Radiobutton", "Menubutton"):
                widget.configure(fg=fg)
            if cls in ("Entry", "Text"):
                widget.configure(fg=fg)
    except tk.TclError:
        pass

    for child in widget.winfo_children():
        _recolor_widget_tree(child, bg, fg)


def build_menu(root):
    """Строит главное меню приложения (Файл, Справочники, Отчёты и т.д.)"""
    menubar = tk.Menu(root)
    root.config(menu=menubar)

    file_menu = tk.Menu(menubar, tearoff=0)
    file_menu.add_command(label="На главную", command=show_welcome)
    file_menu.add_command(label="Настройки…", command=show_settings)
    file_menu.add_separator()
    file_menu.add_command(label="Выход", command=on_close)
    menubar.add_cascade(label="Файл", menu=file_menu)

    ref_menu = tk.Menu(menubar, tearoff=0)
    ref_menu.add_command(label="Типы вин",
                         command=lambda: show_table("wine_types", "Типы вин"))
    ref_menu.add_command(label="Уровни качества",
                         command=lambda: show_table("quality_levels", "Уровни качества"))
    ref_menu.add_command(label="Сорта винограда",
                         command=lambda: show_table("cultivars", "Сорта винограда"))
    menubar.add_cascade(label="Справочники", menu=ref_menu)

    main_menu = tk.Menu(menubar, tearoff=0)
    main_menu.add_command(label="Качество вин",
                          command=lambda: show_table("wines_quality", "Качество вин"))
    main_menu.add_command(label="Сорта вин",
                          command=lambda: show_table("wines_cultivar", "Сорта вин"))
    menubar.add_cascade(label="Основные таблицы", menu=main_menu)

    rep_menu = tk.Menu(menubar, tearoff=0)
    rep_menu.add_command(label="Выборка", command=show_projection_report)
    rep_menu.add_command(label="Статистика", command=show_statistics_report)
    rep_menu.add_command(label="Сводная таблица", command=show_pivot_report)
    rep_menu.add_separator()
    rep_menu.add_command(label="Столбчатая диаграмма",
                         command=lambda: show_chart_report("bar"))
    rep_menu.add_command(label="Гистограмма",
                         command=lambda: show_chart_report("hist"))
    rep_menu.add_command(label="Ящик с усами",
                         command=lambda: show_chart_report("box"))
    rep_menu.add_command(label="Точечная диаграмма",
                         command=lambda: show_chart_report("scatter"))
    menubar.add_cascade(label="Отчеты", menu=rep_menu)

    help_menu = tk.Menu(menubar, tearoff=0)
    help_menu.add_command(label="О программе", command=show_about)
    menubar.add_cascade(label="Справка", menu=help_menu)


def build_status_bar(root):
    """Создаёт строку состояния в нижней части окна"""
    STATE["status_var"] = tk.StringVar(value="Готово")
    status = tk.Label(root, textvariable=STATE["status_var"],
                      anchor="w", relief="sunken", padx=8)
    status.pack(side="bottom", fill="x")


def set_status(text):
    """Обновляет текст в строке состояния"""
    if STATE["status_var"] is not None:
        STATE["status_var"].set(text)


def clear_content():
    """Очищает рабочую область и сбрасывает ссылки на её виджеты"""
    for widget in STATE["content_frame"].winfo_children():
        widget.destroy()
    STATE["trees"].clear()
    STATE["title_vars"].clear()


def get_font_family():
    """Возвращает семейство шрифта из текущей конфигурации"""
    return lf.get_setting(STATE["config"], "appearance", "font_family", "Calibri")


def show_welcome():
    """Показывает стартовый экран с кнопками разделов и отчётов"""
    if not confirm_discard_changes():
        return
    clear_content()
    frame = STATE["content_frame"]
    family = get_font_family()

    tk.Label(frame, text="Анализ качества вин",
             font=(family, 22, "bold")).pack(pady=(20, 4))
    tk.Label(frame, text="Выберите раздел из меню или с панели ниже",
             font=(family, 11, "italic")).pack(pady=(0, 24))

    tk.Label(frame, text="Справочники", font=(family, 14, "bold"),
             anchor="w").pack(fill="x")
    row = tk.Frame(frame)
    row.pack(fill="x", pady=(4, 16))
    for name, label in (
        ("wine_types", "Типы вин"),
        ("quality_levels", "Уровни качества"),
        ("cultivars", "Сорта винограда"),
    ):
        tk.Button(row, text=label, width=22,
                  command=lambda n=name, t=label: show_table(n, t)).pack(side="left", padx=(0, 8))

    tk.Label(frame, text="Основные таблицы", font=(family, 14, "bold"),
             anchor="w").pack(fill="x")
    row = tk.Frame(frame)
    row.pack(fill="x", pady=(4, 16))
    for name, label in (
        ("wines_quality", "Качество вин"),
        ("wines_cultivar", "Сорта вин"),
    ):
        tk.Button(row, text=label, width=22,
                  command=lambda n=name, t=label: show_table(n, t)).pack(side="left", padx=(0, 8))

    tk.Label(frame, text="Отчёты", font=(family, 14, "bold"),
             anchor="w").pack(fill="x")
    row = tk.Frame(frame)
    row.pack(fill="x", pady=(4, 0))
    report_buttons = (
        ("Выборка", show_projection_report),
        ("Статистика", show_statistics_report),
        ("Сводная", show_pivot_report),
        ("Столбчатая", lambda: show_chart_report("bar")),
        ("Гистограмма", lambda: show_chart_report("hist")),
        ("Ящик с усами", lambda: show_chart_report("box")),
        ("Точечная", lambda: show_chart_report("scatter")),
    )
    for label, command in report_buttons:
        tk.Button(row, text=label, width=14,
                  command=command).pack(side="left", padx=(0, 6), pady=2)
    set_status("Готово")


def show_table(name, label):
    """Открывает редактор указанной таблицы (обёртка над show_table_editor)"""
    show_table_editor(name, label)


def show_about():
    """Показывает окно «О программе»"""
    messagebox.showinfo(
        "О программе",
        "Анализ качества вин\n\n"
        "Учебный проект по анализу данных о винах.\n"
        "Версия 1.0",
        parent=STATE["root"],
    )


def reapply_theme():
    """Заново применяет тему из текущего конфига и перерисовывает главный экран
    Используется после изменения настроек, чтобы новые цвета и шрифты
    вступили в силу без перезапуска программы
    """
    apply_theme(STATE["root"], STATE["config"])
    show_welcome()


def show_settings():
    """Экран настроек интерфейса
    Позволяет выбрать цвета (через tkinter.colorchooser), семейство и размер
    шрифта, размеры окна и сохранить их в settings.ini. Изменения применяются
    сразу и сохраняются на диск
    """
    if not confirm_discard_changes():
        return
    clear_content()
    frame = STATE["content_frame"]
    family = get_font_family()
    config = STATE["config"]

    tk.Label(frame, text="Настройки интерфейса",
             font=(family, 16, "bold")).pack(anchor="w", pady=(0, 12))

    form = tk.Frame(frame)
    form.pack(anchor="w", fill="x")

    chosen = {
        "bg_color": lf.get_setting(config, "appearance", "bg_color", "#FFFFFF"),
        "fg_color": lf.get_setting(config, "appearance", "fg_color", "#000000"),
        "accent": lf.get_setting(config, "appearance", "accent", "#7A1F2B"),
    }

    def make_color_row(parent, row, label_text, key):
        tk.Label(parent, text=label_text, font=(family, 11),
                 anchor="w").grid(row=row, column=0, sticky="w", padx=4, pady=6)
        swatch = tk.Label(parent, text="      ", relief="solid", borderwidth=1,
                          bg=chosen[key])
        swatch.grid(row=row, column=1, padx=4, pady=6)
        value_var = tk.StringVar(value=chosen[key])
        tk.Label(parent, textvariable=value_var, font=("Courier New", 10)).grid(
            row=row, column=2, sticky="w", padx=4)

        def pick():
            result = colorchooser.askcolor(color=chosen[key],
                                           parent=STATE["root"],
                                           title=label_text)
            if result and result[1]:
                chosen[key] = result[1]
                swatch.configure(bg=result[1])
                value_var.set(result[1])

        tk.Button(parent, text="Выбрать…", command=pick).grid(
            row=row, column=3, padx=4, pady=6)

    make_color_row(form, 0, "Цвет фона:", "bg_color")
    make_color_row(form, 1, "Цвет текста:", "fg_color")
    make_color_row(form, 2, "Акцентный цвет:", "accent")

    tk.Label(form, text="Шрифт:", font=(family, 11), anchor="w").grid(
        row=3, column=0, sticky="w", padx=4, pady=6)
    families = sorted(set(tkfont.families()))
    common = ["Calibri", "Arial", "Tahoma", "Verdana", "Times New Roman",
              "Courier New", "Segoe UI"]
    family_values = [f for f in common if f in families] or families[:20]
    if family not in family_values and family in families:
        family_values.insert(0, family)
    family_var = tk.StringVar(value=family)
    family_combo = ttk.Combobox(form, state="readonly", width=24,
                                values=family_values, textvariable=family_var)
    family_combo.grid(row=3, column=1, columnspan=2, sticky="w", padx=4, pady=6)

    tk.Label(form, text="Размер шрифта:", font=(family, 11), anchor="w").grid(
        row=4, column=0, sticky="w", padx=4, pady=6)
    size_var = tk.StringVar(
        value=lf.get_setting(config, "appearance", "font_size", "11"))
    size_combo = ttk.Combobox(form, state="readonly", width=6,
                              values=[str(n) for n in range(8, 21)],
                              textvariable=size_var)
    size_combo.grid(row=4, column=1, sticky="w", padx=4, pady=6)

    tk.Label(form, text="Ширина окна:", font=(family, 11), anchor="w").grid(
        row=5, column=0, sticky="w", padx=4, pady=6)
    width_var = tk.StringVar(
        value=lf.get_setting(config, "window", "width", "1100"))
    tk.Entry(form, width=8, textvariable=width_var).grid(
        row=5, column=1, sticky="w", padx=4, pady=6)

    tk.Label(form, text="Высота окна:", font=(family, 11), anchor="w").grid(
        row=6, column=0, sticky="w", padx=4, pady=6)
    height_var = tk.StringVar(
        value=lf.get_setting(config, "window", "height", "700"))
    tk.Entry(form, width=8, textvariable=height_var).grid(
        row=6, column=1, sticky="w", padx=4, pady=6)

    def apply_and_save():
        try:
            size = int(size_var.get())
            width = int(width_var.get())
            height = int(height_var.get())
        except ValueError:
            messagebox.showerror(
                "Ошибка",
                "Размер шрифта и размеры окна должны быть целыми числами.",
                parent=STATE["root"])
            return
        if size < 6 or width < 400 or height < 300:
            messagebox.showerror(
                "Ошибка",
                "Слишком маленькие значения размера шрифта или окна.",
                parent=STATE["root"])
            return

        lf.set_setting(config, "appearance", "bg_color", chosen["bg_color"])
        lf.set_setting(config, "appearance", "fg_color", chosen["fg_color"])
        lf.set_setting(config, "appearance", "accent", chosen["accent"])
        lf.set_setting(config, "appearance", "font_family", family_var.get())
        lf.set_setting(config, "appearance", "font_size", size)
        lf.set_setting(config, "window", "width", width)
        lf.set_setting(config, "window", "height", height)

        config_path = os.path.join(BASE_DIR, "Scripts", "settings.ini")
        try:
            lf.save_config(config_path, config)
        except OSError as exc:
            messagebox.showerror("Ошибка сохранения", str(exc),
                                 parent=STATE["root"])
            return
        messagebox.showinfo("Настройки", "Настройки сохранены и применены.",
                            parent=STATE["root"])
        reapply_theme()

    btn_frame = tk.Frame(frame)
    btn_frame.pack(side="bottom", fill="x", pady=(16, 0))
    tk.Button(btn_frame, text="Применить и сохранить", width=22,
              command=apply_and_save).pack(side="left", padx=2)
    tk.Button(btn_frame, text="На главную", width=14,
              command=show_welcome).pack(side="right", padx=2)
    set_status("Настройки интерфейса")


def show_table_editor(name, label):
    """Строит экран просмотра и редактирования таблицы"""
    if not confirm_discard_changes(exclude=name):
        return
    clear_content()
    frame = STATE["content_frame"]
    family = get_font_family()

    try:
        _ensure_table_loaded(name)
    except (FileNotFoundError, ValueError, OSError) as exc:
        messagebox.showerror(
            "Ошибка загрузки данных",
            f"Не удалось загрузить таблицу «{label}».\n{exc}",
            parent=STATE["root"],
        )
        show_welcome()
        return
    schema = af.get_schema(name)

    title_var = tk.StringVar(value=_format_editor_title(name, label))
    STATE["title_vars"][name] = title_var
    tk.Label(frame, textvariable=title_var,
             font=(family, 16, "bold")).pack(anchor="w", pady=(0, 8))

    toolbar = tk.Frame(frame)
    toolbar.pack(fill="x", pady=(0, 8))

    tk.Button(toolbar, text="Добавить", width=12,
              command=lambda: open_record_dialog(name, "add")).pack(side="left", padx=2)
    tk.Button(toolbar, text="Изменить", width=12,
              command=lambda: edit_selected(name)).pack(side="left", padx=2)
    tk.Button(toolbar, text="Удалить", width=12,
              command=lambda: delete_selected(name)).pack(side="left", padx=2)

    tk.Frame(toolbar, width=24).pack(side="left")

    tk.Button(toolbar, text="Сохранить", width=12,
              command=lambda: save_table_action(name, label)).pack(side="left", padx=2)
    tk.Button(toolbar, text="Сохранить в файл…", width=16,
              command=lambda: save_table_as(name)).pack(side="left", padx=2)
    tk.Button(toolbar, text="Загрузить из файла…", width=18,
              command=lambda: load_table_from(name, label)).pack(side="left", padx=2)
    tk.Button(toolbar, text="Обновить", width=10,
              command=lambda: refresh_table(name, label)).pack(side="left", padx=2)

    tk.Button(toolbar, text="На главную", width=12,
              command=show_welcome).pack(side="right", padx=2)

    tree_frame = tk.Frame(frame)
    tree_frame.pack(fill="both", expand=True)
    headers = [(c["key"], c["label"]) for c in schema["columns"]]
    tree = _build_empty_tree(tree_frame, headers)
    STATE["trees"][name] = tree
    tree.bind("<Double-1>", lambda _event, n=name: edit_selected(n))

    _refresh_editor_view(name, label)


def _build_empty_tree(parent, headers):
    """Создаёт пустой Treeview с заданными столбцами и полосами прокрутки"""
    keys = [h[0] for h in headers]
    labels = [h[1] for h in headers]
    tree = ttk.Treeview(parent, columns=keys, show="headings", height=20)
    for key, label in zip(keys, labels):
        tree.heading(key, text=label)
        tree.column(key, width=130, anchor="w")

    vsb = ttk.Scrollbar(parent, orient="vertical", command=tree.yview)
    hsb = ttk.Scrollbar(parent, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
    tree.grid(row=0, column=0, sticky="nsew")
    vsb.grid(row=0, column=1, sticky="ns")
    hsb.grid(row=1, column=0, sticky="ew")
    parent.rowconfigure(0, weight=1)
    parent.columnconfigure(0, weight=1)
    return tree


def _compute_fk_label_maps(schema):
    """Строит словари «ID справочника -> подпись» для внешних ключей"""
    fk_maps = {}
    for col in schema["columns"]:
        if "fk" not in col:
            continue
        ref_name = col["fk"]
        _ensure_table_loaded(ref_name)
        ref_df = STATE["tables"][ref_name]
        ref_pk = af.REFERENCE_SCHEMAS[ref_name]["pk"]
        label_col = af.get_label_column(ref_name)
        fk_maps[col["key"]] = dict(zip(ref_df[ref_pk], ref_df[label_col]))
    return fk_maps


def _populate_tree(tree, df, schema, fk_maps, max_rows=MAX_ROWS_IN_TREE):
    """Заполняет Treeview строками таблицы, подставляя подписи вместо ID"""
    for iid in tree.get_children():
        tree.delete(iid)
    keys = [c["key"] for c in schema["columns"]]
    for idx, row in df.head(max_rows).iterrows():
        values = []
        for key in keys:
            raw = row[key]
            if key in fk_maps:
                values.append(fk_maps[key].get(raw, f"#{raw}"))
            else:
                values.append(raw)
        tree.insert("", "end", iid=str(idx), values=values)

def _ensure_table_loaded(name):
    """Загружает таблицу в память, если она ещё не загружена"""
    if name not in STATE["tables"]:
        STATE["tables"][name] = af.get_table(name)


def _format_editor_title(name, label):
    """Формирует заголовок редактора с пометкой о несохранённых изменениях"""
    marker = " *" if name in STATE["dirty"] else ""
    return f"{label}{marker}"


def _format_editor_status(name, label):
    """Формирует строку состояния редактора с числом записей"""
    rows = len(STATE["tables"].get(name, []))
    marker = "  (есть несохранённые изменения)" if name in STATE["dirty"] else ""
    if rows > MAX_ROWS_IN_TREE:
        return f"{label}: {rows} записей, показаны первые {MAX_ROWS_IN_TREE}{marker}"
    return f"{label}: {rows} записей{marker}"


def _refresh_editor_view(name, label):
    """Перечитывает данные в Treeview и обновляет заголовок и статус"""
    tree = STATE["trees"].get(name)
    if tree is None:
        return
    schema = af.get_schema(name)
    fk_maps = _compute_fk_label_maps(schema)
    _populate_tree(tree, STATE["tables"][name], schema, fk_maps)
    if name in STATE["title_vars"]:
        STATE["title_vars"][name].set(_format_editor_title(name, label))
    set_status(_format_editor_status(name, label))


def _mark_dirty(name):
    """Помечает таблицу как изменённую (есть несохранённые правки)"""
    STATE["dirty"].add(name)


def _mark_clean(name):
    """Снимает пометку об изменениях с таблицы"""
    STATE["dirty"].discard(name)


def _get_selected_index(name):
    """Возвращает индекс выбранной в таблице строки или None"""
    tree = STATE["trees"].get(name)
    if tree is None:
        return None
    selection = tree.selection()
    if not selection:
        return None
    return int(selection[0])


def _label_of(name):
    """Возвращает название таблицы по её имени"""
    return af.get_schema(name)["title"]

def edit_selected(name):
    """Открывает диалог изменения выбранной записи"""
    idx = _get_selected_index(name)
    if idx is None:
        messagebox.showinfo("Изменение записи",
                            "Сначала выберите строку в таблице.",
                            parent=STATE["root"])
        return
    open_record_dialog(name, "edit", row_index=idx)


def delete_selected(name):
    """Удаляет выбранную запись с проверкой ссылочной целостности"""
    idx = _get_selected_index(name)
    if idx is None:
        messagebox.showinfo("Удаление записи",
                            "Сначала выберите строку в таблице.",
                            parent=STATE["root"])
        return
    df = STATE["tables"][name]
    schema = af.get_schema(name)
    pk = schema["pk"]
    id_value = df.iloc[idx][pk]

    if name in af.REFERENCE_USAGES and af.is_reference_in_use(name, id_value):
        usages = af.REFERENCE_USAGES.get(name, [])
        used_in = ", ".join(t for t, _ in usages)
        messagebox.showerror(
            "Удаление невозможно",
            f"Запись {pk}={id_value} используется в таблице: {used_in}.\n"
            "Сначала удалите или измените связанные записи.",
            parent=STATE["root"],
        )
        return

    if not messagebox.askyesno(
        "Подтверждение удаления",
        f"Удалить запись {pk}={id_value}?",
        parent=STATE["root"],
    ):
        return

    try:
        STATE["tables"][name] = af.delete_record(df, idx)
    except IndexError as exc:
        messagebox.showerror("Ошибка", str(exc), parent=STATE["root"])
        return

    _mark_dirty(name)
    _refresh_editor_view(name, _label_of(name))


def save_table_action(name, label=None):
    """Сохраняет таблицу в стандартное бинарное хранилище"""
    if label is None:
        label = _label_of(name)
    try:
        af.save_table(name, STATE["tables"][name])
    except (OSError, ValueError) as exc:
        messagebox.showerror("Ошибка сохранения", str(exc), parent=STATE["root"])
        return
    _mark_clean(name)
    if name in STATE["title_vars"]:
        STATE["title_vars"][name].set(_format_editor_title(name, label))
    set_status(_format_editor_status(name, label))
    messagebox.showinfo("Сохранение",
                        f"Таблица «{label}» сохранена.",
                        parent=STATE["root"])


def save_table_as(name):
    """Сохраняет таблицу в выбранный пользователем файл"""
    schema = af.get_schema(name)
    path = filedialog.asksaveasfilename(
        title=f"Сохранить «{schema['title']}» в файл",
        defaultextension=".pkl",
        initialfile=f"{name}.pkl",
        filetypes=[("Бинарный файл pickle", "*.pkl"), ("Все файлы", "*.*")],
        parent=STATE["root"],
    )
    if not path:
        return
    try:
        lf.write_binary(path, STATE["tables"][name])
    except (OSError, ValueError) as exc:
        messagebox.showerror("Ошибка сохранения", str(exc), parent=STATE["root"])
        return
    messagebox.showinfo("Экспорт",
                        f"Записано {len(STATE['tables'][name])} записей в файл:\n{path}",
                        parent=STATE["root"])


def load_table_from(name, label):
    """Загружает таблицу из выбранного пользователем файла"""
    schema = af.get_schema(name)
    path = filedialog.askopenfilename(
        title=f"Загрузить «{schema['title']}» из файла",
        filetypes=[("Бинарный файл pickle", "*.pkl"), ("Все файлы", "*.*")],
        parent=STATE["root"],
    )
    if not path:
        return
    try:
        df = af.load_table_from_file(name, path)
    except (FileNotFoundError, ValueError, OSError) as exc:
        messagebox.showerror("Ошибка загрузки", str(exc), parent=STATE["root"])
        return
    STATE["tables"][name] = df
    _mark_dirty(name)
    _refresh_editor_view(name, label)
    messagebox.showinfo(
        "Загрузка",
        f"Загружено {len(df)} записей из файла.\n"
        "Нажмите «Сохранить», чтобы записать в стандартное хранилище.",
        parent=STATE["root"],
    )


def refresh_table(name, label):
    """Перечитывает таблицу с диска, при необходимости подтвердив отмену правок"""
    if name in STATE["dirty"]:
        if not messagebox.askyesno(
            "Отменить изменения",
            "В таблице есть несохранённые изменения. Перечитать с диска?",
            parent=STATE["root"],
        ):
            return
    try:
        STATE["tables"][name] = af.get_table(name)
    except (FileNotFoundError, ValueError) as exc:
        messagebox.showerror("Ошибка обновления", str(exc), parent=STATE["root"])
        return
    _mark_clean(name)
    _refresh_editor_view(name, label)

def open_record_dialog(name, mode, row_index=None):
    """Открывает модальный диалог добавления или изменения записи"""
    schema = af.get_schema(name)
    df = STATE["tables"][name]
    family = get_font_family()

    if mode == "edit":
        if row_index is None or row_index < 0 or row_index >= len(df):
            messagebox.showerror("Ошибка", "Запись не выбрана", parent=STATE["root"])
            return
        current = df.iloc[row_index].to_dict()
        title = f"Изменить запись: {schema['title']}"
    else:
        current = {col["key"]: "" for col in schema["columns"]}
        current[schema["pk"]] = af.next_id(df, schema["pk"])
        title = f"Добавить запись: {schema['title']}"

    dialog = tk.Toplevel(STATE["root"])
    dialog.title(title)
    dialog.transient(STATE["root"])
    dialog.grab_set()
    dialog.resizable(False, False)
    dialog.configure(padx=12, pady=12)

    cols = schema["columns"]
    n_cols = len(cols)
    use_two_cols = n_cols > 6
    rows_per_col = (n_cols + 1) // 2 if use_two_cols else n_cols

    entries = {}
    fk_options = {}

    def _grid_position(i):
        if use_two_cols:
            return (i % rows_per_col, (i // rows_per_col) * 2)
        return (i, 0)

    for i, col in enumerate(cols):
        row, col_offset = _grid_position(i)
        tk.Label(dialog, text=col["label"] + ":",
                 font=(family, 11), anchor="w").grid(
                     row=row, column=col_offset, sticky="w", padx=4, pady=4)

        is_fk = "fk" in col and col.get("editable", True)
        if is_fk:
            _populate_fk_widget(dialog, col, current, entries, fk_options,
                                row, col_offset + 1, family)
        else:
            _populate_entry_widget(dialog, col, current, entries, schema,
                                   row, col_offset + 1, family)

    for col in cols:
        if col.get("editable", True):
            widget, _ = entries[col["key"]]
            widget.focus_set()
            break

    def on_ok():
        try:
            values = _collect_dialog_values(cols, entries, fk_options, schema)
            af.validate_record(name, values,
                               data_dir=af.DATA_DIR,
                               references=STATE["tables"])
            if mode == "add":
                STATE["tables"][name] = af.add_record(df, values,
                                                     id_column=schema["pk"])
            else:
                STATE["tables"][name] = af.modify_record(df, row_index, values)
        except (ValueError, KeyError) as exc:
            messagebox.showerror("Ошибка ввода", str(exc), parent=dialog)
            return
        _mark_dirty(name)
        _refresh_editor_view(name, _label_of(name))
        dialog.destroy()

    btn_row = rows_per_col
    btn_span = 4 if use_two_cols else 2
    btn_frame = tk.Frame(dialog)
    btn_frame.grid(row=btn_row, column=0, columnspan=btn_span, pady=(12, 0))
    tk.Button(btn_frame, text="OK", width=10, command=on_ok).pack(side="left", padx=6)
    tk.Button(btn_frame, text="Отмена", width=10,
              command=dialog.destroy).pack(side="left", padx=6)

    dialog.bind("<Return>", lambda _event: on_ok())
    dialog.bind("<Escape>", lambda _event: dialog.destroy())

    dialog.wait_window()


def _populate_fk_widget(dialog, col, current, entries, fk_options,
                        row, column, family):
    """Создаёт выпадающий список значений справочника для внешнего ключа"""
    ref_name = col["fk"]
    _ensure_table_loaded(ref_name)
    ref_df = STATE["tables"][ref_name]
    ref_pk = af.REFERENCE_SCHEMAS[ref_name]["pk"]
    label_col = af.get_label_column(ref_name)

    options = [(int(r[ref_pk]), str(r[label_col])) for _, r in ref_df.iterrows()]
    fk_options[col["key"]] = options

    combo = ttk.Combobox(dialog, values=[lbl for _, lbl in options],
                         state="readonly", font=(family, 11), width=28)
    combo.grid(row=row, column=column, padx=4, pady=4, sticky="w")

    current_value = current.get(col["key"])
    if current_value not in (None, ""):
        try:
            current_id = int(current_value)
            for i, (id_, _) in enumerate(options):
                if id_ == current_id:
                    combo.current(i)
                    break
        except (ValueError, TypeError):
            pass
    elif options:
        combo.current(0)

    entries[col["key"]] = (combo, "combo")


def _populate_entry_widget(dialog, col, current, entries, schema,
                           row, column, family):
    """Создаёт поле ввода для обычного (не ключевого) столбца"""
    entry = tk.Entry(dialog, font=(family, 11), width=30)
    entry.grid(row=row, column=column, padx=4, pady=4, sticky="w")
    raw = current.get(col["key"])
    if raw is not None:
        entry.insert(0, str(raw))
    if not col.get("editable", True) or col["key"] == schema["pk"]:
        entry.config(state="readonly", readonlybackground="#EEEEEE")
    entries[col["key"]] = (entry, "entry")


def _collect_dialog_values(cols, entries, fk_options, schema):
    """Собирает и приводит к типам значения из полей диалога записи"""
    values = {}
    for col in cols:
        widget, kind = entries[col["key"]]
        if kind == "combo":
            idx = widget.current()
            if idx < 0:
                raise ValueError(f"Поле «{col['label']}»: значение не выбрано")
            values[col["key"]] = fk_options[col["key"]][idx][0]
        else:
            raw = widget.get()
            if col["key"] == schema["pk"]:
                values[col["key"]] = af.coerce_value(raw, "int")
            else:
                values[col["key"]] = af.coerce_value(raw, col.get("type", "str"))
    return values

def confirm_discard_changes(exclude=None):
    """Запрашивает подтверждение, если есть несохранённые изменения"""
    dirty = STATE["dirty"] - ({exclude} if exclude else set())
    if not dirty:
        return True
    names = ", ".join(af.get_schema(n)["title"] for n in dirty
                      if n in af.TABLE_SCHEMAS)
    if not names:
        return True
    return messagebox.askyesno(
        "Несохранённые изменения",
        f"В таблицах есть несохранённые изменения: {names}.\n"
        "Продолжить без сохранения?",
        parent=STATE["root"],
    )


def on_close():
    """Обработчик закрытия окна с проверкой несохранённых изменений"""
    if STATE["dirty"]:
        names = ", ".join(af.get_schema(n)["title"] for n in STATE["dirty"]
                          if n in af.TABLE_SCHEMAS)
        if not messagebox.askyesno(
            "Выход из программы",
            f"Есть несохранённые изменения: {names}.\nВыйти без сохранения?",
            parent=STATE["root"],
        ):
            return
    STATE["root"].destroy()

def _get_output_dir():
    """Возвращает путь к каталогу текстовых отчётов"""
    return os.path.join(
        BASE_DIR,
        lf.get_setting(STATE["config"], "paths", "output_dir", "Output")
    )

def _get_graphics_dir():
    """Возвращает путь к каталогу графических отчётов"""
    return os.path.join(
        BASE_DIR,
        lf.get_setting(STATE["config"], "paths", "graphics_dir", "Graphics").strip()
    )

def _build_table_picker(parent, var, family):
    """Создаёт переключатель источника данных (основной таблицы)"""
    tk.Label(parent, text="Источник данных:", font=(family, 11, "bold"), anchor='w').pack(anchor="w")
    row = tk.Frame(parent)
    row.pack(anchor="w", pady=(2, 8))
    for name, label in (("wines_quality", "Качество вин"),
                        ("wines_cultivar", "Сорта вин")):
        tk.Radiobutton(row, text=label, variable=var, value=name, font=(family, 11)).pack(side="left", padx=(0, 12))

def _build_report_textbox(parent, family):
    """Создаёт текстовое поле с прокруткой для вывода отчёта"""
    text_frame = tk.Frame(parent)
    text_frame.pack(fill="both", expand=True)
    text = tk.Text(text_frame, font=("Courier New", 10), wrap="none")
    vsb = ttk.Scrollbar(text_frame, orient="vertical", command=text.yview)
    hsb = ttk.Scrollbar(text_frame, orient="horizontal", command=text.xview)
    text.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
    text.grid(row=0, column=0, sticky="nsew")
    vsb.grid(row=0, column=1, sticky="ns")
    hsb.grid(row=1, column=0, sticky="ew")
    text_frame.rowconfigure(0, weight=1)
    text_frame.columnconfigure(0, weight=1)
    return text

def _set_text(text_widget, content):
    """Заменяет содержимое текстового поля переданной строкой"""
    text_widget.configure(state="normal")
    text_widget.delete("1.0", "end")
    text_widget.insert("1.0", content)

def _save_text_report(default_name, content):
    """Сохраняет текстовый отчёт в каталог Output и сообщает о результате"""
    output_dir = _get_output_dir()
    try:
        path = af.save_report_text(output_dir, default_name, content)
    except OSError as exc:
        messagebox.showerror("Ошибка сохранения", str(exc), parent=STATE["root"])
        return False
    messagebox.showinfo("Сохранение", f"Отчёт сохранён:\n{path}", parent=STATE["root"])
    return True

def _get_enriched_for_report(table_name):
    """Подготавливает основную таблицу с подписями справочников для отчёта"""
    _ensure_table_loaded(table_name)
    for _, ref_name in af.FOREIGN_KEYS.get(table_name, []):
        _ensure_table_loaded(ref_name)
    refs = {ref: STATE["tables"][ref] for _, ref in af.FOREIGN_KEYS.get(table_name, [])}
    df = STATE["tables"][table_name].copy()
    for fk_column, ref_name in af.FOREIGN_KEYS.get(table_name, []):
        ref_df = refs[ref_name]
        ref_pk = af.PRIMARY_KEYS[ref_name]
        keep = [ref_pk]
        for col in af.REFERENCE_SCHEMAS[ref_name]["columns"]:
            if col["key"] != ref_pk and col.get("type") == "str":
                keep.append(col["key"])
        df = df.merge(ref_df[keep], on=fk_column, how="left")
    return df

def show_projection_report():
    """Экран текстового отчёта «Выборка»: выбор столбцов, фильтры, вывод таблицы"""
    if not confirm_discard_changes():
        return
    clear_content()
    frame = STATE["content_frame"]
    family = get_font_family()

    tk.Label(frame, text="Отчёт по выборке", font=(family, 16, "bold")).pack(anchor="w", pady=(0, 8))

    table_var = tk.StringVar(value="wines_quality")
    _build_table_picker(frame, table_var, family)

    cols_label = tk.Label(frame, text="Отметьте нужные столбцы для вывода:", font=(family, 11, "bold"), anchor="w")
    cols_label.pack(anchor="w", pady=(4, 2))
    cols_frame = tk.Frame(frame, relief="groove", borderwidth=1)
    cols_frame.pack(fill="x", pady=(0, 8))
    column_vars = {}

    def rebuild_columns():
        for w in cols_frame.winfo_children():
            w.destroy()
        column_vars.clear()
        table = table_var.get()
        schema = af.get_schema(table)
        all_cols = []
        for col in schema["columns"]:
            all_cols.append((col["key"], col["label"]))
        for _, ref_name in af.FOREIGN_KEYS.get(table, []):
            ref_pk = af.PRIMARY_KEYS[ref_name]
            for col in af.REFERENCE_SCHEMAS[ref_name]["columns"]:
                if col["key"] != ref_pk and col.get("type") == "str":
                    all_cols.append((col["key"], col["label"]))

        per_col = (len(all_cols)+3)//4
        for i, (key, label) in enumerate(all_cols):
            var = tk.BooleanVar(value=True)
            column_vars[key] = (var, label)
            r = i%per_col
            c = i//per_col
            tk.Checkbutton(cols_frame, text=label, variable=var, font=(family, 10), anchor="w").grid(
                row=r, column=c, sticky="w", padx=4, pady=1
            )

    select_frame = tk.Frame(frame)
    select_frame.pack(fill="x", pady=(0, 8))
    tk.Button(select_frame, text="Отметить все",
    command = lambda: [v.set(True) for v, _ in column_vars.values()]).pack(side="left", padx=(0,4))
    tk.Button(select_frame, text="Снять отметки", command=lambda: [v.set(False) for v, _ in column_vars.values()]).pack(side="left", padx=(0,4))
    
    tk.Label(frame, text="Фильтры:", font=(family, 11, "bold"), anchor="w").pack(anchor="w", pady=(4,2))
    filters_frame = tk.Frame(frame, relief="groove", borderwidth=1)
    filters_frame.pack(fill="x", pady=(0, 8))
    filter_rows=[]

    def add_filter_row():
        row_frame = tk.Frame(filters_frame)
        row_frame.pack(fill="x", padx=4, pady=2)
        col_options = [(k, lbl) for k, (_, lbl) in column_vars.items()]
        col_combo = ttk.Combobox(row_frame, state="readonly", width=22, 
                               values=[lbl for _, lbl in col_options],
                               font=(family, 10))
        col_combo.pack(side="left", padx=(0,4))
        if col_options:
            col_combo.current(0)
        op_combo = ttk.Combobox(row_frame, state="readonly", width=10, 
                                values=["==", "!=", "<", "<=", ">", ">=", "in", "contains"],
                                font=(family, 10))
        op_combo.pack(side="left", padx=(0, 4))
        op_combo.current(0)
        val_entry = tk.Entry(row_frame, width=24, font=(family, 10))
        val_entry.pack(side="left", padx=(0,4))

        row_data = {"col_combo": col_combo,
                    "op_combo": op_combo,
                    "val_entry": val_entry,
                    "frame": row_frame,
                    "col_options": col_options
                    }
        
        def remove_this():
            row_frame.destroy()
            filter_rows.remove(row_data)
        
        tk.Button(row_frame, text="X", width=2, command=remove_this).pack(side="left")
        filter_rows.append(row_data)

    tk.Button(frame, text="Добавить условие", command=add_filter_row).pack(anchor="w", pady=(0,8))

    btn_frame = tk.Frame(frame)
    btn_frame.pack(side="bottom", fill="x", pady=(8, 0))

    result_text = _build_report_textbox(frame, family)
    last_report = {"content":None, "table":None}

    def generate():
        table = table_var.get()
        selected = [k for k, (var, _) in column_vars.items() if var.get()]
        if not selected:
            messagebox.showerror("Ошибка", "Выберите хотя бы один столбец", parent=STATE["root"])
            return
        filters = []
        for fr in filter_rows:
            idx = fr["col_combo"].current()
            if idx<0:
                continue
            col_key = fr["col_options"][idx][0]
            op = fr["op_combo"].get()
            raw_val = fr["val_entry"].get().strip()
            if raw_val == "":
                continue
            value = _parse_filter_value(op, raw_val)
            filters.append({"column": col_key, "op":op, "value":value})
        try:
            df = _get_enriched_for_report(table)
            result = af.build_projection_report(df, selected, filters)
        except (KeyError, ValueError, FileNotFoundError, OSError) as exc:
            messagebox.showerror("Ошибка построения отчёта", str(exc), parent=STATE["root"])
            return
        
        result_display = result.rename(columns=_build_column_labels(table))
        title = "Отчёт по выборке"
        extra = [f"Источник: {af.get_schema(table)['title']}",
                 f"Столбцов: {len(selected)}, строк: {len(result)}"]
        if filters:
            extra.append("Фильтры")
            for cond in filters:
                col_label = column_vars[cond["column"]][1] if cond["column"] in column_vars else cond["column"]
                extra.append(f"{col_label} {cond['op']} {cond['value']}")
        content = af.format_report_text(title, result_display, extra)
        _set_text(result_text, content)
        last_report["content"] = content
        last_report["table"] = table
        set_status(f"Построена выборка на {len(result)} строк")

    def save():
        if not last_report["content"]:
            messagebox.showinfo("Сохранение", "Сначала постройте отчёт", parent=STATE["root"])
            return
        _save_text_report(f"projection_{last_report['table']}", last_report["content"])

    tk.Button(btn_frame, text="Построить", width=14, command=generate).pack(side="left", padx=2)
    tk.Button(btn_frame, text="Сохранить в файл", width=18, command=save).pack(side="left", padx=2)
    tk.Button(btn_frame, text="На главную", width=14, command=show_welcome).pack(side="right", padx=2)
    table_var.trace_add("write", lambda *a: rebuild_columns())
    rebuild_columns()
    set_status("Выберите параметры и нажмите «Построить»")

def _parse_filter_value(op, raw):
    """Разбирает введённое значение фильтра с учётом оператора"""
    if op == "in":
        parts = [p.strip() for p in raw.replace(";", ",").split(",") if p.strip()]
        return [_try_parse_scalar(p) for p in parts]
    if op == "contains":
        return raw
    return _try_parse_scalar(raw)

def _try_parse_scalar(text):
    """Пытается привести текст к числу, иначе возвращает строку"""
    text = text.strip()
    try:
        if "." in text or "," in text:
            return float(text.replace(",", "."))
        return int(text)
    except ValueError:
        return text
    
def _build_column_labels(table_name):
    """Строит словарь «ключ столбца -> русская подпись» для таблицы"""
    schema = af.get_schema(table_name)
    labels = {col["key"]: col["label"] for col in schema["columns"]}
    for _, ref_name in af.FOREIGN_KEYS.get(table_name, []):
        ref_pk = af.PRIMARY_KEYS[ref_name]
        for col in af.REFERENCE_SCHEMAS[ref_name]["columns"]:
            if col["key"] != ref_pk and col.get("type") == "str":
                labels[col["key"]] = col["label"]
    return labels

def show_statistics_report():
    """Экран отчёта «Статистика»: частоты для качественных, числовые меры для количественных"""
    if not confirm_discard_changes():
        return
    clear_content()
    frame = STATE["content_frame"]
    family = get_font_family()

    tk.Label(frame, text="Отчёт по статистике", font=(family, 16, "bold")).pack(anchor="w", pady=(0, 8))

    table_var = tk.StringVar(value="wines_quality")
    _build_table_picker(frame, table_var, family)

    tk.Label(frame, text="Тип атрибута", font=(family, 10, "bold"), anchor="w").pack(anchor="w")
    kind_var = tk.StringVar(value="qualitative")
    kind_row = tk.Frame(frame)
    kind_row.pack(anchor="w", pady=(2, 8))
    tk.Radiobutton(kind_row, text="Качественный", variable=kind_var, value="qualitative", font=(family, 11)).pack(side="left", padx=(0, 12))
    tk.Radiobutton(kind_row, text="Количественный", variable=kind_var, value="quantitative", font=(family, 11)).pack(side="left", padx=(0, 12))

    attrs_frame = tk.Frame(frame, relief="groove", borderwidth=1)
    attrs_frame.pack(fill="x", pady=(0, 8))
    attr_state = {"qual_combo":None, "qual_options": [], "quant_vars": {}}

    def rebuild_attrs():
        for w in attrs_frame.winfo_children():
            w.destroy()
        attr_state["qual_combo"] = None
        attr_state["qual_options"] = []
        attr_state["quant_vars"] = {}
        table = table_var.get()
        kind = kind_var.get()
        if kind == "qualitative":
            qual = af.get_qualitative_attrs(table)
            tk.Label(attrs_frame, text="Выберите атрибут", font=(family, 11), anchor="w").pack(anchor="w", padx=4, pady=2)
            combo = ttk.Combobox(attrs_frame, state="readonly", values=[lbl for _, lbl in qual], font=(family, 11), width=30)
            combo.pack(anchor="w", padx=4, pady=2)
            if qual:
                combo.current(0)
            attr_state["qual_combo"] = combo
            attr_state["qual_options"] = qual
        else:
            quant = af.get_quantitative_attrs(table)
            tk.Label(attrs_frame, text="Выберите атрибуты:", font=(family, 11), anchor="w").pack(anchor="w", padx=4, pady=2)
            per_col = (len(quant)+2)//3
            grid = tk.Frame(attrs_frame)
            grid.pack(anchor="w", padx=4, pady=2)
            for i, (key, label) in enumerate(quant):
                var = tk.BooleanVar(value=True)
                attr_state["quant_vars"][key] = (var, label)
                r=i%per_col
                c=i//per_col
                tk.Checkbutton(grid, text=label, variable=var, font=(family, 10), anchor="w").grid(row=r, column=c, sticky="w", padx=4)

    btn_frame = tk.Frame(frame)
    btn_frame.pack(side="bottom", fill="x", pady=(8, 0))

    result_text = _build_report_textbox(frame, family)
    last_report = {"content":None, "table":None, "kind":None}

    def generate():
        table = table_var.get()
        kind = kind_var.get()
        try:
            df = _get_enriched_for_report(table)
            if kind == "qualitative":
                combo = attr_state["qual_combo"]
                qual = attr_state["qual_options"]
                if combo is None or not qual:
                    return
                idx = combo.current()
                if idx <0:
                    messagebox.showerror("Ошибка", "Выберите атрибут", parent=STATE["root"])
                    return
                attr_key, attr_label = qual[idx]
                stats = af.build_qualitative_stats(df, attr_key)
                total_vals = int(stats["Количество"].sum()) if not stats.empty else 0
                title = f"Статистика: {attr_label}"
                extra = [f"Источник: {af.get_schema(table)['title']}",
                         f"Всего значений: {total_vals}"]
                content = af.format_report_text(title, stats, extra)
            else:
                selected = [(k, lbl) for k, (var, lbl) in attr_state["quant_vars"].items() if var.get()]
                if not selected:
                    messagebox.showerror("Ошибка", "Выберите хотя бы один атрибут", parent=STATE["root"])
                    return
                keys = [k for k, _ in selected]
                stats = af.build_quantitative_stats(df, keys)
                stats = stats.rename(columns=dict(selected))
                title = "Статистика: количественные атрибуты"
                extra = [f"Источник: {af.get_schema(table)['title']}", f"Записей: {len(df)}"]
                content = af.format_report_text(title, stats, extra)
        except (KeyError, ValueError, FileNotFoundError, OSError) as exc:
            messagebox.showerror("Ошибка построения отчёта", str(exc), parent=STATE["root"])
            return
        _set_text(result_text, content)
        last_report["content"] = content
        last_report["table"] = table
        last_report["kind"] = kind
        set_status("Статистика построена")

    def save():
        if not last_report["content"]:
            messagebox.showinfo("Сохранение", "Сначала постройте отчёт.", parent=STATE["root"])
            return
        _save_text_report(
            f"stats_{last_report['kind']}_{last_report['table']}",
            last_report["content"],
        )

    tk.Button(btn_frame, text="Построить", width=14, command=generate).pack(side="left", padx=2)
    tk.Button(btn_frame, text="Сохранить в файл", width=18, command=save).pack(side="left", padx=2)
    tk.Button(btn_frame, text="На главную", width=14, command=show_welcome).pack(side="right", padx=2)

    table_var.trace_add("write", lambda *a: rebuild_attrs())
    kind_var.trace_add("write", lambda *a: rebuild_attrs())
    rebuild_attrs()
    set_status("Отчёт по статистике: выберите параметры и нажмите «Построить»")

def show_pivot_report():
    """Экран отчёта «Сводная таблица»: два качественных атрибута и функция агрегации"""
    if not confirm_discard_changes():
        return
    clear_content()
    frame = STATE["content_frame"]
    family = get_font_family()

    tk.Label(frame, text="Отчёт «Сводная таблица»", font=(family, 16, "bold")).pack(anchor="w", pady=(0, 8))

    table_var = tk.StringVar(value="wines_quality")
    _build_table_picker(frame, table_var, family)

    params = tk.Frame(frame)
    params.pack(fill="x", pady=(0, 8))

    tk.Label(params, text="Строки:", font=(family, 11), anchor="w").grid(
        row=0, column=0, sticky="w", padx=4, pady=4)
    row_combo = ttk.Combobox(params, state="readonly", font=(family, 11), width=28)
    row_combo.grid(row=0, column=1, sticky="w", padx=4, pady=4)

    tk.Label(params, text="Столбцы:", font=(family, 11), anchor="w").grid(
        row=1, column=0, sticky="w", padx=4, pady=4)
    col_combo = ttk.Combobox(params, state="readonly", font=(family, 11), width=28)
    col_combo.grid(row=1, column=1, sticky="w", padx=4, pady=4)
 
    tk.Label(params, text="Функция:", font=(family, 11), anchor="w").grid(
        row=2, column=0, sticky="w", padx=4, pady=4)
    agg_combo = ttk.Combobox(
        params, state="readonly", font=(family, 11), width=28, 
        values=list(af.AGGREGATION_FUNCTIONS.keys()))
    agg_combo.grid(row=2, column=1, sticky="w", padx=4, pady=4)
    agg_combo.current(0)
 
    tk.Label(params, text="Значения:", font=(family, 11), anchor="w").grid(
        row=3, column=0, sticky="w", padx=4, pady=4)
    val_combo = ttk.Combobox(params, state="readonly", font=(family, 11), width=28)
    val_combo.grid(row=3, column=1, sticky="w", padx=4, pady=4)
    val_hint = tk.Label(params,
                        text="Не нужно для функции «Количество»",
                        font=(family, 9, "italic"))
    val_hint.grid(row=3, column=2, sticky="w", padx=8)

    state_pivot = {"qual": [], "quant": []}
 
    def rebuild_combos():
        table = table_var.get()
        qual = af.get_qualitative_attrs(table)
        quant = af.get_quantitative_attrs(table)
        state_pivot["qual"] = qual
        state_pivot["quant"] = quant
        qual_labels = [lbl for _, lbl in qual]
        quant_labels = [lbl for _, lbl in quant]
        row_combo["values"] = qual_labels
        col_combo["values"] = qual_labels
        val_combo["values"] = quant_labels
        if qual:
            row_combo.current(0)
            col_combo.current(min(1, len(qual) - 1))
        if quant:
            val_combo.current(0)

    btn_frame = tk.Frame(frame)
    btn_frame.pack(side="bottom", fill="x", pady=(8, 0))

    result_text = _build_report_textbox(frame, family)
    last_report = {"content": None, "table": None}

    def generate():
        table = table_var.get()
        qual = state_pivot["qual"]
        quant = state_pivot["quant"]
 
        if len(qual) < 2:
            messagebox.showerror(
                "Ошибка",
                "У выбранной таблицы недостаточно качественных атрибутов для сводной таблицы",
                parent=STATE["root"],
            )
            return
        ri = row_combo.current()
        ci = col_combo.current()
        if ri < 0 or ci < 0:
            messagebox.showerror("Ошибка", "Выберите атрибуты строк и столбцов", parent=STATE["root"])
            return
        if ri == ci:
            messagebox.showerror(
                "Ошибка",
                "Атрибуты строк и столбцов должны различаться.",
                parent=STATE["root"],
            )
            return
 
        row_key, row_label = qual[ri]
        col_key, col_label = qual[ci]
        agg_label = agg_combo.get()
 
        value_key = None
        value_label = None
        if agg_label != "Количество":
            vi = val_combo.current()
            if vi < 0:
                messagebox.showerror(
                    "Ошибка",
                    f"Для функции «{agg_label}» нужно выбрать количественный атрибут.",
                    parent=STATE["root"],
                )
                return
            value_key, value_label = quant[vi]
 
        try:
            df = _get_enriched_for_report(table)
            pivot = af.build_pivot_report(df, row_key, col_key, value_key, agg_label)
        except (KeyError, ValueError, FileNotFoundError, OSError) as exc:
            messagebox.showerror("Ошибка построения отчёта", str(exc), parent=STATE["root"])
            return
        
        pivot.index.name = row_label
        pivot.columns.name = col_label
        title = f"Сводная таблица: «{row_label}» × «{col_label}»"
        extra = [f"Источник: {af.get_schema(table)['title']}",
                f"Функция: {agg_label}"]
        if value_label:
            extra.append(f"Значения: {value_label}")
        else:
            extra.append("Значения: подсчёт записей")
        extra.append(f"Размер: {pivot.shape[0]} × {pivot.shape[1]}")
        content = af.format_report_text(title, pivot, extra)
        _set_text(result_text, content)
        last_report["content"] = content
        last_report["table"] = table
        set_status(f"Сводная таблица построена: {pivot.shape[0]}X{pivot.shape[1]}")

    def save():
        if not last_report["content"]:
            messagebox.showinfo("Сохранение", "Сначала постройте отчёт",
                                parent=STATE["root"])
            return
        _save_text_report(f"pivot_{last_report['table']}", last_report["content"])

    tk.Button(btn_frame, text="Построить", width=14, command=generate).pack(side="left", padx=2)
    tk.Button(btn_frame, text="Сохранить в файл", width=18, command=save).pack(side="left", padx=2)
    tk.Button(btn_frame, text="На главную", width=14, command=show_welcome).pack(side="right", padx=2)
 
    table_var.trace_add("write", lambda *a: rebuild_combos())
    rebuild_combos()
    set_status("Отчёт «Сводная таблица»: выберите параметры и нажмите «Построить»")

CHART_CONFIG = {
    "bar": {
        "title": "Столбчатая диаграмма",
        "pickers": [("cat", "Категория (ось X):", "qual"),
                    ("group", "Группировка (цвет):", "qual")],
        "builder": "build_clustered_bar_figure",
        "args": ("cat", "group"),
    },
    "hist": {
        "title": "Гистограмма",
        "pickers": [("quant", "Количественный атрибут:", "quant"),
                    ("cat", "Категория (цвет):", "qual")],
        "builder": "build_histogram_figure",
        "args": ("quant", "cat"),
    },
    "box": {
        "title": "Ящик с усами",
        "pickers": [("quant", "Количественный атрибут:", "quant"),
                    ("cat", "Категория (ось X):", "qual")],
        "builder": "build_boxplot_figure",
        "args": ("quant", "cat"),
    },
    "scatter": {
        "title": "Точечная диаграмма",
        "pickers": [("x", "Ось X (количественный):", "quant"),
                    ("y", "Ось Y (количественный):", "quant"),
                    ("cat", "Категория (цвет):", "qual")],
        "builder": "build_scatter_figure",
        "args": ("x", "y", "cat"),
    },
}


def show_chart_report(chart_kind):
    """Экран графического отчёта. Один обработчик для всех 4 типов диаграмм"""
    if not confirm_discard_changes():
        return
    clear_content()
    frame = STATE["content_frame"]
    family = get_font_family()
    cfg = CHART_CONFIG[chart_kind]

    tk.Label(frame, text=cfg["title"], font=(family, 16, "bold")).pack(
        anchor="w", pady=(0, 8))

    table_var = tk.StringVar(value="wines_quality")
    _build_table_picker(frame, table_var, family)

    params = tk.Frame(frame)
    params.pack(fill="x", pady=(0, 8))

    combos = {}
    options_state = {}
    for i, (role, label, _kind) in enumerate(cfg["pickers"]):
        tk.Label(params, text=label, font=(family, 11), anchor="w").grid(
            row=i, column=0, sticky="w", padx=4, pady=4)
        combo = ttk.Combobox(params, state="readonly", font=(family, 11), width=32)
        combo.grid(row=i, column=1, sticky="w", padx=4, pady=4)
        combos[role] = combo

    btn_frame = tk.Frame(frame)
    btn_frame.pack(side="bottom", fill="x", pady=(8, 0))

    chart_frame = tk.Frame(frame, relief="groove", borderwidth=1)
    chart_frame.pack(fill="both", expand=True, pady=(4, 0))

    current = {"canvas": None, "fig": None, "table": None}

    def rebuild_options():
        table = table_var.get()
        qual = af.get_qualitative_attrs(table)
        quant = af.get_quantitative_attrs(table)
        options_state["qual"] = qual
        options_state["quant"] = quant
        for idx, (role, _label, kind) in enumerate(cfg["pickers"]):
            items = qual if kind == "qual" else quant
            combos[role]["values"] = [lbl for _, lbl in items]
            if items:
                default = min(idx, len(items) - 1)
                combos[role].current(default)

    def _selected_key(role):
        kind = dict((r, k) for r, _l, k in cfg["pickers"])[role]
        items = options_state["qual"] if kind == "qual" else options_state["quant"]
        i = combos[role].current()
        if i < 0:
            return None
        return items[i][0]

    def _clear_canvas():
        if current["canvas"] is not None:
            current["canvas"].get_tk_widget().destroy()
            current["canvas"] = None
        if current["fig"] is not None:
            current["fig"].clf()
            current["fig"] = None

    def generate():
        table = table_var.get()
        keys = [_selected_key(role) for role in cfg["args"]]
        if any(k is None for k in keys):
            messagebox.showerror("Ошибка", "Выберите все атрибуты",
                                 parent=STATE["root"])
            return
        builder = getattr(af, cfg["builder"])
        try:
            df = _get_enriched_for_report(table)
            fig = builder(df, *keys, table_name=table)
        except (KeyError, ValueError, FileNotFoundError, OSError) as exc:
            messagebox.showerror("Ошибка построения диаграммы", str(exc),
                                 parent=STATE["root"])
            return
        _clear_canvas()
        canvas = FigureCanvasTkAgg(fig, master=chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
        current["canvas"] = canvas
        current["fig"] = fig
        current["table"] = table
        set_status(f"Диаграмма построена: {cfg['title']}")

    def save():
        if current["fig"] is None:
            messagebox.showinfo("Сохранение", "Сначала постройте диаграмму",
                                parent=STATE["root"])
            return
        try:
            path = af.save_figure(_get_graphics_dir(),
                                  f"{chart_kind}_{current['table']}",
                                  current["fig"])
        except OSError as exc:
            messagebox.showerror("Ошибка сохранения", str(exc),
                                 parent=STATE["root"])
            return
        messagebox.showinfo("Экспорт", f"Диаграмма сохранена:\n{path}",
                            parent=STATE["root"])

    tk.Button(btn_frame, text="Построить", width=14,
              command=generate).pack(side="left", padx=2)
    tk.Button(btn_frame, text="Экспорт в файл", width=18,
              command=save).pack(side="left", padx=2)
    tk.Button(btn_frame, text="На главную", width=14,
              command=show_welcome).pack(side="right", padx=2)

    table_var.trace_add("write", lambda *a: rebuild_options())
    rebuild_options()
    set_status(f"{cfg['title']}: выберите параметры и нажмите «Построить»")


if __name__ == "__main__":
    main()