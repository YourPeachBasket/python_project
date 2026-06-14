'''
Содержит схемы таблиц и справочников, операции CRUD, проверку
целостности данных, построение текстовых и графических отчётов

Автор: Христочевская Ксения Андреевна
'''

import os
import sys

import pandas as pd

import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure

_BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_BASE, "Library"))
import lib_functions as lf

DATA_DIR = "Data"

TABLE_FILES = {
    "wine_types":"wine_types.pkl",
    "quality_levels":"quality_levels.pkl",
    "cultivars":"cultivars.pkl",
    "wines_quality":"wines_quality.pkl",
    "wines_cultivar":"wines_cultivar.pkl"
}
REFERENCE_TABLES = {"wine_types", "quality_levels", "cultivars"}

PRIMARY_KEYS = {
    "wine_types":"wine_type_id",
    "quality_levels":"quality_id",
    "cultivars":"cultivar_id",
    "wines_quality":"wine_id",
    "wines_cultivar":"wine_id"
}
FOREIGN_KEYS = {
    "wines_quality":[
        ("wine_type_id", "wine_types"),
        ("quality_id", "quality_levels")
    ],
    "wines_cultivar":[
        ("cultivar_id", "cultivars")
    ]
}

'''Загружает таблицу из файла по её имени'''
def get_table(name, data_dir=None):
    if name not in TABLE_FILES:
        raise ValueError(f"Неизвестная таблица {name}")
    directory = data_dir if data_dir is not None else DATA_DIR
    return lf.read_binary(os.path.join(directory, TABLE_FILES[name]))

def get_reference(name, data_dir=None):
    '''Загружает справочник по имени + проверка на существование самого справочника'''
    if name not in REFERENCE_TABLES:
        raise ValueError(f"{name} не является справочником")
    return get_table(name, data_dir)

def save_table(name, df, data_dir=None):
    '''Сохраняет таблицу в файл по её имени'''
    if name not in TABLE_FILES:
        raise ValueError(f"Неизвестная таблица {name}")
    directory = data_dir if data_dir is not None else DATA_DIR
    lf.write_binary(os.path.join(directory, TABLE_FILES[name]), df)

def next_id(df, id_column):
    '''Возвращает следующий свободный идентификатор'''
    if df.empty:
        return 1
    return int(df[id_column].max())+1

def add_record(df, values, id_column=None):
    '''Добавляет запись в таблицу'''
    unknown = [c for c in values if c not in df.columns]
    if unknown:
        raise KeyError("Неизвестные столбцы: " + ", ".join(unknown))
    new_row = dict(values)
    if id_column is not None and id_column not in new_row:
        new_row[id_column] = next_id(df, id_column)

    return pd.concat(
        [df, pd.DataFrame([new_row])],
        ignore_index=True
    )

def delete_record(df, index):
    '''Удаляет запись по её порядковому номеру и обновляет индекс'''
    if index < 0 or index >= len(df):
        raise IndexError(f"{index} вне диапазона")
    return df.drop(df.index[index]).reset_index(drop=True)

def modify_record(df, index, values):
    '''Изменяет содержание столбцов в выбранной записи'''
    if index<0 or index>=len(df):
        raise IndexError(f"{index} вне диапазона")
    unknown = [c for c in values if c not in df.columns]
    if unknown:
        raise KeyError("Неизвестные столбцы: " + ", ".join(unknown))
    result = df.copy()
    real_index = result.index[index]
    for column, value in values.items():
        result.at[real_index, column]=value
    return result

def validate_foreign_keys(table_name, values, data_dir=None):
    '''Проверяет, что внешние ключи записи существуют в справочниках'''
    if table_name not in FOREIGN_KEYS:
        return
    for fk_column, ref_name in FOREIGN_KEYS[table_name]:
        if fk_column not in values:
            continue
        ref_df = get_reference(ref_name, data_dir)
        ref_pk = PRIMARY_KEYS[ref_name]
        if values[fk_column] not in ref_df[ref_pk].values:
            raise ValueError(f"{fk_column}={values[fk_column]} не найдено в {ref_name}")


