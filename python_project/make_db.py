import os
import sys

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "Library"))
import lib_functions as lf

RAW_DIR = "Data/raw"
OUT_DIR = "Data"

PATH_RED = os.path.join(RAW_DIR, "winequality-red.csv")
PATH_WHITE = os.path.join(RAW_DIR, "winequality-white.csv")
PATH_CULTIVAR = os.path.join(RAW_DIR, "wine.data")
QUALITY_COLUMN_RENAME = {
    "fixed acidity":"fixed_acidity",
    "volatile acidity":"volatile_acidity",
    "citric acid":"citric_acid",
    "residual sugar":"residual_sugar",
    "chlorides":"chlorides",
    "free sulfur dioxide":"free_sulfur_dioxide",
    "total sulfur dioxide":"total_sulfur_dioxide",
    "density":"density",
    "pH":"pH",
    "sulphates":"sulphates",
    "alcohol":"alcohol",
    "quality":"quality_score",
}

CULTIVAR_COLUMN_NAMES = [
    "cultivar_id",
    "alcohol",
    "malic_acid",
    "ash",
    "alcalinity_of_ash",
    "magnesium",
    "total_phenols",
    "flavanoids",
    "nonflavanoid_phenols",
    "proanthocyanins",
    "color_intensity",
    "hue",
    "od280_od315",
    "proline",
]

def build_wine_types():
    """Создаёт справочник wine_types (типы вин для датасета 186)."""
    return pd.DataFrame({
        "wine_type_id":   [1, 2],
        "wine_type_name": ["Красное", "Белое"],
    })

def build_quality_levels():
    """Создаёт справочник quality_levels (уровни качества).

    Низкое: 3-4, Среднее: 5-6, Высокое: 7-9.
    """
    return pd.DataFrame({
        "quality_id":        [1, 2, 3],
        "quality_label":     ["Низкое", "Среднее", "Высокое"],
        "quality_score_min": [3, 5, 7],
        "quality_score_max": [4, 6, 9],
    })


def build_cultivars():
    """Создаёт справочник cultivars (3 итальянских сорта для датасета 109)."""
    return pd.DataFrame({
        "cultivar_id":   [1, 2, 3],
        "cultivar_name": ["Бароло", "Гриньолино", "Барбера"],
    })

def map_quality_to_id(score):
    """Сопоставить числовую оценку качества с идентификатором уровня (1-3)."""
    if score <= 4:
        return 1
    if score <= 6:
        return 2
    return 3


def build_wines_quality():
    red = lf.read_csv(PATH_RED, sep=";")
    white = lf.read_csv(PATH_WHITE, sep=";")

    red["wine_type_id"] = 1
    white["wine_type_id"] = 2

    df = pd.concat([red, white], ignore_index=True)
    df = df.rename(columns=QUALITY_COLUMN_RENAME)

    df["quality_id"] = df["quality_score"].apply(map_quality_to_id)
    df.insert(0, "wine_id", range(1, len(df) + 1))

    column_order = [
        "wine_id", "wine_type_id", "quality_id",
        "fixed_acidity", "volatile_acidity", "citric_acid",
        "residual_sugar", "chlorides",
        "free_sulfur_dioxide", "total_sulfur_dioxide",
        "density", "pH", "sulphates", "alcohol",
        "quality_score",
    ]
    return df[column_order]


def build_wines_cultivar():
    df = pd.read_csv(PATH_CULTIVAR, header=None, names=CULTIVAR_COLUMN_NAMES)
    df.insert(0, "wine_id", range(1, len(df) + 1))
    return df

def main():
    missing = [p for p in (PATH_RED, PATH_WHITE, PATH_CULTIVAR)
               if not os.path.isfile(p)]
    if missing:
        print("ОШИБКА: не найдены исходные файлы:")
        for path in missing:
            print(f"  {path}")
        print(f"\nПоместите CSV-файлы UCI в каталог {RAW_DIR}/")
        sys.exit(1)

    lf.ensure_directory(OUT_DIR)

    tables = {
        "wine_types":build_wine_types(),
        "quality_levels":build_quality_levels(),
        "cultivars":build_cultivars(),
        "wines_quality":build_wines_quality(),
        "wines_cultivar":build_wines_cultivar(),
    }

    print("Создание таблиц в", OUT_DIR + "/", "\n")
    for name, df in tables.items():
        path = os.path.join(OUT_DIR, f"{name}.pkl")
        lf.write_binary(path, df)
        print(f"  {name:18s} -> {path:40s}  "
              f"{len(df):>4} строк, {len(df.columns):>2} столбцов")

    print("\nГотово.")


if __name__ == "__main__":
    main()