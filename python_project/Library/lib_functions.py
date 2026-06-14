"""Универсальные вспомогательные функции
Содержит переиспользуемые функции, не зависящие от предметной области:
работа с конфигурацией (.ini), бинарное чтение/запись (pickle), чтение/запись
CSV и базовые операции над таблицами pandas (фильтрация, проекция, соединение)
Автор: Христочевская Ксения Андреевна
"""

import os
import pickle
import configparser

import pandas as pd


def ensure_directory(path):
    """Создаёт каталог по пути, если он ещё не существует

    Параметры:
        path: путь к каталогу (пустая строка игнорируется)
    """
    if path and not os.path.isdir(path):
        os.makedirs(path, exist_ok=True)


def load_config(path):
    """Загружает конфигурацию из .ini-файла
    Параметры:
        path: путь к файлу настроек
    Возвращает:
        Объект configparser.ConfigParser (пустой, если файла нет)
    """
    config = configparser.ConfigParser()
    if os.path.isfile(path):
        config.read(path, encoding="utf-8")
    return config


def save_config(path, config):
    """Сохраняет конфигурацию в .ini-файл
    Параметры:
        path: путь к файлу настроек
        config: объект configparser.ConfigParser
    """
    ensure_directory(os.path.dirname(path))
    with open(path, "w", encoding="utf-8") as fh:
        config.write(fh)


def get_setting(config, section, key, default=None):
    """Читает значение настройки
    Параметры:
        config: объект configparser.ConfigParser
        section: имя секции
        key: имя параметра
        default: значение по умолчанию, если параметр отсутствует
    Возвращает:
        Строковое значение настройки либо значение по умолчанию
    """
    if config.has_option(section, key):
        return config.get(section, key)
    return default


def set_setting(config, section, key, value):
    """Записывает значение настройки, создаёт секцию при необходимости
    Параметры:
        config: объект configparser.ConfigParser
        section: имя секции (например, "appearance")
        key: имя параметра
        value: значение (приводится к строке)
    """
    if not config.has_section(section):
        config.add_section(section)
    config.set(section, key, str(value))


def write_binary(path, obj):
    """Сохраняет объект в бинарный файл
    Параметры:
        path: путь к файлу
        obj: сохраняемый объект (например, DataFrame)
    """
    ensure_directory(os.path.dirname(path))
    with open(path, "wb") as fh:
        pickle.dump(obj, fh)


def read_binary(path):
    """Читает объект из бинарного файла pickle
    Параметры:
        path: путь к файлу
    Возвращает:
        Десериализованный объект
    Исключения:
        FileNotFoundError: если файл не найден
    """
    if not os.path.isfile(path):
        raise FileNotFoundError("Файл не найден")
    with open(path, "rb") as fh:
        return pickle.load(fh)


def write_csv(path, df, sep=","):
    """Записывает DataFrame в CSV-файл
    Параметры:
        path: путь к файлу
        df: объект pandas.DataFrame
        sep: разделитель столбцов
    """
    ensure_directory(os.path.dirname(path))
    df.to_csv(path, sep=sep, index=False, encoding="utf-8")


def read_csv(path, sep=","):
    """Читает CSV-файл
    Параметры:
        path: путь к файлу
        sep: разделитель столбцов
    Возвращает:
        Объект pandas.DataFrame
    Исключения:
        FileNotFoundError: если файл не найден
    """
    if not os.path.isfile(path):
        raise FileNotFoundError("Файл не найден")
    return pd.read_csv(path, sep=sep)


def filter_table(df, column, value):
    """Фильтрует строки таблицы по точному значению в столбце
    Параметры:
        df: исходный DataFrame
        column: имя столбца
        value: искомое значение
    Возвращает:
        Новый DataFrame с отфильтрованными строками
    Исключения:
        KeyError: если столбец не найден
    """
    if column not in df.columns:
        raise KeyError(f"Столбец {column} не найден")
    return df[df[column] == value].reset_index(drop=True)


def filter_table_range(df, column, min_value=None, max_value=None):
    """Фильтрует строки по диапазону значений в столбце
    Параметры:
        df: исходный DataFrame
        column: имя столбца
        min_value: нижняя граница (включительно) или None
        max_value: верхняя граница (включительно) или None
    Возвращает:
        Новый DataFrame с отфильтрованными строками
    Исключения:
        KeyError: если столбец не найден
    """
    if column not in df.columns:
        raise KeyError(f"Столбец {column} не найден")
    result = df
    if min_value is not None:
        result = result[result[column] >= min_value]
    if max_value is not None:
        result = result[result[column] <= max_value]
    return result.reset_index(drop=True)


def project_columns(df, columns):
    """Оставляет в таблице только указанные столбцы

    Параметры:
        df: исходный DataFrame
        columns: список имён столбцов
    Возвращает:
        Новый DataFrame с выбранными столбцами
    Исключения:
        KeyError: если какие-то столбцы не найдены
    """
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise KeyError("Столбцы не найдены: " + ", ".join(missing))
    return df[list(columns)].copy()


def join_tables(left, right, on, how="left"):
    """Соединяет две таблицы по общему столбцу
    Параметры:
        left: левая таблица DataFrame.
        right: правая таблица DataFrame.
        on: имя столбца для соединения.
        how: тип соединения ("left", "inner" и т.д.).
    Возвращает:
        Результат соединения DataFrame.
    """
    return pd.merge(left, right, on=on, how=how)


def display_table(df, max_rows=None):
    """Преобразовает таблицу в текстовое представление
    Параметры:
        df: объект DataFrame.
        max_rows: ограничение на число выводимых строк или None.
    Возвращает:
        Строку с табличным представлением данных.
    """
    if max_rows is not None:
        df = df.head(max_rows)
    return df.to_string(index=False)