REFERENCE_SCHEMAS = {
    "wine_types" : {
        "title" : "Типы вин",
        "pk" : "wine_type_id",
        "columns" : [
            {"key" : "wine_type_id", "label" : "ID", "type" : "int", "editable" : False, "required" : True},
            {"key" : "wine_type_name", "label" : "Название", "type" : "str", "editable" : True, "required" : True}
        ]
    },
    "quality_levels" : {
        "title" : "Уровни качества",
        "pk" : "quality_id",
        "columns" : [
            {"key" : "quality_id", "label" : "ID", "type" : "int", "editable" : False, "required" : True},
            {"key" : "quality_label", "label" : "Уровень", "type" : "str", "editable" : True, "required" : True},
            {"key" : "quality_score_min", "label" : "Минимальный балл", "type" : "int", "editable" : True, "required" : True},
            {"key" : "quality_score_max", "label" : "Максимальный балл", "type" : "int", "editable" : True, "required" : True}
        ]
    },
    "cultivars" : {
        "title" : "Сорта винограда",
        "pk" : "cultivar_id",
        "columns" : [
            {"key" : "cultivar_id", "label" : "ID", "type" : "int", "editable" : False, "required" : True},
            {"key" : "cultivar_name", "label" : "Название сорта", "type" : "str", "editable" : True, "required" : True}
        ]
    }
}

REFERENCE_USAGES = {
    "wine_types" : [("wines_quality", "wine_type_id")],
    "quality_levels" : [("wines_quality", "quality_id")],
    "cultivars" : [("wines_cultivar", "cultivar_id")]
}

def coerce_value(value, type_name):
    '''Приводит строковое значение к нужному типу'''
    text = "" if value is None else str(value).strip()
    if type_name == "int":
        if text == "":
            raise ValueError("Не целое число")
        try:
            return int(text)
        except ValueError as exc:
            raise ValueError(f"{text} не целое число") from exc
    if type_name == "float":
        if text == "":
            raise ValueError("Не число")
        try:
            return float(text.replace(",", "."))
        except ValueError as exc:
            raise ValueError(f"{text} не число") from exc
    return text

def validate_reference_record(name, values):
    '''Проверяет корректность записи справочника перед сохранением'''
    if name not in REFERENCE_SCHEMAS:
        raise ValueError(f"{name} не справочник")
    schema = REFERENCE_SCHEMAS[name]

    for col in schema["columns"]:
        key = col["key"]
        if col.get("required") and (key not in values or values[key] in (None, "")):
            raise ValueError(f"{col['label']} нужно заполнить")
    if name == "quality_levels":
        vmin = values.get("quality_score_min")
        vmax = values.get("quality_score_max")
        if vmin is not None and vmax is not None and vmin>vmax:
            raise ValueError("Минимальный балл не должен быть больше максимального")
        if vmin is not None and (vmin<0 or vmin>10):
            raise ValueError("Минимальный балл должен быть в диапазоне [0:10]")
        if vmax is not None and (vmax<0 or vmax>10):
            raise ValueError("Максимальный балл должен быть в диапазоне [0:10]")

def is_reference_in_use(ref_name, id_value, data_dir=None):
    '''Проверяет, используется ли запись справочника в основных таблицах'''
    usages = REFERENCE_USAGES.get(ref_name, [])
    for table_name, fk_column in usages:
        try:
            df = get_table(table_name, data_dir)
        except FileNotFoundError:
            continue
        if fk_column in df.columns and (df[fk_column] == id_value).any():
            return True
    return False

def load_reference_from_file(name, path):
    '''Загружает справочник из произвольного файла с проверкой'''
    if name not in REFERENCE_SCHEMAS:
        raise ValueError(f"{name} не справочник")
    return load_table_from_file(name, path)

MAIN_TABLE_SCHEMAS = {
    "wines_quality":{
        "title":"Качество вин",
        "pk":"wine_id",
        "columns":[
            {"key":"wine_id", "label":"ID", "type":"int", "editable":False, "required":True},
            {"key":"wine_type_id", "label":"Тип вина", "type":"int", "editable":True, "required":True, "fk":"wine_types"},
            {"key":"quality_id", "label":"Категория качества", "type":"int", "editable":True, "required":True, "fk":"quality_levels"},
            {"key":"fixed_acidity", "label":"Фиксированная кислотность", "type":"float", "editable":True, "required":True, "min":0},
            {"key":"volatile_acidity", "label":"Летучая кислотность", "type":"float", "editable":True, "required":True, "min":0},
            {"key":"citric_acid", "label":"Лимонная кислота", "type":"float", "editable":True, "required":True, "min":0},
            {"key":"residual_sugar", "label":"Остаточный сахар", "type":"float", "editable":True, "required":True, "min":0},
            {"key":"chlorides", "label":"Хлориды", "type":"float", "editable":True, "required":True, "min":0},
            {"key":"free_sulfur_dioxide", "label":"Свободный SO2", "type":"float", "editable":True, "required":True, "min":0},
            {"key":"total_sulfur_dioxide", "label":"Общий SO2", "type":"float", "editable":True, "required":True, "min":0},
            {"key":"density", "label":"Плотность", "type":"float", "editable":True, "required":True, "min":0},
            {"key":"pH", "label":"pH", "type":"float", "editable":True, "required":True, "min":0, "max":14},
            {"key":"sulphates", "label":"Сульфаты", "type":"float", "editable":True, "required":True, "min":0},
            {"key":"alcohol", "label":"Алкоголь, %", "type":"float", "editable":True, "required":True, "min":0},
            {"key":"quality_score", "label":"Оценка: 0-10", "type":"int", "editable":True, "required":True, "min":0, "max":10}
        ]
    },
    "wines_cultivar":{
        "title": "Сорта вин",
        "pk": "wine_id",
        "columns": [
            {"key":"wine_id", "label":"ID", "type":"int", "editable":False, "required":True},
            {"key":"cultivar_id", "label":"Сорт винограда", "type":"int", "editable":True, "required":True, "fk":"cultivars"},
            {"key":"alcohol", "label":"Алкоголь, %", "type":"float", "editable":True, "required":True, "min":0},
            {"key":"malic_acid", "label":"Яблочная кислота", "type":"float", "editable":True, "required":True, "min":0},
            {"key":"ash", "label":"Зола", "type":"float", "editable":True, "required":True, "min":0},
            {"key":"alcalinity_of_ash", "label":"Щёлочность золы", "type":"float", "editable":True, "required":True, "min":0},
            {"key":"magnesium", "label":"Магний", "type":"float", "editable":True, "required":True, "min":0},
            {"key":"total_phenols", "label":"Всего фенолов", "type":"float", "editable":True, "required":True, "min":0},
            {"key":"flavanoids", "label":"Флаваноиды", "type":"float", "editable":True, "required":True, "min":0},
            {"key":"nonflavanoid_phenols", "label":"Нефлаваноидные фенолы", "type":"float", "editable":True, "required":True, "min":0},
            {"key":"proanthocyanins", "label":"Проантоцианины", "type":"float", "editable":True, "required":True, "min":0},
            {"key":"color_intensity", "label":"Интенсивность цвета", "type":"float", "editable":True, "required":True, "min":0},
            {"key":"hue", "label":"Оттенок", "type":"float", "editable":True, "required":True, "min":0},
            {"key":"od280_od315", "label":"OD280/OD315", "type":"float", "editable":True, "required":True, "min":0},
            {"key":"proline", "label":"Пролин", "type":"float", "editable":True, "required":True, "min":0},
        ]
    }
}

TABLE_SCHEMAS = {**REFERENCE_SCHEMAS, **MAIN_TABLE_SCHEMAS}

def get_schema(name):
    '''Возвращает описание схемы таблицы по её имени'''
    if name not in TABLE_SCHEMAS:
        raise ValueError(f"Нет схемы для таблицы {name}")
    return TABLE_SCHEMAS[name]

def get_label_column(ref_name):
    '''Возвращает имя текстового столбца-подписи справочника'''
    schema = REFERENCE_SCHEMAS[ref_name]
    pk = schema["pk"]
    for col in schema["columns"]:
        if col["key"] != pk and col.get("type") == "str":
            return col["key"]
    return pk

def validate_record(name, values, data_dir=None, references=None):
    '''Проверяет запись таблицы: обязательные поля, диапазоны, внешние ключи'''
    if name in REFERENCE_SCHEMAS:
        validate_reference_record(name, values)
        return

    if name not in MAIN_TABLE_SCHEMAS:
        raise ValueError(f"Неизвестная таблица {name}")

    schema = MAIN_TABLE_SCHEMAS[name]

    for col in schema["columns"]:
        key = col["key"]
        if col.get("required") and (key not in values or values[key] in (None, "")):
            raise ValueError(f"{col['label']} обязательно к заполнению")

    for col in schema["columns"]:
        key = col["key"]
        if key not in values:
            continue
        val = values[key]
        if not isinstance(val, (int, float)):
            continue
        val = values[key]
        if "min" in col and val<col["min"]:
            raise ValueError(f"{col['label']}: значение {val} меньше {col['min']}")
        if "max" in col and val > col["max"]:
            raise ValueError(f"«{col['label']}»: значение {val} больше {col['max']}")

    for col in schema["columns"]:
        if "fk" not in col or col["key"] not in values:
            continue
        ref_name = col["fk"]
        ref_pk = PRIMARY_KEYS[ref_name]
        if references is not None and ref_name in references:
            ref_df = references[ref_name]
        else:
            ref_df = get_reference(ref_name, data_dir)
        if values[col["key"]] not in ref_df[ref_pk].values:
            raise ValueError(f"{col['label']}: значение {values[col['key']]} не найдено в {REFERENCE_SCHEMAS[ref_name]['title']}")

def check_unique_pks(df, pk):
    '''Проверяет отсутствие дубликатов в столбце первичного ключа'''
    if pk not in df.columns:
        raise ValueError(f"Столбец {pk} отсутствует")
    duplicates = df[pk][df[pk].duplicated()]
    if not duplicates.empty:
        first = ", ".join(str(v) for v in duplicates.head(5).tolist())
        raise ValueError(f"Найдены дубликаты {pk}: {first}")

def load_table_from_file(name, path):
    '''Загружает таблицу из файла с проверкой набора столбцов и ключа'''
    schema = get_schema(name)
    expected = [c["key"] for c in schema["columns"]]
    obj = lf.read_binary(path)
    if not isinstance(obj, pd.DataFrame):
        raise ValueError("Файл не содержит таблицу pandas")
    missing = [c for c in expected if c not in obj.columns]
    if missing:
        raise ValueError("Отсутствуют столбцы: " + ", ".join(missing))
    df = obj[expected].copy()
    check_unique_pks(df, schema["pk"])
    return df

REPORT_ATTRIBUTES = {
    "wines_quality":{
        "qualitative":[
            ("wine_type_name", "Тип вина"),
            ("quality_label", "Категория качества"),
        ],
        "quantitative":[
            ("fixed_acidity", "Фиксированная кислотность"),
            ("volatile_acidity", "Летучая кислотность"),
            ("citric_acid", "Лимонная кислота"),
            ("residual_sugar", "Остаточный сахар"),
            ("chlorides", "Хлориды"),
            ("free_sulfur_dioxide", "Свободный SO2"),
            ("total_sulfur_dioxide", "Общий SO2"),
            ("density", "Плотность"),
            ("pH", "pH"),
            ("sulphates", "Сульфаты"),
            ("alcohol", "Алкоголь, %"),
            ("quality_score", "Оценка качества")
        ]
    },
    "wines_cultivar":{
        "qualitative":[
            ("cultivar_name", "Сорт винограда")
        ],
        "quantitative":[
            ("alcohol", "Алкоголь, %"),
            ("malic_acid", "Яблочная кислота"),
            ("ash", "Зола"),
            ("alcalinity_of_ash", "Щёлочность золы"),
            ("magnesium", "Магний"),
            ("total_phenols", "Всего фенолов"),
            ("flavanoids", "Флаваноиды"),
            ("nonflavanoid_phenols", "Нефлаваноидные фенолы"),
            ("proanthocyanins", "Проантоцианины"),
            ("color_intensity", "Интенсивность цвета"),
            ("hue", "Оттенок"),
            ("od280_od315", "OD280/OD315"),
            ("proline", "Пролин")
        ]
    }
}

AGGREGATION_FUNCTIONS = {
    "Количество":"count",
    "Сумма":"sum",
    "Среднее":"mean",
    "Медиана":"median",
    "Минимум":"min",
    "Максимум":"max",
    "Стандартное отклонение":"std",
    "Дисперсия":"var"
}

def get_enriched_table(name, references=None, data_dir=None):
    '''Возвращает основную таблицу, дополненную подписями из справочников'''
    if name not in MAIN_TABLE_SCHEMAS:
        raise ValueError(f"{name} не является основной таблицей")
    result = get_table(name, data_dir).copy()
    for fk_column, ref_name in FOREIGN_KEYS.get(name, []):
        if references is not None and ref_name in references:
            ref_df = references[ref_name]
        else:
            ref_df = get_reference(ref_name, data_dir)
        ref_pk = PRIMARY_KEYS[ref_name]
        keep_cols = [ref_pk]
        for col in REFERENCE_SCHEMAS[ref_name]["columns"]:
            if col["key"] != ref_pk and col.get("type") == "str":
                keep_cols.append(col["key"])
        result = result.merge(ref_df[keep_cols], on=fk_column, how="left")
    return result

def get_qualitative_attrs(name):
    '''Возвращает список качественных атрибутов таблицы для отчётов'''
    return list(REPORT_ATTRIBUTES.get(name, {}).get("qualitative", []))

def get_quantitative_attrs(name):
    '''Возвращает список количественных атрибутов таблицы для отчётов'''
    return list(REPORT_ATTRIBUTES.get(name, {}).get("quantitative", []))

def build_projection_report(df, columns, filters=None):
    '''Строит отчёт-выборку: выбранные столбцы с применением фильтров'''
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise KeyError("Столбцы не найдены: " + ", ".join(missing))

    result = df
    for cond in (filters or []):
        col = cond["column"]
        op = cond["op"]
        val = cond["value"]
        if col not in result.columns:
            raise KeyError(f"Столбец фильтра не найден: {col}")
        series = result[col]
        if op == "==":
            mask = series == val
        elif op == "!=":
            mask = series != val
        elif op == "<":
            mask = series < val
        elif op == "<=":
            mask = series <= val
        elif op == ">":
            mask = series > val
        elif op == ">=":
            mask = series >= val
        elif op == "in":
            if not isinstance(val, (list, tuple, set)):
                raise ValueError("Значение должно быть списком")
            mask = series.isin(list(val))
        elif op == "contains":
            mask = series.astype(str).str.contains(str(val), case=False, na=False)
        else:
            raise ValueError(f"Неизвестный оператор: {op}")
        result = result[mask]

    return result[list(columns)].reset_index(drop=True)

def build_qualitative_stats(df, column):
    '''Строит частотную таблицу (значение, количество, доля)'''
    if column not in df.columns:
        raise KeyError(f"Столбец не найден: {column}")
    series = df[column].dropna()
    counts = series.value_counts()
    total = int(counts.sum())
    if total == 0:
        return pd.DataFrame(columns=["Значение", "Количество", "Доля, %"])
    result = pd.DataFrame({
        "Значение": counts.index,
        "Количество": counts.values,
        "Доля, %": (counts.values/total*100).round(2)
    })
    return result.reset_index(drop=True)

def build_quantitative_stats(df, columns):
    '''Вычисляет статистику (мин, макс, среднее, ст. откл., дисперсия)'''
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise KeyError("Столбцы не найдены: " + ", ".join(missing))
    if not columns:
        return pd.DataFrame()
    subset = df[list(columns)].apply(pd.to_numeric, errors="coerce")
    described = subset.describe().loc[["min", "max", "mean", "std"]]
    variance = subset.var().to_frame().T
    variance.index = ["var"]
    result = pd.concat([described, variance])
    russian_index = {"min":"Минимум", "max":"Максимум", "mean":"Среднее", "std":"Стандартное отклонение", "var":"Дисперсия"}
    result.index = [russian_index.get(i, i) for i in result.index]
    return result.round(4)

def build_pivot_report(df, row_attr, col_attr, value_attr, aggfunc_name):
    '''Строит сводную таблицу по двум качественным атрибутам'''
    if row_attr not in df.columns:
        raise KeyError(f"Столбец не найден: {row_attr}")
    if col_attr not in df.columns:
        raise KeyError(f"Столбец не найден: {col_attr}")

    aggfunc = AGGREGATION_FUNCTIONS.get(aggfunc_name, aggfunc_name)

    if aggfunc == "count":
        grouped = df.groupby([row_attr, col_attr], observed=True).size()
        pivot = grouped.unstack(fill_value=0)
    else:
        if not value_attr:
            raise ValueError(f"Для функции {aggfunc_name} нужен количественный атрибут")
        if value_attr not in df.columns:
            raise KeyError(f"Столбец не найден: {value_attr}")
        pivot = pd.pivot_table(df, index=row_attr, columns=col_attr, values=value_attr, aggfunc=aggfunc)
    return pivot.round(4)

def format_report_text(title, df, extra_lines=None):
    '''Формирует текстовое представление отчёта с заголовком и таблицей'''
    lines = [title, "="*len(title), ""]
    if extra_lines:
        lines.extend(extra_lines)
        lines.append("")
    if df is None or df.empty:
        lines.append("(Данные отсутствуют)")
    else:
        lines.append(df.to_string())
    return "\n".join(lines) + "\n"

def save_report_text(directory, base_name, content):
    '''Сохраняет текст отчёта в файл, не перезаписывая существующие'''
    lf.ensure_directory(directory)
    safe_base = "".join(ch if ch.isalnum() or ch in "_-." else "_" for ch in base_name)
    if not safe_base.lower().endswith(".txt"):
        safe_base += ".txt"
    path = os.path.join(directory, safe_base)
    counter = 2
    base_no_ext = safe_base[:-4]
    while os.path.isfile(path):
        path = os.path.join(directory, f"{base_no_ext}_{counter}.txt")
        counter+=1
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)
    return path


def _label_for(table_name, key):
    '''Возвращает русскую подпись атрибута по его ключу.'''
    attrs = REPORT_ATTRIBUTES.get(table_name, {})
    for _kind, items in attrs.items():
        for col_key, col_label in items:
            if col_key == key:
                return col_label
    return key


def build_clustered_bar_figure(df, cat_attr, group_attr, table_name=""):
    '''Строит сгруппированную столбчатую диаграмму (качественный × качественный).

    Высота столбца — число записей для пары категорий. Использует plt.bar().
    '''
    if cat_attr not in df.columns:
        raise KeyError(f"Столбец не найден: {cat_attr}")
    if group_attr not in df.columns:
        raise KeyError(f"Столбец не найден: {group_attr}")
    if cat_attr == group_attr:
        raise ValueError("Выберите два разных качественных атрибута")

    counts = df.groupby([cat_attr, group_attr], observed=True).size().unstack(fill_value=0)
    categories = [str(c) for c in counts.index]
    groups = list(counts.columns)
    n_cat = len(categories)
    n_grp = len(groups)
    if n_cat == 0 or n_grp == 0:
        raise ValueError("Недостаточно данных для построения диаграммы")

    positions = list(range(n_cat))
    total_width = 0.8
    bar_width = total_width / n_grp

    fig = Figure(figsize=(8, 5), dpi=100)
    ax = fig.add_subplot(111)
    for i, group in enumerate(groups):
        offsets = [p - total_width / 2 + bar_width * (i + 0.5) for p in positions]
        ax.bar(offsets, counts[group].values, width=bar_width, label=str(group))

    ax.set_xticks(positions)
    ax.set_xticklabels(categories, rotation=15, ha="right")
    ax.set_xlabel(_label_for(table_name, cat_attr))
    ax.set_ylabel("Количество записей")
    ax.set_title(f"{_label_for(table_name, cat_attr)} × {_label_for(table_name, group_attr)}")
    ax.legend(title=_label_for(table_name, group_attr))
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    fig.tight_layout()
    return fig


def build_histogram_figure(df, quant_attr, cat_attr, table_name="", bins=20):
    '''Строит категоризированную гистограмму (количественный × качественный).

    Для каждой категории — отдельная полупрозрачная гистограмма. plt.hist().
    '''
    if quant_attr not in df.columns:
        raise KeyError(f"Столбец не найден: {quant_attr}")
    if cat_attr not in df.columns:
        raise KeyError(f"Столбец не найден: {cat_attr}")

    fig = Figure(figsize=(8, 5), dpi=100)
    ax = fig.add_subplot(111)

    categories = list(pd.unique(df[cat_attr].dropna()))
    if not categories:
        raise ValueError("Недостаточно данных для построения гистограммы")

    for category in categories:
        values = pd.to_numeric(
            df.loc[df[cat_attr] == category, quant_attr], errors="coerce"
        ).dropna()
        if values.empty:
            continue
        ax.hist(values, bins=bins, alpha=0.5, label=str(category), edgecolor="white")

    ax.set_xlabel(_label_for(table_name, quant_attr))
    ax.set_ylabel("Частота")
    ax.set_title(f"Гистограмма: {_label_for(table_name, quant_attr)} по «{_label_for(table_name, cat_attr)}»")
    ax.legend(title=_label_for(table_name, cat_attr))
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    fig.tight_layout()
    return fig


def build_boxplot_figure(df, quant_attr, cat_attr, table_name=""):
    '''Строит категоризированную диаграмму «ящик с усами». plt.boxplot().'''
    if quant_attr not in df.columns:
        raise KeyError(f"Столбец не найден: {quant_attr}")
    if cat_attr not in df.columns:
        raise KeyError(f"Столбец не найден: {cat_attr}")

    categories = list(pd.unique(df[cat_attr].dropna()))
    data = []
    labels = []
    for category in categories:
        values = pd.to_numeric(
            df.loc[df[cat_attr] == category, quant_attr], errors="coerce"
        ).dropna()
        if values.empty:
            continue
        data.append(values.values)
        labels.append(str(category))
    if not data:
        raise ValueError("Недостаточно данных для построения диаграммы")

    fig = Figure(figsize=(8, 5), dpi=100)
    ax = fig.add_subplot(111)
    ax.boxplot(data, labels=labels, showmeans=True)
    ax.set_xlabel(_label_for(table_name, cat_attr))
    ax.set_ylabel(_label_for(table_name, quant_attr))
    ax.set_title(f"Ящик с усами: {_label_for(table_name, quant_attr)} по «{_label_for(table_name, cat_attr)}»")
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    fig.tight_layout()
    return fig


def build_scatter_figure(df, x_attr, y_attr, cat_attr, table_name=""):
    '''Строит категоризированную точечную диаграмму.

    Количественный * количественный, цвет точек — по качественному атрибуту.
    Использует plt.scatter().
    '''
    for attr in (x_attr, y_attr, cat_attr):
        if attr not in df.columns:
            raise KeyError(f"Столбец не найден: {attr}")
    if x_attr == y_attr:
        raise ValueError("Выберите два разных количественных атрибута для осей")

    fig = Figure(figsize=(8, 5), dpi=100)
    ax = fig.add_subplot(111)

    categories = list(pd.unique(df[cat_attr].dropna()))
    if not categories:
        raise ValueError("Недостаточно данных для построения диаграммы")

    for category in categories:
        sub = df[df[cat_attr] == category]
        xs = pd.to_numeric(sub[x_attr], errors="coerce")
        ys = pd.to_numeric(sub[y_attr], errors="coerce")
        ax.scatter(xs, ys, s=18, alpha=0.6, label=str(category))

    ax.set_xlabel(_label_for(table_name, x_attr))
    ax.set_ylabel(_label_for(table_name, y_attr))
    ax.set_title(f"{_label_for(table_name, y_attr)} от {_label_for(table_name, x_attr)}")
    ax.legend(title=_label_for(table_name, cat_attr))
    ax.grid(linestyle=":", alpha=0.5)
    fig.tight_layout()
    return fig


def save_figure(directory, base_name, fig):
    '''Сохраняет Figure в каталог как PNG, не перезаписывая существующие файлы.'''
    lf.ensure_directory(directory)
    safe_base = "".join(
        ch if ch.isalnum() or ch in "_-." else "_" for ch in base_name
    )
    if not safe_base.lower().endswith(".png"):
        safe_base += ".png"
    path = os.path.join(directory, safe_base)
    counter = 2
    base_no_ext = safe_base[:-4]
    while os.path.isfile(path):
        path = os.path.join(directory, f"{base_no_ext}_{counter}.png")
        counter += 1
    fig.savefig(path, dpi=120, bbox_inches="tight")
    return path
