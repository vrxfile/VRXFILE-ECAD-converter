#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Altium v25 -> KiCad v10 Library Converter (VRXFILE-ALTIUM-KICAD.py)
Dual-pane GUI & CLI converter for Altium Designer v24-v25 schematic symbol
libraries (.SchLib -> .kicad_sym, format 20251024) and PCB footprint libraries
(.PcbLib -> .pretty / .kicad_mod, format 20260206) with embedded Zstd 3D STEP
models and exact KiCad v10 MurmurHash3_x64_128 checksums.

Author: Rostislav Varzar
Email: vrxfile@mail.ru, vrxfile1987@gmail.com
Version: 1.0.0
"""

from __future__ import annotations

import argparse
import base64
from collections import defaultdict
from dataclasses import dataclass, field
import datetime
import math
import os
from pathlib import Path
import re
import struct
import sys
import threading
try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
    HAS_TK = True
except ImportError:
    tk = None  # type: ignore
    filedialog = None  # type: ignore
    messagebox = None  # type: ignore
    ttk = None  # type: ignore
    HAS_TK = False
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple
import uuid
import zlib

try:
    import olefile
    HAS_OLEFILE = True
except ImportError:
    olefile = None  # type: ignore
    HAS_OLEFILE = False

try:
    from compression import zstd as _stdlib_zstd  # type: ignore[import-not-found]
except ImportError:
    _stdlib_zstd = None

try:
    import zstandard as _zstandard  # type: ignore[import-not-found]
except ImportError:
    _zstandard = None


APP_VERSION = "1.0.0"
AUTHOR_NAME = "Rostislav Varzar"
AUTHOR_EMAILS = "vrxfile@mail.ru, vrxfile1987@gmail.com"

THEME_LIST: List[str] = [
    "dark",
    "light",
    "gta-miami",
    "fallout-pipboy",
    "metro-2033",
    "umbrella",
]

THEMES: Dict[str, Dict[str, str]] = {
    "dark": {
        "bg": "#000000",
        "panel_bg": "#050A14",
        "bar_bg": "#0D1A33",
        "border": "#0066CC",
        "accent": "#0088FF",
        "accent_dark": "#003D80",
        "text": "#FFFFFF",
        "text_dim": "#99CCFF",
        "on_accent": "#FFFFFF",
        "danger": "#FF2222",
        "danger_bg": "#990000",
        "danger_act": "#CC0000",
        "lang_bg": "#0052A3",
        "lang_act": "#0073E6",
        "lang_border": "#3399FF",
        "about_bg": "#157347",
        "about_act": "#198754",
        "about_border": "#28C76F",
        "graph_bg": "#C85A00",
        "graph_act": "#E66E00",
        "graph_border": "#FF9933",
        "theme_bg": "#1E293B",
        "theme_act": "#334155",
        "theme_border": "#60A5FA",
        "theme_fg": "#F8FAFC",
        "bezel_bg": "#08101E",
        "dial_bg": "#03070F",
        "lcd_bg": "#02050B",
        "warn": "#FFAA00",
        "success_text": "#28C76F",
    },
    "light": {
        "bg": "#E6ECF5",
        "panel_bg": "#F8FAFC",
        "bar_bg": "#CBD5E1",
        "border": "#3B82F6",
        "accent": "#0066CC",
        "accent_dark": "#1D4ED8",
        "text": "#0F172A",
        "text_dim": "#475569",
        "on_accent": "#FFFFFF",
        "danger": "#DC2626",
        "danger_bg": "#B91C1C",
        "danger_act": "#DC2626",
        "lang_bg": "#0369A1",
        "lang_act": "#0284C7",
        "lang_border": "#38BDF8",
        "about_bg": "#15803D",
        "about_act": "#16A34A",
        "about_border": "#4ADE80",
        "graph_bg": "#C2410C",
        "graph_act": "#EA580C",
        "graph_border": "#FB923C",
        "theme_bg": "#FFFFFF",
        "theme_act": "#E2E8F0",
        "theme_border": "#0284C7",
        "theme_fg": "#0F172A",
        "bezel_bg": "#FFFFFF",
        "dial_bg": "#F1F5F9",
        "lcd_bg": "#E2E8F0",
        "warn": "#D97706",
        "success_text": "#166534",
    },
    "gta-miami": {
        "bg": "#0B0614",
        "panel_bg": "#140B24",
        "bar_bg": "#271445",
        "border": "#E838A8",
        "accent": "#D61677",
        "accent_dark": "#6B126E",
        "text": "#FFF5FB",
        "text_dim": "#67E8F9",
        "on_accent": "#FFFFFF",
        "danger": "#FB7185",
        "danger_bg": "#9F1239",
        "danger_act": "#BE123C",
        "lang_bg": "#0E7490",
        "lang_act": "#0891B2",
        "lang_border": "#22D3EE",
        "about_bg": "#0F766E",
        "about_act": "#0D9488",
        "about_border": "#2DD4BF",
        "graph_bg": "#BE185D",
        "graph_act": "#DB2777",
        "graph_border": "#F472B6",
        "theme_bg": "#2A1244",
        "theme_act": "#3B1960",
        "theme_border": "#22D3EE",
        "theme_fg": "#FCE7F3",
        "bezel_bg": "#1B0F30",
        "dial_bg": "#0F081C",
        "lcd_bg": "#090412",
        "warn": "#FBBF24",
        "success_text": "#2DD4BF",
    },
    "fallout-pipboy": {
        "bg": "#020804",
        "panel_bg": "#051308",
        "bar_bg": "#0D2E15",
        "border": "#1EC94E",
        "accent": "#24E05A",
        "accent_dark": "#1AA343",
        "text": "#4AFF7E",
        "text_dim": "#24B852",
        "on_accent": "#031206",
        "danger": "#FF6B4A",
        "danger_bg": "#E35A3E",
        "danger_act": "#F06A4E",
        "lang_bg": "#1BC44D",
        "lang_act": "#24E05A",
        "lang_border": "#6BFF95",
        "about_bg": "#24E05A",
        "about_act": "#4AFF7E",
        "about_border": "#8AFFAC",
        "graph_bg": "#D9AE26",
        "graph_act": "#EBC23B",
        "graph_border": "#FDE047",
        "theme_bg": "#0A2411",
        "theme_act": "#12381C",
        "theme_border": "#24E05A",
        "theme_fg": "#4AFF7E",
        "bezel_bg": "#081C0D",
        "dial_bg": "#040E06",
        "lcd_bg": "#020A04",
        "warn": "#FACC15",
        "success_text": "#6BFF95",
    },
    "metro-2033": {
        "bg": "#0D0B09",
        "panel_bg": "#161310",
        "bar_bg": "#2B231C",
        "border": "#A86420",
        "accent": "#F08A24",
        "accent_dark": "#B5722A",
        "text": "#F0E6D6",
        "text_dim": "#C7B090",
        "on_accent": "#120C07",
        "danger": "#F97316",
        "danger_bg": "#E35A3E",
        "danger_act": "#F06A4E",
        "lang_bg": "#8A9B68",
        "lang_act": "#9DB079",
        "lang_border": "#B9CC93",
        "about_bg": "#7A9E54",
        "about_act": "#8CB363",
        "about_border": "#AED682",
        "graph_bg": "#F08A24",
        "graph_act": "#FA9B39",
        "graph_border": "#FBBF24",
        "theme_bg": "#241C14",
        "theme_act": "#36291D",
        "theme_border": "#E88224",
        "theme_fg": "#F5D0A9",
        "bezel_bg": "#1F1A15",
        "dial_bg": "#110E0B",
        "lcd_bg": "#0A0806",
        "warn": "#FBBF24",
        "success_text": "#A3E635",
    },
    "umbrella": {
        "bg": "#08080A",
        "panel_bg": "#111115",
        "bar_bg": "#26262F",
        "border": "#DC2626",
        "accent": "#DC2626",
        "accent_dark": "#7F1D1D",
        "text": "#F8FAFC",
        "text_dim": "#B4B8C5",
        "on_accent": "#FFFFFF",
        "danger": "#EF4444",
        "danger_bg": "#7F1D1D",
        "danger_act": "#991B1B",
        "lang_bg": "#27272A",
        "lang_act": "#3F3F46",
        "lang_border": "#A1A1AA",
        "about_bg": "#166534",
        "about_act": "#15803D",
        "about_border": "#4ADE80",
        "graph_bg": "#B91C1C",
        "graph_act": "#DC2626",
        "graph_border": "#F87171",
        "theme_bg": "#18181B",
        "theme_act": "#27272A",
        "theme_border": "#EF4444",
        "theme_fg": "#FFFFFF",
        "bezel_bg": "#18181E",
        "dial_bg": "#0C0C0F",
        "lcd_bg": "#060608",
        "warn": "#F59E0B",
        "success_text": "#4ADE80",
    },
}

COLORS: Dict[str, str] = dict(THEMES["dark"])

LANG_LIST: List[str] = ["ru", "en", "de", "fr", "it", "es", "he", "pl", "zh", "ar", "fa"]

LANG_LABELS: Dict[str, str] = {
    "ru": "RU · Русский",
    "en": "EN · English",
    "de": "DE · Deutsch",
    "fr": "FR · Français",
    "it": "IT · Italiano",
    "es": "ES · Español",
    "he": "HE · עברית",
    "pl": "PL · Polski",
    "zh": "ZH · 简体中文",
    "ar": "AR · العربية",
    "fa": "FA · فارسی",
}

THEME_NAMES: Dict[str, Dict[str, str]] = {
    "ru": {
        "dark": "☾ Тёмная",
        "light": "☀ Светлая",
        "gta-miami": "GTA (Майами)",
        "fallout-pipboy": "Fallout (Пип-Бой)",
        "metro-2033": "Метро 2033",
        "umbrella": "Umbrella Corporation",
    },
    "en": {
        "dark": "☾ Dark",
        "light": "☀ Light",
        "gta-miami": "GTA (Miami)",
        "fallout-pipboy": "Fallout (Pip-Boy)",
        "metro-2033": "Metro 2033",
        "umbrella": "Umbrella Corporation",
    },
    "de": {
        "dark": "☾ Dunkel",
        "light": "☀ Hell",
        "gta-miami": "GTA (Miami)",
        "fallout-pipboy": "Fallout (Pip-Boy)",
        "metro-2033": "Metro 2033",
        "umbrella": "Umbrella Corporation",
    },
    "fr": {
        "dark": "☾ Sombre",
        "light": "☀ Clair",
        "gta-miami": "GTA (Miami)",
        "fallout-pipboy": "Fallout (Pip-Boy)",
        "metro-2033": "Metro 2033",
        "umbrella": "Umbrella Corporation",
    },
    "it": {
        "dark": "☾ Scuro",
        "light": "☀ Chiaro",
        "gta-miami": "GTA (Miami)",
        "fallout-pipboy": "Fallout (Pip-Boy)",
        "metro-2033": "Metro 2033",
        "umbrella": "Umbrella Corporation",
    },
    "es": {
        "dark": "☾ Oscuro",
        "light": "☀ Claro",
        "gta-miami": "GTA (Miami)",
        "fallout-pipboy": "Fallout (Pip-Boy)",
        "metro-2033": "Metro 2033",
        "umbrella": "Umbrella Corporation",
    },
    "he": {
        "dark": "☾ כהה",
        "light": "☀ בהיר",
        "gta-miami": "GTA (מיאמי)",
        "fallout-pipboy": "Fallout (Pip-Boy)",
        "metro-2033": "Metro 2033",
        "umbrella": "Umbrella Corporation",
    },
    "pl": {
        "dark": "☾ Ciemny",
        "light": "☀ Jasny",
        "gta-miami": "GTA (Miami)",
        "fallout-pipboy": "Fallout (Pip-Boy)",
        "metro-2033": "Metro 2033",
        "umbrella": "Umbrella Corporation",
    },
    "zh": {
        "dark": "☾ 深色",
        "light": "☀ 浅色",
        "gta-miami": "GTA（迈阿密）",
        "fallout-pipboy": "辐射（哔哔小子）",
        "metro-2033": "地铁 2033",
        "umbrella": "保护伞公司",
    },
    "ar": {
        "dark": "☾ داكن",
        "light": "☀ فاتح",
        "gta-miami": "GTA (ميامي)",
        "fallout-pipboy": "Fallout (Pip-Boy)",
        "metro-2033": "Metro 2033",
        "umbrella": "Umbrella Corporation",
    },
    "fa": {
        "dark": "☾ تیره",
        "light": "☀ روشن",
        "gta-miami": "GTA (میامی)",
        "fallout-pipboy": "Fallout (Pip-Boy)",
        "metro-2033": "Metro 2033",
        "umbrella": "Umbrella Corporation",
    },
}

_BASE_EN: Dict[str, str] = {
    "window_title": f"Altium v25 → KiCad v10 Library Converter v{APP_VERSION}",
    "header_title": f"ALTIUM v25 → KICAD v10 CONVERTER v{APP_VERSION}",
    "lbl_theme": "Theme:",
    "lbl_lang": "Language:",
    "btn_about": "About",
    "btn_exit": "Exit",
    "lbl_filter": "Filter:",
    "filter_all": "All (.SchLib / .PcbLib)",
    "filter_schlib": ".SchLib Only",
    "filter_pcblib": ".PcbLib Only",
    "lbl_encoding": "Fallback Encoding:",
    "lbl_embed_3d": "Embed 3D STEP Models (Zstd + MMH3)",
    "lbl_mech_map": "Mech Layers (--mech-map):",
    "btn_info": "Info",
    "pane_src": "ALTIUM v25 — SOURCE LIBRARIES (.SchLib / .PcbLib)",
    "pane_dst": "KICAD v10 — OUTPUT FOLDER (.kicad_sym / .pretty)",
    "col_name": "File / Library",
    "col_type": "Type",
    "col_size": "Size",
    "col_date": "Modified",
    "col_format": "Format",
    "col_items": "Elements",
    "btn_browse": "Folder...",
    "btn_up": "↑ Up",
    "btn_refresh": "↻",
    "btn_convert_sel": "F5 Convert Selected: Altium → KiCad v10",
    "btn_convert_all": "Batch Convert Folder",
    "dlg_conv_title": "Converting Altium v25 → KiCad v10",
    "btn_start": "Start",
    "btn_resume": "Resume",
    "btn_pause": "Pause",
    "btn_cancel": "Cancel",
    "btn_close": "Close",
    "st_idle": "Verify target folder and options, then click 'Start'.",
    "st_running": "Parsing OLE2 streams and generating KiCad v10 S-expressions...",
    "st_paused": "Paused. Click 'Resume' or 'Cancel'.",
    "st_done": "Conversion completed successfully.",
    "st_cancelled": "Conversion cancelled.",
    "warn_select_file": "Please select a .SchLib or .PcbLib file in the left pane.",
    "warn_no_files": "No .SchLib or .PcbLib files found in the source folder.",
    "status_ready": "Ready | SchLib → .kicad_sym (20251024) | PcbLib → .pretty/.kicad_mod (20260206 + Zstd 3D)",
    "about_title": "About",
    "about_prog": "Altium Designer v25 to KiCad v10 Library Converter",
    "about_author": "Author:",
    "about_email": "Email:",
    "about_ver": "Version:",
    "about_close": "Close",
    "info_title": "Conversion Algorithms & Layer Mapping",
    "info_sch_hdr": "SchLib → KiCad v10 (.kicad_sym · format 20251024)",
    "info_sch_body": (
        "Reads OLE2 FileHeader, SectionKeys, Data, PinFrac and PinWideText streams. "
        "Converts coordinates (1 DXP = 0.254 mm + _FRAC), binary/text pins with overbars (~{...}), "
        "rectangles, rounded rectangles, polygons, arcs, ellipses, beziers, multi-unit symbols, "
        "solid fill AREACOLOR, footprints (Record 45) and aliases (extends)."
    ),
    "info_pcb_hdr": "PcbLib → KiCad v10 (.pretty / .kicad_mod · format 20260206)",
    "info_pcb_body": (
        "Reads OLE2 Library/Data, LayerKindMapping, ComponentParamsTOC, Library/Models and footprint streams. "
        "Converts SMD/TH/NPTH pads (circle, oval, rect, roundrect, chamfered, oval slot drills, solder mask margin), "
        "tracks, arcs, fills, regions, vias, WideStrings text and embeds 3D STEP models with Zstd + MurmurHash3_x64_128."
    ),
    "info_mech_hdr": "Default Mechanical Layer Mapping",
    "info_mech_body": "1=Dwgs.User · 2=Cmts.User · 13=F.Fab · 14=B.Fab · 15=F.CrtYd · 16=B.CrtYd (override e.g.: 2=F.CrtYd,16=F.Fab)",
}

_BASE_RU: Dict[str, str] = {
    "window_title": f"Конвертер библиотек Altium v25 → KiCad v10 v{APP_VERSION}",
    "header_title": f"ALTIUM v25 → KICAD v10 КОНВЕРТЕР v{APP_VERSION}",
    "lbl_theme": "Тема:",
    "lbl_lang": "Язык:",
    "btn_about": "Об авторе",
    "btn_exit": "Выход",
    "lbl_filter": "Фильтр:",
    "filter_all": "Все (.SchLib / .PcbLib)",
    "filter_schlib": "Только .SchLib",
    "filter_pcblib": "Только .PcbLib",
    "lbl_encoding": "Кодировка:",
    "lbl_embed_3d": "Встраивать 3D STEP (Zstd + MMH3)",
    "lbl_mech_map": "Мех. слои (--mech-map):",
    "btn_info": "Инфо",
    "pane_src": "ALTIUM v25 — ИСХОДНЫЕ БИБЛИОТЕКИ (.SchLib / .PcbLib)",
    "pane_dst": "KICAD v10 — ЦЕЛЕВАЯ ПАПКА (.kicad_sym / .pretty)",
    "col_name": "Имя файла / библиотеки",
    "col_type": "Тип",
    "col_size": "Размер",
    "col_date": "Дата",
    "col_format": "Формат",
    "col_items": "Элементы",
    "btn_browse": "Папка...",
    "btn_up": "↑ Вверх",
    "btn_refresh": "↻",
    "btn_convert_sel": "F5 Конвертировать: Altium → KiCad v10",
    "btn_convert_all": "Пакетная конвертация папки",
    "dlg_conv_title": "Конвертация Altium v25 → KiCad v10",
    "btn_start": "Старт",
    "btn_resume": "Продолжить",
    "btn_pause": "Пауза",
    "btn_cancel": "Отмена",
    "btn_close": "Закрыть",
    "st_idle": "Проверьте целевую папку и параметры, затем нажмите «Старт».",
    "st_running": "Разбор OLE2-потоков Altium и генерация библиотек KiCad v10...",
    "st_paused": "Пауза. Нажмите «Продолжить» или «Отмена».",
    "st_done": "Конвертация успешно завершена.",
    "st_cancelled": "Конвертация отменена.",
    "warn_select_file": "Выберите файл .SchLib или .PcbLib в левой панели.",
    "warn_no_files": "В исходной папке не найдены файлы .SchLib или .PcbLib.",
    "status_ready": "Готов | SchLib → .kicad_sym (20251024) | PcbLib → .pretty/.kicad_mod (20260206 + Zstd 3D)",
    "about_title": "Об авторе",
    "about_prog": "Конвертер библиотек Altium Designer v25 в KiCad v10",
    "about_author": "Автор:",
    "about_email": "Эл. почта:",
    "about_ver": "Версия программы:",
    "about_close": "Закрыть",
    "info_title": "Алгоритмы конвертации и слои",
    "info_sch_hdr": "SchLib → KiCad v10 (.kicad_sym · формат 20251024)",
    "info_sch_body": (
        "Читает OLE2-потоки FileHeader, SectionKeys, Data, PinFrac и PinWideText. "
        "Конвертирует координаты (1 DXP = 0.254 мм + _FRAC), бинарные и текстовые выводы с инверсией (~{...}), "
        "прямоугольники, скругления, полигоны, дуги, эллипсы, Безье, многосекционные символы, "
        "цвета заливки AREACOLOR, связи с посадочными местами (Record 45) и алиасы (extends)."
    ),
    "info_pcb_hdr": "PcbLib → KiCad v10 (.pretty / .kicad_mod · формат 20260206)",
    "info_pcb_body": (
        "Читает OLE2-потоки Library/Data, LayerKindMapping, ComponentParamsTOC, Library/Models и потоки посадочных мест. "
        "Конвертирует площадки SMD/TH/NPTH (круг, овал, прямоугольник, скруглённый, фаски, овальные пазы, маска), "
        "дорожки, дуги, заливки, полигоны, переходные отверстия, WideStrings и встраивает 3D STEP-модели (Zstd + MurmurHash3_x64_128)."
    ),
    "info_mech_hdr": "Соответствие механических слоёв по умолчанию",
    "info_mech_body": "1=Dwgs.User · 2=Cmts.User · 13=F.Fab · 14=B.Fab · 15=F.CrtYd · 16=B.CrtYd (переопределение: 2=F.CrtYd,16=F.Fab)",
}

TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "ru": _BASE_RU,
    "en": _BASE_EN,
    "de": {
        **_BASE_EN,
        "window_title": f"Altium v25 → KiCad v10 Konverter v{APP_VERSION}",
        "header_title": f"ALTIUM v25 → KICAD v10 KONVERTER v{APP_VERSION}",
        "lbl_theme": "Design:",
        "lbl_lang": "Sprache:",
        "btn_about": "Über",
        "btn_exit": "Beenden",
        "lbl_encoding": "Kodierung:",
        "lbl_embed_3d": "3D-STEP einbetten (Zstd + MMH3)",
        "btn_browse": "Ordner...",
        "btn_up": "↑ Hoch",
        "btn_convert_sel": "F5 Konvertieren: Altium → KiCad v10",
        "btn_convert_all": "Ordner stapelweise konvertieren",
        "btn_start": "Start",
        "btn_pause": "Pause",
        "btn_cancel": "Abbrechen",
        "btn_close": "Schließen",
    },
    "fr": {
        **_BASE_EN,
        "window_title": f"Convertisseur Altium v25 → KiCad v10 v{APP_VERSION}",
        "header_title": f"ALTIUM v25 → KICAD v10 CONVERTISSEUR v{APP_VERSION}",
        "lbl_theme": "Thème :",
        "lbl_lang": "Langue :",
        "btn_about": "À propos",
        "btn_exit": "Quitter",
        "lbl_encoding": "Encodage :",
        "btn_browse": "Dossier...",
        "btn_up": "↑ Parent",
        "btn_convert_sel": "F5 Convertir : Altium → KiCad v10",
        "btn_convert_all": "Convertir tout le dossier",
        "btn_start": "Démarrer",
        "btn_cancel": "Annuler",
        "btn_close": "Fermer",
    },
    "it": {**_BASE_EN, "lbl_theme": "Tema:", "lbl_lang": "Lingua:", "btn_about": "Info", "btn_exit": "Esci", "btn_browse": "Cartella...", "btn_up": "↑ Su", "btn_close": "Chiudi"},
    "es": {**_BASE_EN, "lbl_theme": "Tema:", "lbl_lang": "Idioma:", "btn_about": "Acerca de", "btn_exit": "Salir", "btn_browse": "Carpeta...", "btn_up": "↑ Subir", "btn_close": "Cerrar"},
    "he": {**_BASE_EN, "lbl_theme": "ערכת נושא:", "lbl_lang": "שפה:", "btn_about": "אודות", "btn_exit": "יציאה", "btn_browse": "תיקייה...", "btn_up": "↑ למעלה", "btn_close": "סגור"},
    "pl": {**_BASE_EN, "lbl_theme": "Motyw:", "lbl_lang": "Język:", "btn_about": "O autorze", "btn_exit": "Wyjście", "btn_browse": "Folder...", "btn_up": "↑ W górę", "btn_close": "Zamknij"},
    "zh": {**_BASE_EN, "lbl_theme": "主题：", "lbl_lang": "语言：", "btn_about": "关于作者", "btn_exit": "退出", "btn_browse": "文件夹...", "btn_up": "↑ 上级", "btn_convert_sel": "F5 转换：Altium → KiCad v10", "btn_convert_all": "批量转换文件夹", "btn_close": "关闭"},
    "ar": {**_BASE_EN, "lbl_theme": "السمة:", "lbl_lang": "اللغة:", "btn_about": "حول", "btn_exit": "خروج", "btn_browse": "مجلد...", "btn_up": "↑ للأعلى", "btn_close": "إغلاق"},
    "fa": {**_BASE_EN, "lbl_theme": "پوسته:", "lbl_lang": "زبان:", "btn_about": "درباره", "btn_exit": "خروج", "btn_browse": "پوشه...", "btn_up": "↑ بالا", "btn_close": "بستن"},
}

ENCODING_LIST: List[str] = ["cp1251", "utf-8", "cp1252", "latin-1", "cp866"]


# ===========================================================================
# Shared S-Expression Formatting Utilities
# ===========================================================================

def fmt(val: float) -> str:
    if abs(val) < 1e-6:
        return "0"
    s = f"{val:.4f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def escape_sexpr(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
        .replace("\r", "\\n")
    )


# ===========================================================================
# PART 1: Altium .SchLib -> KiCad v10 (.kicad_sym, format 20251024)
# Algorithm sourced from schlib2kicad10.py
# ===========================================================================

DXP_TO_MM = 0.254
FRAC_SCALE = 100_000.0

LINE_WIDTH_MM = {
    0: 0.1524,  # Smallest (6 mil)
    1: 0.254,   # Small (10 mil)
    2: 0.508,   # Medium (20 mil)
    3: 1.016,   # Large (40 mil)
}

PIN_ELECTRICAL_MAP = {
    0: "input",
    1: "bidirectional",
    2: "output",
    3: "open_collector",
    4: "passive",
    5: "tri_state",
    6: "open_emitter",
    7: "power_in",
}

PIN_ORIENTATION_TO_VEC = {
    0: (1.0, 0.0, 180),
    1: (0.0, 1.0, 270),
    2: (-1.0, 0.0, 0),
    3: (0.0, -1.0, 90),
}


def sanitize_symbol_name(name: str) -> str:
    cleaned = name.strip().replace(":", "_")
    return cleaned or "Unnamed_Symbol"


def convert_overbar(text: str) -> str:
    if "\\" not in text:
        return text
    out: List[str] = []
    buf: List[str] = []
    i = 0
    n = len(text)
    while i < n:
        if text[i] == "\\" and i + 2 < n and text[i + 2] == "\\":
            i += 1
            continue
        if i + 1 < n and text[i + 1] == "\\":
            buf.append(text[i])
            i += 2
        else:
            if buf:
                out.append(f"~{{{''.join(buf)}}}")
                buf.clear()
            out.append(text[i])
            i += 1
    if buf:
        out.append(f"~{{{''.join(buf)}}}")
    return "".join(out)


def parse_record_blocks(data: bytes) -> Iterator[Tuple[int, bytes]]:
    pos = 0
    total = len(data)
    while pos + 4 <= total:
        header = struct.unpack_from("<I", data, pos)[0]
        length = header & 0x00FFFFFF
        rec_type = (header >> 24) & 0xFF
        pos += 4
        if pos + length > total:
            break
        yield rec_type, data[pos : pos + length]
        pos += length


def parse_text_record(payload: bytes, fallback_encoding: str = "cp1251") -> Dict[str, str]:
    raw = payload.rstrip(b"\x00")
    result: Dict[str, str] = {}
    utf8_overrides: Dict[str, str] = {}
    for part in raw.split(b"|"):
        if not part or b"=" not in part:
            continue
        raw_key, raw_val = part.split(b"=", 1)
        try:
            key = raw_key.decode("ascii", errors="ignore").strip()
        except Exception:
            continue
        if key.startswith("%UTF8%"):
            real_key = key[6:].upper()
            utf8_overrides[real_key] = raw_val.decode("utf-8", errors="replace")
        else:
            upper_key = key.upper()
            try:
                val = raw_val.decode("utf-8")
            except UnicodeDecodeError:
                val = raw_val.decode(fallback_encoding, errors="replace")
            result[upper_key] = val
    result.update(utf8_overrides)
    return result


def _read_pascal_str(buf: bytes, pos: int, encoding: str) -> Tuple[str, int]:
    if pos >= len(buf):
        return "", pos
    str_len = buf[pos]
    pos += 1
    end = min(pos + str_len, len(buf))
    raw = buf[pos:end]
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode(encoding, errors="replace")
    return text, end


def parse_binary_pin(payload: bytes, fallback_encoding: str = "cp1251") -> Optional[Dict[str, Any]]:
    if len(payload) < 25:
        return None
    pos = 0
    record_id = struct.unpack_from("<I", payload, pos)[0]
    pos += 4
    if record_id != 2:
        return None
    pos += 1  # _unknown
    owner_part_id = struct.unpack_from("<h", payload, pos)[0]
    pos += 2
    owner_part_display_mode = payload[pos]
    sym_inner_edge = payload[pos + 1]
    sym_outer_edge = payload[pos + 2]
    sym_inside = payload[pos + 3]
    sym_outside = payload[pos + 4]
    pos += 5
    description, pos = _read_pascal_str(payload, pos, fallback_encoding)
    if pos + 13 > len(payload):
        return None
    formal_type = payload[pos]
    electrical = payload[pos + 1]
    conglomerate = payload[pos + 2]
    pos += 3
    pin_length, loc_x, loc_y = struct.unpack_from("<hhh", payload, pos)
    pos += 6
    color = struct.unpack_from("<I", payload, pos)[0]
    pos += 4
    name, pos = _read_pascal_str(payload, pos, fallback_encoding)
    designator, pos = _read_pascal_str(payload, pos, fallback_encoding)
    return {
        "RECORD": "2",
        "OWNERPARTID": owner_part_id,
        "OWNERPARTDISPLAYMODE": owner_part_display_mode,
        "SYMBOL_INNEREDGE": sym_inner_edge,
        "SYMBOL_OUTEREDGE": sym_outer_edge,
        "SYMBOL_INSIDE": sym_inside,
        "SYMBOL_OUTSIDE": sym_outside,
        "DESCRIPTION": description,
        "FORMALTYPE": formal_type,
        "ELECTRICAL": electrical,
        "PINCONGLOMERATE": conglomerate,
        "PINLENGTH": pin_length,
        "LOCATION.X": loc_x,
        "LOCATION.Y": loc_y,
        "COLOR": color,
        "NAME": name,
        "DESIGNATOR": designator,
    }


def parse_compressed_sidecar(data: bytes) -> Dict[int, bytes]:
    entries: Dict[int, bytes] = {}
    for rec_type, payload in parse_record_blocks(data):
        if rec_type != 1 or len(payload) < 6 or payload[0] != 0xD0:
            continue
        key_len = payload[1]
        header_end = 2 + key_len + 4
        if header_end > len(payload):
            continue
        key_str = payload[2 : 2 + key_len].decode("ascii", errors="ignore").strip()
        if not key_str.isdigit():
            continue
        comp_len = struct.unpack_from("<I", payload, 2 + key_len)[0]
        comp_data = payload[header_end : header_end + comp_len]
        if not comp_data:
            continue
        try:
            raw = zlib.decompress(comp_data)
        except zlib.error:
            if comp_data[:1] == b"\x78":
                continue
            raw = comp_data
        entries[int(key_str)] = raw
    return entries


def parse_pin_frac(data: bytes) -> Dict[int, Tuple[int, int, int]]:
    result: Dict[int, Tuple[int, int, int]] = {}
    for idx, raw in parse_compressed_sidecar(data).items():
        if len(raw) < 12:
            continue
        x_frac, y_frac, len_frac = struct.unpack_from("<iii", raw, 0)
        if (
            abs(x_frac) <= int(FRAC_SCALE)
            and abs(y_frac) <= int(FRAC_SCALE)
            and abs(len_frac) <= int(FRAC_SCALE)
        ):
            result[idx] = (x_frac, y_frac, len_frac)
    return result


def parse_pin_wide_text(data: bytes) -> Dict[int, Dict[str, str]]:
    result: Dict[int, Dict[str, str]] = {}
    for idx, raw in parse_compressed_sidecar(data).items():
        even_len = len(raw) - (len(raw) % 2)
        if even_len == 0:
            continue
        try:
            text = raw[:even_len].decode("utf-16-le", errors="ignore").rstrip("\x00")
        except Exception:
            continue
        fields: Dict[str, str] = {}
        for part in text.split("|"):
            if "=" in part:
                k, v = part.split("=", 1)
                fields[k.strip().upper()] = v
        if fields:
            result[idx] = fields
    return result


def rec_int(rec: Dict[str, Any], key: str, default: int = 0) -> int:
    val = rec.get(key)
    if val is None or val == "":
        return default
    try:
        return int(val)
    except ValueError:
        try:
            return int(float(val))
        except ValueError:
            return default


def rec_float(rec: Dict[str, Any], key: str, default: float = 0.0) -> float:
    val = rec.get(key)
    if val is None or val == "":
        return default
    try:
        return float(val)
    except ValueError:
        return default


def coord_mm(rec: Dict[str, Any], key: str, frac_override: Optional[int] = None) -> float:
    base = rec_float(rec, key, 0.0)
    frac = frac_override if frac_override is not None else rec_int(rec, f"{key}_FRAC", 0)
    return (base + frac / FRAC_SCALE) * DXP_TO_MM


def parse_altium_bgr(rec: Dict[str, Any], key: str) -> Optional[Tuple[int, int, int]]:
    raw = rec.get(key)
    if raw is None or raw == "":
        return None
    try:
        val = int(raw)
    except ValueError:
        return None
    if val < 0 or val > 0xFFFFFF:
        return None
    return (val & 0xFF), ((val >> 8) & 0xFF), ((val >> 16) & 0xFF)


def is_solid_fill(rec: Dict[str, Any]) -> bool:
    return str(rec.get("ISSOLID", "")).upper() in ("T", "TRUE", "1")


def fill_sexpr(rec: Dict[str, Any], indent: str, allow_fill: bool = True) -> str:
    if not allow_fill or not is_solid_fill(rec):
        return f"{indent}(fill (type none))"
    rgb = parse_altium_bgr(rec, "AREACOLOR")
    if rgb is not None:
        r, g, b = rgb
        return f"{indent}(fill (type color) (color {r} {g} {b} 1))"
    return f"{indent}(fill (type background))"


def pin_graphic_style(rec: Dict[str, Any]) -> str:
    inner_edge = rec_int(rec, "SYMBOL_INNEREDGE", 0)
    outer_edge = rec_int(rec, "SYMBOL_OUTEREDGE", 0)
    is_clock = inner_edge == 3
    is_dot = outer_edge == 1
    if is_dot and is_clock:
        return "inverted_clock"
    if is_dot:
        return "inverted"
    if is_clock:
        return "clock"
    if outer_edge == 4:
        return "input_low"
    if outer_edge == 17:
        return "output_low"
    return "line"


def stroke_sexpr(rec: Dict[str, Any], indent: str) -> str:
    lw = LINE_WIDTH_MM.get(rec_int(rec, "LINEWIDTH", 1), 0.254)
    return f"{indent}(stroke (width {fmt(lw)}) (type default))"


def render_rectangle(rec: Dict[str, Any], indent: str) -> str:
    x1, y1 = coord_mm(rec, "LOCATION.X"), coord_mm(rec, "LOCATION.Y")
    x2, y2 = coord_mm(rec, "CORNER.X"), coord_mm(rec, "CORNER.Y")
    return "\n".join([
        f"{indent}(rectangle",
        f"{indent}  (start {fmt(x1)} {fmt(y1)})",
        f"{indent}  (end {fmt(x2)} {fmt(y2)})",
        stroke_sexpr(rec, indent + "  "),
        fill_sexpr(rec, indent + "  ", allow_fill=True),
        f"{indent})",
    ])


def render_round_rectangle(rec: Dict[str, Any], indent: str) -> str:
    x1, y1 = coord_mm(rec, "LOCATION.X"), coord_mm(rec, "LOCATION.Y")
    x2, y2 = coord_mm(rec, "CORNER.X"), coord_mm(rec, "CORNER.Y")
    rx = abs(coord_mm(rec, "CORNERXRADIUS"))
    ry = abs(coord_mm(rec, "CORNERYRADIUS"))
    if rx < 1e-4 or ry < 1e-4:
        return render_rectangle(rec, indent)
    min_x, max_x = min(x1, x2), max(x1, x2)
    min_y, max_y = min(y1, y2), max(y1, y2)
    rx = min(rx, (max_x - min_x) / 2.0)
    ry = min(ry, (max_y - min_y) / 2.0)
    pts: List[Tuple[float, float]] = []
    corners = [
        (max_x - rx, max_y - ry, 0.0, 90.0),
        (min_x + rx, max_y - ry, 90.0, 180.0),
        (min_x + rx, min_y + ry, 180.0, 270.0),
        (max_x - rx, min_y + ry, 270.0, 360.0),
    ]
    steps = 6
    for cx, cy, a0, a1 in corners:
        for i in range(steps + 1):
            ang = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + rx * math.cos(ang), cy + ry * math.sin(ang)))
    pts.append(pts[0])
    pts_str = " ".join(f"(xy {fmt(x)} {fmt(y)})" for x, y in pts)
    return "\n".join([
        f"{indent}(polyline",
        f"{indent}  (pts {pts_str})",
        stroke_sexpr(rec, indent + "  "),
        fill_sexpr(rec, indent + "  ", allow_fill=True),
        f"{indent})",
    ])


def render_line(rec: Dict[str, Any], indent: str) -> str:
    x1, y1 = coord_mm(rec, "LOCATION.X"), coord_mm(rec, "LOCATION.Y")
    x2, y2 = coord_mm(rec, "CORNER.X"), coord_mm(rec, "CORNER.Y")
    return "\n".join([
        f"{indent}(polyline",
        f"{indent}  (pts (xy {fmt(x1)} {fmt(y1)}) (xy {fmt(x2)} {fmt(y2)}))",
        stroke_sexpr(rec, indent + "  "),
        f"{indent}  (fill (type none))",
        f"{indent})",
    ])


def extract_vertices(rec: Dict[str, Any]) -> List[Tuple[float, float]]:
    count = rec_int(rec, "LOCATIONCOUNT", 0)
    return [(coord_mm(rec, f"X{i}"), coord_mm(rec, f"Y{i}")) for i in range(1, count + 1)]


def render_polyline_or_polygon(rec: Dict[str, Any], closed: bool, indent: str) -> str:
    pts = extract_vertices(rec)
    if len(pts) < 2:
        return ""
    if closed and pts[0] != pts[-1]:
        pts.append(pts[0])
    pts_str = " ".join(f"(xy {fmt(x)} {fmt(y)})" for x, y in pts)
    return "\n".join([
        f"{indent}(polyline",
        f"{indent}  (pts {pts_str})",
        stroke_sexpr(rec, indent + "  "),
        fill_sexpr(rec, indent + "  ", allow_fill=closed),
        f"{indent})",
    ])


def render_bezier(rec: Dict[str, Any], indent: str) -> str:
    pts = extract_vertices(rec)
    if len(pts) < 4:
        return render_polyline_or_polygon(rec, False, indent)
    blocks: List[str] = []
    i = 0
    while i + 3 < len(pts):
        seg = pts[i : i + 4]
        pts_str = " ".join(f"(xy {fmt(x)} {fmt(y)})" for x, y in seg)
        blocks.append("\n".join([
            f"{indent}(bezier",
            f"{indent}  (pts {pts_str})",
            stroke_sexpr(rec, indent + "  "),
            f"{indent}  (fill (type none))",
            f"{indent})",
        ]))
        i += 3
    return "\n".join(blocks)


def render_sch_arc(rec: Dict[str, Any], indent: str) -> str:
    cx, cy = coord_mm(rec, "LOCATION.X"), coord_mm(rec, "LOCATION.Y")
    r = abs(coord_mm(rec, "RADIUS"))
    if r < 1e-4:
        return ""
    start_deg = rec_float(rec, "STARTANGLE", 0.0)
    end_deg = rec_float(rec, "ENDANGLE", 360.0)
    sweep = (end_deg - start_deg) % 360.0
    if abs(sweep) < 1e-3 or abs(sweep - 360.0) < 1e-3:
        return "\n".join([
            f"{indent}(circle",
            f"{indent}  (center {fmt(cx)} {fmt(cy)})",
            f"{indent}  (radius {fmt(r)})",
            stroke_sexpr(rec, indent + "  "),
            f"{indent}  (fill (type none))",
            f"{indent})",
        ])
    mid_deg = start_deg + sweep / 2.0
    a1, am, a2 = map(math.radians, (start_deg, mid_deg, end_deg))
    sx, sy = cx + r * math.cos(a1), cy + r * math.sin(a1)
    mx, my = cx + r * math.cos(am), cy + r * math.sin(am)
    ex, ey = cx + r * math.cos(a2), cy + r * math.sin(a2)
    return "\n".join([
        f"{indent}(arc",
        f"{indent}  (start {fmt(sx)} {fmt(sy)})",
        f"{indent}  (mid {fmt(mx)} {fmt(my)})",
        f"{indent}  (end {fmt(ex)} {fmt(ey)})",
        stroke_sexpr(rec, indent + "  "),
        f"{indent}  (fill (type none))",
        f"{indent})",
    ])


def render_ellipse(rec: Dict[str, Any], indent: str) -> str:
    cx, cy = coord_mm(rec, "LOCATION.X"), coord_mm(rec, "LOCATION.Y")
    rx = abs(coord_mm(rec, "RADIUS"))
    ry = abs(coord_mm(rec, "SECONDARYRADIUS"))
    if ry < 1e-4:
        ry = rx
    if rx < 1e-4:
        return ""
    if abs(rx - ry) < 1e-4:
        return "\n".join([
            f"{indent}(circle",
            f"{indent}  (center {fmt(cx)} {fmt(cy)})",
            f"{indent}  (radius {fmt(rx)})",
            stroke_sexpr(rec, indent + "  "),
            fill_sexpr(rec, indent + "  ", allow_fill=True),
            f"{indent})",
        ])
    segments = 36
    pts = [
        (cx + rx * math.cos(2.0 * math.pi * i / segments), cy + ry * math.sin(2.0 * math.pi * i / segments))
        for i in range(segments + 1)
    ]
    pts_str = " ".join(f"(xy {fmt(x)} {fmt(y)})" for x, y in pts)
    return "\n".join([
        f"{indent}(polyline",
        f"{indent}  (pts {pts_str})",
        stroke_sexpr(rec, indent + "  "),
        fill_sexpr(rec, indent + "  ", allow_fill=True),
        f"{indent})",
    ])


def render_elliptical_arc(rec: Dict[str, Any], indent: str) -> str:
    cx, cy = coord_mm(rec, "LOCATION.X"), coord_mm(rec, "LOCATION.Y")
    rx = abs(coord_mm(rec, "RADIUS"))
    ry = abs(coord_mm(rec, "SECONDARYRADIUS"))
    if ry < 1e-4:
        ry = rx
    if rx < 1e-4:
        return ""
    if abs(rx - ry) < 1e-4:
        return render_sch_arc(rec, indent)
    start_deg = rec_float(rec, "STARTANGLE", 0.0)
    end_deg = rec_float(rec, "ENDANGLE", 360.0)
    sweep = (end_deg - start_deg) % 360.0
    if abs(sweep) < 1e-3:
        sweep = 360.0
    steps = max(8, int(round(sweep / 10.0)))
    pts = [
        (
            cx + rx * math.cos(math.radians(start_deg + sweep * i / steps)),
            cy + ry * math.sin(math.radians(start_deg + sweep * i / steps)),
        )
        for i in range(steps + 1)
    ]
    pts_str = " ".join(f"(xy {fmt(x)} {fmt(y)})" for x, y in pts)
    return "\n".join([
        f"{indent}(polyline",
        f"{indent}  (pts {pts_str})",
        stroke_sexpr(rec, indent + "  "),
        f"{indent}  (fill (type none))",
        f"{indent})",
    ])


def render_label(rec: Dict[str, Any], indent: str) -> str:
    text = convert_overbar(str(rec.get("TEXT", "")))
    if not text:
        return ""
    x, y = coord_mm(rec, "LOCATION.X"), coord_mm(rec, "LOCATION.Y")
    orient = rec_int(rec, "ORIENTATION", 0)
    angle_tenth_deg = (orient % 4) * 900
    is_hidden = str(rec.get("ISHIDDEN", "")).upper() in ("T", "TRUE", "1")
    just_code = rec_int(rec, "JUSTIFICATION", 0)
    h_just = {0: "left", 1: "", 2: "right", 3: "left", 4: "", 5: "right", 6: "left", 7: "", 8: "right"}.get(just_code, "left")
    v_just = {0: "bottom", 1: "bottom", 2: "bottom", 3: "", 4: "", 5: "", 6: "top", 7: "top", 8: "top"}.get(just_code, "bottom")
    just_tokens = [tok for tok in (h_just, v_just) if tok]
    just_str = f" (justify {' '.join(just_tokens)})" if just_tokens else ""
    hide_str = " (hide yes)" if is_hidden else ""
    return "\n".join([
        f'{indent}(text "{escape_sexpr(text)}"',
        f"{indent}  (at {fmt(x)} {fmt(y)} {angle_tenth_deg})",
        f"{indent}  (effects (font (size 1.27 1.27)){just_str}{hide_str})",
        f"{indent})",
    ])


def render_pin(
    rec: Dict[str, Any],
    frac: Optional[Tuple[int, int, int]],
    wide: Optional[Dict[str, str]],
    indent: str,
) -> str:
    x_frac, y_frac, l_frac = frac if frac else (None, None, None)
    body_x = coord_mm(rec, "LOCATION.X", x_frac)
    body_y = coord_mm(rec, "LOCATION.Y", y_frac)
    length = abs(coord_mm(rec, "PINLENGTH", l_frac))
    conglomerate = rec_int(rec, "PINCONGLOMERATE", 0)
    orient = conglomerate & 0x03
    is_hidden = bool(conglomerate & 0x04)
    show_name = bool(conglomerate & 0x08)
    show_desig = bool(conglomerate & 0x10)
    dx, dy, kicad_angle = PIN_ORIENTATION_TO_VEC[orient]
    tip_x = body_x + dx * length
    tip_y = body_y + dy * length
    elec = PIN_ELECTRICAL_MAP.get(rec_int(rec, "ELECTRICAL", 4), "unspecified")
    style = pin_graphic_style(rec)
    raw_name = (wide.get("NAME") if wide and "NAME" in wide else str(rec.get("NAME", ""))) or ""
    raw_num = (wide.get("DESIG") if wide and "DESIG" in wide else str(rec.get("DESIGNATOR", ""))) or ""
    pin_name = convert_overbar(raw_name.strip()) if raw_name.strip() else "~"
    pin_num = raw_num.strip() if raw_num.strip() else "~"
    hide_pin = f"\n{indent}  (hide yes)" if is_hidden else ""
    name_hide = " (hide yes)" if not show_name else ""
    num_hide = " (hide yes)" if not show_desig else ""
    return "\n".join([
        f"{indent}(pin {elec} {style}",
        f"{indent}  (at {fmt(tip_x)} {fmt(tip_y)} {kicad_angle})",
        f"{indent}  (length {fmt(length)}){hide_pin}",
        f'{indent}  (name "{escape_sexpr(pin_name)}" (effects (font (size 1.27 1.27)){name_hide}))',
        f'{indent}  (number "{escape_sexpr(pin_num)}" (effects (font (size 1.27 1.27)){num_hide}))',
        f"{indent})",
    ])


def render_property(
    key: str,
    value: str,
    x: float,
    y: float,
    angle: int,
    hidden: bool,
    indent: str,
) -> str:
    lines = [
        f'{indent}(property "{escape_sexpr(key)}" "{escape_sexpr(value)}"',
        f"{indent}  (at {fmt(x)} {fmt(y)} {angle})",
        f"{indent}  (show_name no)",
        f"{indent}  (do_not_autoplace no)",
    ]
    if hidden:
        lines.append(f"{indent}  (hide yes)")
    lines.append(f"{indent}  (effects (font (size 1.27 1.27)))")
    lines.append(f"{indent})")
    return "\n".join(lines)


@dataclass
class ComponentSpec:
    lib_ref: str
    ole_dir: str
    description: str = ""
    aliases: List[str] = field(default_factory=list)


def resolve_components(ole: Any, fallback_encoding: str) -> List[ComponentSpec]:
    all_dirs: Dict[str, str] = {}
    for entry in ole.listdir(streams=True, storages=False):
        if len(entry) >= 2 and entry[-1].lower() == "data":
            dir_name = entry[0]
            all_dirs[dir_name.lower()] = dir_name

    section_keys: Dict[str, str] = {}
    if ole.exists("SectionKeys"):
        raw_sk = ole.openstream("SectionKeys").read()
        for rec_type, payload in parse_record_blocks(raw_sk):
            if rec_type != 0:
                continue
            rec = parse_text_record(payload, fallback_encoding)
            count = rec_int(rec, "KEYCOUNT", 0)
            for i in range(count):
                libref = rec.get(f"LIBREF{i}")
                skey = rec.get(f"SECTIONKEY{i}")
                if libref and skey:
                    section_keys[libref] = skey

    components: List[ComponentSpec] = []
    if ole.exists("FileHeader"):
        raw_fh = ole.openstream("FileHeader").read()
        for rec_type, payload in parse_record_blocks(raw_fh):
            if rec_type != 0:
                continue
            rec = parse_text_record(payload, fallback_encoding)
            comp_count = rec_int(rec, "COMPCOUNT", 0)
            for i in range(comp_count):
                libref = rec.get(f"LIBREF{i}")
                if not libref:
                    continue
                descr = rec.get(f"COMPDESCR{i}", "")
                candidates = [
                    section_keys.get(libref, ""),
                    libref,
                    re.sub(r'[\\/:*?"<>|]', "_", libref)[:31],
                    libref[:31],
                ]
                matched_dir = None
                for cand in candidates:
                    if cand and cand.lower() in all_dirs:
                        matched_dir = all_dirs[cand.lower()]
                        break
                if matched_dir:
                    components.append(ComponentSpec(lib_ref=libref, ole_dir=matched_dir, description=descr))
            break

    if not components:
        for dir_name in all_dirs.values():
            components.append(ComponentSpec(lib_ref=dir_name, ole_dir=dir_name))
    return components


def convert_component(ole: Any, spec: ComponentSpec, fallback_encoding: str) -> List[str]:
    data_bytes = ole.openstream([spec.ole_dir, "Data"]).read()
    pin_fracs: Dict[int, Tuple[int, int, int]] = {}
    if ole.exists([spec.ole_dir, "PinFrac"]):
        pin_fracs = parse_pin_frac(ole.openstream([spec.ole_dir, "PinFrac"]).read())
    pin_wide: Dict[int, Dict[str, str]] = {}
    if ole.exists([spec.ole_dir, "PinWideText"]):
        pin_wide = parse_pin_wide_text(ole.openstream([spec.ole_dir, "PinWideText"]).read())

    sym_name = sanitize_symbol_name(spec.lib_ref)
    reference = "U"
    ref_pos = (0.0, 2.54)
    value = sym_name
    val_pos = (0.0, -2.54)
    footprint = ""
    footprint_is_current = False
    datasheet = ""
    description = spec.description
    aliases: List[str] = []
    custom_props: List[Tuple[str, str, float, float, int, bool]] = []
    buckets: Dict[Tuple[int, int], List[Tuple[int, str]]] = defaultdict(list)
    pin_index = 0
    sub_indent = "      "

    for rec_type, payload in parse_record_blocks(data_bytes):
        if rec_type == 1:
            pin_rec = parse_binary_pin(payload, fallback_encoding)
            if pin_rec is not None:
                unit = max(0, rec_int(pin_rec, "OWNERPARTID", 1))
                style = max(0, rec_int(pin_rec, "OWNERPARTDISPLAYMODE", 0)) + 1
                item = render_pin(pin_rec, pin_fracs.get(pin_index), pin_wide.get(pin_index), sub_indent)
                buckets[(unit, style)].append((2, item))
                pin_index += 1
            continue

        rec = parse_text_record(payload, fallback_encoding)
        rec_id = rec_int(rec, "RECORD", -1)
        unit = max(0, rec_int(rec, "OWNERPARTID", 1))
        style = max(0, rec_int(rec, "OWNERPARTDISPLAYMODE", 0)) + 1
        z_prio = 0 if is_solid_fill(rec) else 1

        if rec_id == 1:
            if rec.get("LIBREFERENCE"):
                sym_name = sanitize_symbol_name(rec["LIBREFERENCE"])
                if value == sanitize_symbol_name(spec.lib_ref):
                    value = sym_name
            if rec.get("COMPONENTDESCRIPTION"):
                description = rec["COMPONENTDESCRIPTION"]
            alias_str = rec.get("ALIASLIST", "")
            if alias_str:
                aliases = [
                    sanitize_symbol_name(a)
                    for a in alias_str.split(",")
                    if a.strip() and sanitize_symbol_name(a) != sym_name
                ]
        elif rec_id == 2:
            item = render_pin(rec, pin_fracs.get(pin_index), pin_wide.get(pin_index), sub_indent)
            buckets[(unit, style)].append((2, item))
            pin_index += 1
        elif rec_id == 4:
            item = render_label(rec, sub_indent)
            if item:
                buckets[(unit, style)].append((1, item))
        elif rec_id == 5:
            item = render_bezier(rec, sub_indent)
            if item:
                buckets[(unit, style)].append((1, item))
        elif rec_id == 6:
            item = render_polyline_or_polygon(rec, closed=False, indent=sub_indent)
            if item:
                buckets[(unit, style)].append((1, item))
        elif rec_id == 7:
            item = render_polyline_or_polygon(rec, closed=True, indent=sub_indent)
            if item:
                buckets[(unit, style)].append((z_prio, item))
        elif rec_id == 8:
            item = render_ellipse(rec, sub_indent)
            if item:
                buckets[(unit, style)].append((z_prio, item))
        elif rec_id == 10:
            buckets[(unit, style)].append((z_prio, render_round_rectangle(rec, sub_indent)))
        elif rec_id == 11:
            item = render_elliptical_arc(rec, sub_indent)
            if item:
                buckets[(unit, style)].append((1, item))
        elif rec_id == 12:
            item = render_sch_arc(rec, sub_indent)
            if item:
                buckets[(unit, style)].append((1, item))
        elif rec_id == 13:
            buckets[(unit, style)].append((1, render_line(rec, sub_indent)))
        elif rec_id == 14:
            buckets[(unit, style)].append((z_prio, render_rectangle(rec, sub_indent)))
        elif rec_id == 34:
            raw_ref = rec.get("TEXT", "").strip()
            if raw_ref:
                reference = raw_ref.rstrip("?") or "U"
            ref_pos = (coord_mm(rec, "LOCATION.X"), coord_mm(rec, "LOCATION.Y"))
        elif rec_id == 41:
            pname = rec.get("NAME", "").strip()
            pval = rec.get("TEXT", "").strip()
            if not pname:
                continue
            px, py = coord_mm(rec, "LOCATION.X"), coord_mm(rec, "LOCATION.Y")
            p_angle = (rec_int(rec, "ORIENTATION", 0) % 4) * 90
            p_hidden = str(rec.get("ISHIDDEN", "")).upper() in ("T", "TRUE", "1")
            low = pname.lower()
            if low == "comment":
                if pval and pval != "*":
                    value = pval
                val_pos = (px, py)
            elif low == "footprint" and pval and not footprint:
                footprint = pval
            elif low in ("datasheet", "componentlink1url") and not datasheet:
                datasheet = pval
            elif low == "description" and not description:
                description = pval
            elif low not in ("reference", "value", "footprint") and not low.startswith("componentlink"):
                custom_props.append((pname, pval, px, py, p_angle, p_hidden))
        elif rec_id == 45:
            if rec.get("MODELTYPE", "").upper() == "PCBLIB":
                model_name = rec.get("MODELNAME", "").strip()
                is_curr = str(rec.get("ISCURRENT", "")).upper() in ("T", "TRUE", "1")
                if model_name and (not footprint or (is_curr and not footprint_is_current)):
                    footprint = model_name
                    footprint_is_current = is_curr

    lines = [
        f'  (symbol "{escape_sexpr(sym_name)}"',
        "    (exclude_from_sim no)",
        "    (in_bom yes)",
        "    (on_board yes)",
        render_property("Reference", reference, ref_pos[0], ref_pos[1], 0, False, "    "),
        render_property("Value", value, val_pos[0], val_pos[1], 0, False, "    "),
        render_property("Footprint", footprint, 0.0, 0.0, 0, True, "    "),
        render_property("Datasheet", datasheet, 0.0, 0.0, 0, True, "    "),
        render_property("Description", description, 0.0, 0.0, 0, True, "    "),
    ]
    for pname, pval, px, py, p_angle, p_hidden in custom_props:
        lines.append(render_property(pname, pval, px, py, p_angle, p_hidden, "    "))

    for (unit, style) in sorted(buckets.keys()):
        sub_items = buckets[(unit, style)]
        if not sub_items:
            continue
        sub_items.sort(key=lambda item: item[0])
        lines.append(f'    (symbol "{escape_sexpr(sym_name)}_{unit}_{style}"')
        lines.extend(sexpr for _, sexpr in sub_items)
        lines.append("    )")

    lines.append("    (embedded_fonts no)")
    lines.append("  )")

    rendered = ["\n".join(lines)]
    for alias in aliases:
        alias_lines = [
            f'  (symbol "{escape_sexpr(alias)}"',
            f'    (extends "{escape_sexpr(sym_name)}")',
            render_property("Reference", reference, ref_pos[0], ref_pos[1], 0, False, "    "),
            render_property("Value", alias, val_pos[0], val_pos[1], 0, False, "    "),
            render_property("Footprint", footprint, 0.0, 0.0, 0, True, "    "),
            render_property("Datasheet", datasheet, 0.0, 0.0, 0, True, "    "),
            render_property("Description", description, 0.0, 0.0, 0, True, "    "),
            "    (embedded_fonts no)",
            "  )",
        ]
        rendered.append("\n".join(alias_lines))
    return rendered


def convert_schlib_to_kicad_sym(
    input_path: Path,
    output_path: Path,
    fallback_encoding: str = "cp1251",
    progress_cb: Optional[Callable[[int, int, str], None]] = None,
    pause_event: Optional[threading.Event] = None,
    cancel_event: Optional[threading.Event] = None,
) -> int:
    if not HAS_OLEFILE or olefile is None:
        raise RuntimeError("Пакет 'olefile' не установлен. Установите: pip install -r requirements.txt")
    if not olefile.isOleFile(input_path):
        raise ValueError(f"Файл '{input_path}' не является OLE2-контейнером Altium .SchLib")

    symbols_out: List[str] = []
    with olefile.OleFileIO(input_path) as ole:
        specs = resolve_components(ole, fallback_encoding)
        total = max(1, len(specs))
        for idx, spec in enumerate(specs, start=1):
            if pause_event is not None:
                pause_event.wait()
            if cancel_event is not None and cancel_event.is_set():
                return len(symbols_out)
            symbols_out.extend(convert_component(ole, spec, fallback_encoding))
            if progress_cb is not None:
                progress_cb(idx, total, spec.lib_ref)

    header = [
        "(kicad_symbol_lib",
        "  (version 20251024)",
        '  (generator "schlib2kicad10")',
        '  (generator_version "10.0")',
    ]
    content = "\n".join(header) + "\n" + "\n".join(symbols_out) + "\n)\n"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")
    return len(symbols_out)


# ===========================================================================
# PART 2: Altium .PcbLib -> KiCad v10 (.pretty / .kicad_mod, format 20260206)
# Algorithm sourced from pcblib2kicad10.py
# ===========================================================================

UNIT_TO_MM = 0.0254 / 10_000.0
MASK64 = 0xFFFFFFFFFFFFFFFF
MMH3_C1 = 0x87C37B91114253D5
MMH3_C2 = 0x4CF5AD432745937F
KICAD_EMBED_SEED = 0xABBA2345

PRIMITIVE_SUBRECORDS = {
    0x01: 1,  # Arc
    0x02: 6,  # Pad
    0x03: 1,  # Via
    0x04: 1,  # Track
    0x05: 2,  # Text
    0x06: 1,  # Fill
    0x0B: 1,  # Region
    0x0C: 1,  # ComponentBody
}

SYSTEM_STORAGES = {
    "library",
    "fileheader",
    "fileversioninfo",
    "sectionkeys",
    "embeddedfonts",
    "layerkindmapping",
    "padvialibrary",
    "componentparamstoc",
    "textures",
    "models",
    "modelsnoembed",
    "primitiveguids",
    "uniqueidprimitiveinformation",
    "widestrings",
}

BASE_LAYER_MAP: Dict[int, str] = {
    1: "F.Cu",
    32: "B.Cu",
    33: "F.SilkS",
    34: "B.SilkS",
    35: "F.Paste",
    36: "B.Paste",
    37: "F.Mask",
    38: "B.Mask",
    55: "Dwgs.User",
    56: "Margin",
    74: "*.Cu",
}
for _mid in range(2, 32):
    BASE_LAYER_MAP[_mid] = f"In{_mid - 1}.Cu"

DEFAULT_MECH_LAYER_MAP: Dict[int, str] = {
    1: "Dwgs.User",
    2: "Cmts.User",
    13: "F.Fab",
    14: "B.Fab",
    15: "F.CrtYd",
    16: "B.CrtYd",
}

MECH_KIND_KEYWORDS: List[Tuple[Tuple[str, ...], str]] = [
    (("courtyard", "bottom"), "B.CrtYd"),
    (("courtyard", "top"), "F.CrtYd"),
    (("courtyard",), "F.CrtYd"),
    (("assembly", "bottom"), "B.Fab"),
    (("assembly", "top"), "F.Fab"),
    (("assembly",), "F.Fab"),
    (("component center", "bottom"), "B.CrtYd"),
    (("component center", "top"), "F.CrtYd"),
    (("component outline", "bottom"), "B.Fab"),
    (("component outline", "top"), "F.Fab"),
    (("3d body", "bottom"), "User.2"),
    (("3d body", "top"), "User.1"),
    (("3d",), "User.1"),
]

ALTIUM_LAYER_KIND_MAP: Dict[int, str] = {
    1: "F.Fab",
    2: "B.Fab",
    3: "F.CrtYd",
    4: "B.CrtYd",
    5: "User.1",
    6: "User.2",
    7: "F.CrtYd",
    8: "B.CrtYd",
    9: "F.Fab",
    10: "B.Fab",
}

V7_LAYER_NAMES: Dict[str, str] = {
    "TOP": "F.Cu",
    "BOTTOM": "B.Cu",
    "TOPOVERLAY": "F.SilkS",
    "BOTTOMOVERLAY": "B.SilkS",
    "TOPPASTE": "F.Paste",
    "BOTTOMPASTE": "B.Paste",
    "TOPSOLDER": "F.Mask",
    "BOTTOMSOLDER": "B.Mask",
    "KEEPOUT": "Margin",
    "MULTILAYER": "*.Cu",
    "DRILLDRAWING": "Dwgs.User",
}


def compress_zstd(data: bytes, level: int = 3) -> bytes:
    if _zstandard is not None:
        return _zstandard.ZstdCompressor(level=level, write_content_size=True).compress(data)
    if _stdlib_zstd is not None:
        return _stdlib_zstd.compress(data, level=level)
    raise RuntimeError("Для сжатия 3D-моделей установите пакет: pip install zstandard")


def _rotl64(x: int, r: int) -> int:
    return ((x << r) | (x >> (64 - r))) & MASK64


def _fmix64(k: int) -> int:
    k ^= k >> 33
    k = (k * 0xFF51AFD7ED558CCD) & MASK64
    k ^= k >> 33
    k = (k * 0xC4CEB9FE1A85EC53) & MASK64
    k ^= k >> 33
    return k


def kicad_embedded_checksum(data: bytes) -> str:
    length = len(data)
    nblocks = length // 16
    h1 = KICAD_EMBED_SEED
    h2 = KICAD_EMBED_SEED

    for i in range(nblocks):
        k1, k2 = struct.unpack_from("<QQ", data, i * 16)
        k1 = (_rotl64((k1 * MMH3_C1) & MASK64, 31) * MMH3_C2) & MASK64
        h1 ^= k1
        h1 = _rotl64(h1, 27)
        h1 = (h1 + h2) & MASK64
        h1 = (h1 * 5 + 0x52DCE729) & MASK64

        k2 = (_rotl64((k2 * MMH3_C2) & MASK64, 33) * MMH3_C1) & MASK64
        h2 ^= k2
        h2 = _rotl64(h2, 31)
        h2 = (h2 + h1) & MASK64
        h2 = (h2 * 5 + 0x38495AB5) & MASK64

    tail = data[nblocks * 16 :]
    total_len = (nblocks * 16) & 0xFFFFFFFF
    if tail:
        pad = 4 - (len(tail) & 3)
        padded = tail + (b"\x00" * pad)
        total_len = (total_len + len(padded)) & 0xFFFFFFFF
        rem = total_len & 15
        if rem >= 9:
            k2 = int.from_bytes(padded[8:rem], "little")
            h2 ^= (_rotl64((k2 * MMH3_C2) & MASK64, 33) * MMH3_C1) & MASK64
        if rem >= 1:
            k1 = int.from_bytes(padded[0 : min(rem, 8)], "little")
            h1 ^= (_rotl64((k1 * MMH3_C1) & MASK64, 31) * MMH3_C2) & MASK64

    h1 ^= total_len
    h2 ^= total_len
    h1 = (h1 + h2) & MASK64
    h2 = (h2 + h1) & MASK64
    h1 = _fmix64(h1)
    h2 = _fmix64(h2)
    h1 = (h1 + h2) & MASK64
    h2 = (h2 + h1) & MASK64
    return f"{h1:016X}{h2:016X}"


def sanitize_filename(name: str, replace_spaces: bool = False) -> str:
    pattern = r'[\\/:*?"<>|\s]+' if replace_spaces else r'[\\/:*?"<>|]+'
    cleaned = re.sub(pattern, "_", name.strip()).strip(". ")
    return cleaned or "Unnamed_Footprint"


def det_uuid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, seed))


def to_mm(units: float) -> float:
    return units * UNIT_TO_MM


def to_kicad_xy(x_units: float, y_units: float) -> Tuple[float, float]:
    return x_units * UNIT_TO_MM, -y_units * UNIT_TO_MM


def norm_angle(deg: float) -> float:
    a = deg % 360.0
    if abs(a - 360.0) < 1e-4 or abs(a) < 1e-4:
        return 0.0
    return a


def parse_pipe_params(raw: bytes, fallback_encoding: str = "cp1251") -> Dict[str, str]:
    data = raw.rstrip(b"\x00")
    result: Dict[str, str] = {}
    utf8_overrides: Dict[str, str] = {}
    for part in data.split(b"|"):
        if not part or b"=" not in part:
            continue
        k_raw, v_raw = part.split(b"=", 1)
        key = k_raw.decode("ascii", errors="ignore").strip()
        if not key:
            continue
        if key.startswith("%UTF8%"):
            utf8_overrides[key[6:].upper()] = v_raw.decode("utf-8", errors="replace")
        else:
            try:
                val = v_raw.decode("utf-8")
            except UnicodeDecodeError:
                val = v_raw.decode(fallback_encoding, errors="replace")
            result[key.upper()] = val
    result.update(utf8_overrides)
    return result


def parse_altium_measure_mm(val: Optional[str]) -> float:
    if not val:
        return 0.0
    s = val.strip().lower().replace(",", ".")
    try:
        if s.endswith("mm"):
            return float(s[:-2])
        if s.endswith("mil"):
            return float(s[:-3]) * 0.0254
        if s.endswith("in"):
            return float(s[:-2]) * 25.4
        num = float(s)
        return num * UNIT_TO_MM if abs(num) > 1000.0 else num
    except ValueError:
        return 0.0


def decode_sub_string(raw: bytes, fallback_encoding: str = "cp1251", expect_pascal: bool = True) -> str:
    if not raw:
        return ""
    payload = raw
    if expect_pascal and raw[0] <= len(raw) - 1:
        str_len = raw[0]
        if str_len == len(raw) - 1 or (str_len < 0x20 and raw[1 : 1 + str_len].isascii()):
            payload = raw[1 : 1 + str_len]
    elif not expect_pascal and len(raw) > 1 and raw[0] == len(raw) - 1 and raw[0] < 0x20:
        payload = raw[1:]
    payload = payload.rstrip(b"\x00")
    try:
        return payload.decode("utf-8")
    except UnicodeDecodeError:
        return payload.decode(fallback_encoding, errors="replace")


def _classify_mech_name(name: str) -> Optional[str]:
    low = name.lower()
    for keywords, kicad_layer in MECH_KIND_KEYWORDS:
        if all(kw in low for kw in keywords):
            return kicad_layer
    return None


def parse_mech_layer_map(
    ole: Any,
    fallback_encoding: str,
    user_overrides: Optional[Dict[int, str]] = None,
) -> Dict[int, str]:
    mech_map = dict(DEFAULT_MECH_LAYER_MAP)
    if ole.exists(["Library", "Data"]):
        data = ole.openstream(["Library", "Data"]).read()
        if len(data) >= 4:
            hdr_len = struct.unpack_from("<I", data, 0)[0] & 0x00FFFFFF
            if 4 + hdr_len <= len(data):
                params = parse_pipe_params(data[4 : 4 + hdr_len], fallback_encoding)
                for idx in range(1, 33):
                    name = params.get(f"MECHANICAL{idx}NAME", "") or params.get(f"LAYER_{idx}_NAME", "")
                    if name:
                        mapped = _classify_mech_name(name)
                        if mapped:
                            mech_map[idx] = mapped
                groups: Dict[str, Dict[str, str]] = {}
                for k, v in params.items():
                    m = re.match(r"^(V[89]_MASTERSTACK_V\d+_?LAYER\d+|LAYER_V\d+_\d+)_(.+)$", k)
                    if m:
                        groups.setdefault(m.group(1), {})[m.group(2)] = v
                for g in groups.values():
                    lid_str = g.get("MECHID") or g.get("LAYERID") or ""
                    if not lid_str.isdigit():
                        continue
                    lid = int(lid_str)
                    mech_num = lid - 56 if 57 <= lid <= 72 else (lid if 1 <= lid <= 32 else None)
                    if mech_num is None:
                        continue
                    kind_str = g.get("KIND") or g.get("LAYERKIND") or ""
                    if kind_str.isdigit() and int(kind_str) in ALTIUM_LAYER_KIND_MAP:
                        mech_map[mech_num] = ALTIUM_LAYER_KIND_MAP[int(kind_str)]
                    elif g.get("NAME"):
                        mapped = _classify_mech_name(g["NAME"])
                        if mapped:
                            mech_map[mech_num] = mapped

    for lkm_path in (["Library", "LayerKindMapping", "Data"], ["LayerKindMapping", "Data"]):
        if not ole.exists(lkm_path):
            continue
        raw = ole.openstream(lkm_path).read()
        pos = 0
        while pos + 4 <= len(raw):
            blk_len = struct.unpack_from("<I", raw, pos)[0] & 0x00FFFFFF
            pos += 4
            if pos + blk_len > len(raw):
                break
            rec = parse_pipe_params(raw[pos : pos + blk_len], fallback_encoding)
            pos += blk_len
            for k, v in rec.items():
                m_id = re.match(r"^(?:MECH)?LAYER(?:ID)?(\d*)$", k)
                if not m_id or not v.isdigit():
                    continue
                suffix = m_id.group(1)
                kind_val = rec.get(f"LAYERKIND{suffix}") or rec.get(f"KIND{suffix}") or ""
                lid = int(v)
                if lid >= 0x01010000:
                    mech_num = lid & 0xFFFF
                elif 57 <= lid <= 72:
                    mech_num = lid - 56
                elif 1 <= lid <= 32:
                    mech_num = lid
                else:
                    continue
                if kind_val.isdigit() and int(kind_val) in ALTIUM_LAYER_KIND_MAP:
                    mech_map[mech_num] = ALTIUM_LAYER_KIND_MAP[int(kind_val)]
                elif kind_val:
                    mapped = _classify_mech_name(kind_val)
                    if mapped:
                        mech_map[mech_num] = mapped

    if user_overrides:
        mech_map.update(user_overrides)
    return mech_map


def map_layer_id(layer_id: int, mech_map: Dict[int, str]) -> str:
    if layer_id in BASE_LAYER_MAP:
        return BASE_LAYER_MAP[layer_id]
    if 57 <= layer_id <= 72:
        mech_num = layer_id - 56
        return mech_map.get(mech_num, f"User.{((mech_num - 1) % 9) + 1}")
    return "Dwgs.User"


def map_v7_layer(v7_name: Optional[str], fallback_id: int, mech_map: Dict[int, str]) -> str:
    if v7_name:
        key = v7_name.strip().upper()
        if key in V7_LAYER_NAMES:
            return V7_LAYER_NAMES[key]
        m = re.match(r"^MECHANICAL(\d+)$", key)
        if m:
            mech_num = int(m.group(1))
            return mech_map.get(mech_num, f"User.{((mech_num - 1) % 9) + 1}")
        m_mid = re.match(r"^MID(\d+)$", key)
        if m_mid:
            return f"In{int(m_mid.group(1))}.Cu"
    return map_layer_id(fallback_id, mech_map)


@dataclass
class EmbeddedModel:
    model_id: str
    filename: str
    step_bytes: bytes
    rotx: float = 0.0
    roty: float = 0.0
    rotz: float = 0.0
    dz_mm: float = 0.0
    b64_chunks: Optional[List[str]] = None
    checksum: Optional[str] = None

    def get_encoded_and_checksum(self) -> Tuple[List[str], str]:
        if self.b64_chunks is None or self.checksum is None:
            compressed = compress_zstd(self.step_bytes)
            b64_str = base64.b64encode(compressed).decode("ascii")
            self.b64_chunks = [b64_str[i : i + 76] for i in range(0, len(b64_str), 76)] or [""]
            self.checksum = kicad_embedded_checksum(self.step_bytes)
        return self.b64_chunks, self.checksum


def extract_embedded_models(ole: Any, fallback_encoding: str) -> Dict[str, EmbeddedModel]:
    models: Dict[str, EmbeddedModel] = {}
    if not ole.exists(["Library", "Models", "Data"]):
        return models
    data = ole.openstream(["Library", "Models", "Data"]).read()
    pos = 0
    idx = 0
    total = len(data)
    while pos + 4 <= total:
        blk_len = struct.unpack_from("<I", data, pos)[0] & 0x00FFFFFF
        pos += 4
        if pos + blk_len > total:
            break
        rec = parse_pipe_params(data[pos : pos + blk_len], fallback_encoding)
        pos += blk_len
        model_id = rec.get("ID", "").strip().upper()
        raw_name = rec.get("NAME", "").strip() or f"model_{idx}.step"
        if not raw_name.lower().endswith((".step", ".stp")):
            raw_name += ".step"
        stream_path = ["Library", "Models", str(idx)]
        if model_id and ole.exists(stream_path):
            comp = ole.openstream(stream_path).read()
            try:
                step_bytes = zlib.decompress(comp)
            except zlib.error:
                step_bytes = comp if b"ISO-10303-21" in comp[:128] else b""
            if step_bytes:
                models[model_id] = EmbeddedModel(
                    model_id=model_id,
                    filename=sanitize_filename(raw_name, replace_spaces=True),
                    step_bytes=step_bytes,
                    rotx=float(rec.get("ROTX", "0") or 0.0),
                    roty=float(rec.get("ROTY", "0") or 0.0),
                    rotz=float(rec.get("ROTZ", "0") or 0.0),
                    dz_mm=parse_altium_measure_mm(rec.get("DZ")),
                )
        idx += 1
    return models


def read_widestrings(ole: Any, storage: str, fallback_encoding: str) -> Dict[int, str]:
    result: Dict[int, str] = {}
    if not ole.exists([storage, "WideStrings"]):
        return result
    data = ole.openstream([storage, "WideStrings"]).read()
    if len(data) < 4:
        return result
    blk_len = struct.unpack_from("<I", data, 0)[0] & 0x00FFFFFF
    params = parse_pipe_params(data[4 : 4 + blk_len], fallback_encoding)
    for k, v in params.items():
        if k.startswith("ENCODEDTEXT"):
            suffix = k[11:]
            if suffix.isdigit():
                try:
                    chars = [chr(int(c)) for c in v.split(",") if c.strip().isdigit()]
                    result[int(suffix)] = "".join(chars)
                except ValueError:
                    continue
    return result


def read_toc_descriptions(ole: Any, fallback_encoding: str) -> Dict[str, str]:
    descrs: Dict[str, str] = {}
    path = ["Library", "ComponentParamsTOC", "Data"]
    if not ole.exists(path):
        return descrs
    data = ole.openstream(path).read()
    pos = 0
    while pos + 4 <= len(data):
        blk_len = struct.unpack_from("<I", data, pos)[0] & 0x00FFFFFF
        pos += 4
        if pos + blk_len > len(data):
            break
        rec = parse_pipe_params(data[pos : pos + blk_len], fallback_encoding)
        pos += blk_len
        name = rec.get("NAME", "").strip()
        descr = rec.get("DESCRIPTION", "").strip()
        if name and descr:
            descrs[name] = descr
    return descrs


@dataclass
class BBox:
    min_x: float = math.inf
    min_y: float = math.inf
    max_x: float = -math.inf
    max_y: float = -math.inf

    def include(self, x: float, y: float, margin: float = 0.0) -> None:
        self.min_x = min(self.min_x, x - margin)
        self.min_y = min(self.min_y, y - margin)
        self.max_x = max(self.max_x, x + margin)
        self.max_y = max(self.max_y, y + margin)

    @property
    def valid(self) -> bool:
        return math.isfinite(self.min_x) and math.isfinite(self.min_y)


@dataclass
class FootprintContext:
    name: str
    storage: str
    description: str = ""
    has_smd: bool = False
    has_th: bool = False
    items: List[str] = field(default_factory=list)
    models: List[str] = field(default_factory=list)
    embedded_by_id: Dict[str, Tuple[str, EmbeddedModel]] = field(default_factory=dict)
    used_embed_names: set = field(default_factory=set)
    bbox: BBox = field(default_factory=BBox)
    counter: int = 0

    def next_uuid(self, kind: str) -> str:
        self.counter += 1
        return det_uuid(f"{self.name}:{kind}:{self.counter}")

    def register_embedded_model(self, model: EmbeddedModel) -> str:
        if model.model_id in self.embedded_by_id:
            return self.embedded_by_id[model.model_id][0]
        stem = Path(model.filename).stem
        ext = Path(model.filename).suffix or ".step"
        cand = f"{stem}{ext}"
        idx = 2
        while cand.lower() in self.used_embed_names:
            cand = f"{stem}_{idx}{ext}"
            idx += 1
        self.used_embed_names.add(cand.lower())
        self.embedded_by_id[model.model_id] = (cand, model)
        return cand


def render_embedded_files_block(ctx: FootprintContext) -> str:
    if not ctx.embedded_by_id:
        return ""
    lines = ["  (embedded_files"]
    for embed_name, model in ctx.embedded_by_id.values():
        chunks, digest = model.get_encoded_and_checksum()
        lines.append("    (file")
        lines.append(f'      (name "{escape_sexpr(embed_name)}")')
        lines.append("      (type model)")
        if len(chunks) == 1:
            lines.append(f"      (data |{chunks[0]}|)")
        else:
            lines.append(f"      (data |{chunks[0]}")
            for ch in chunks[1:-1]:
                lines.append(f"        {ch}")
            lines.append(f"        {chunks[-1]}|")
            lines.append("      )")
        lines.append(f'      (checksum "{digest}")')
        lines.append("    )")
    lines.append("  )")
    return "\n".join(lines)


def render_track(sub: bytes, ctx: FootprintContext, mech_map: Dict[int, str]) -> None:
    if len(sub) < 33:
        return
    layer_id = sub[0]
    x1_u, y1_u, x2_u, y2_u, w_u = struct.unpack_from("<iiiii", sub, 13)
    x1, y1 = to_kicad_xy(x1_u, y1_u)
    x2, y2 = to_kicad_xy(x2_u, y2_u)
    width = max(0.01, abs(to_mm(w_u)))
    layer = map_layer_id(layer_id, mech_map)
    ctx.bbox.include(x1, y1, width / 2.0)
    ctx.bbox.include(x2, y2, width / 2.0)
    ctx.items.append("\n".join([
        "  (fp_line",
        f"    (start {fmt(x1)} {fmt(y1)})",
        f"    (end {fmt(x2)} {fmt(y2)})",
        f"    (stroke (width {fmt(width)}) (type solid))",
        f'    (layer "{layer}")',
        f'    (uuid "{ctx.next_uuid("line")}")',
        "  )",
    ]))


def render_pcb_arc(sub: bytes, ctx: FootprintContext, mech_map: Dict[int, str]) -> None:
    if len(sub) < 45:
        return
    layer_id = sub[0]
    cx_u, cy_u, r_u = struct.unpack_from("<iii", sub, 13)
    start_deg, end_deg = struct.unpack_from("<dd", sub, 25)
    w_u = struct.unpack_from("<i", sub, 41)[0]
    r = abs(to_mm(r_u))
    if r < 1e-4:
        return
    width = max(0.01, abs(to_mm(w_u)))
    layer = map_layer_id(layer_id, mech_map)
    cx_a, cy_a = to_mm(cx_u), to_mm(cy_u)
    cx_k, cy_k = cx_a, -cy_a
    ctx.bbox.include(cx_k, cy_k, r + width / 2.0)
    sweep = (end_deg - start_deg) % 360.0
    if abs(sweep) < 1e-3 or abs(sweep - 360.0) < 1e-3:
        ctx.items.append("\n".join([
            "  (fp_circle",
            f"    (center {fmt(cx_k)} {fmt(cy_k)})",
            f"    (end {fmt(cx_k)} {fmt(cy_k - r)})",
            f"    (stroke (width {fmt(width)}) (type solid))",
            "    (fill no)",
            f'    (layer "{layer}")',
            f'    (uuid "{ctx.next_uuid("circle")}")',
            "  )",
        ]))
        return
    mid_deg = start_deg + sweep / 2.0
    a1, am, a2 = map(math.radians, (start_deg, mid_deg, end_deg))
    sx, sy = cx_a + r * math.cos(a1), -(cy_a + r * math.sin(a1))
    mx, my = cx_a + r * math.cos(am), -(cy_a + r * math.sin(am))
    ex, ey = cx_a + r * math.cos(a2), -(cy_a + r * math.sin(a2))
    ctx.items.append("\n".join([
        "  (fp_arc",
        f"    (start {fmt(sx)} {fmt(sy)})",
        f"    (mid {fmt(mx)} {fmt(my)})",
        f"    (end {fmt(ex)} {fmt(ey)})",
        f"    (stroke (width {fmt(width)}) (type solid))",
        f'    (layer "{layer}")',
        f'    (uuid "{ctx.next_uuid("arc")}")',
        "  )",
    ]))


def render_fill(sub: bytes, ctx: FootprintContext, mech_map: Dict[int, str]) -> None:
    if len(sub) < 37:
        return
    layer_id = sub[0]
    x1_u, y1_u, x2_u, y2_u = struct.unpack_from("<iiii", sub, 13)
    rot_deg = struct.unpack_from("<d", sub, 29)[0]
    x1, y1 = to_mm(x1_u), to_mm(y1_u)
    x2, y2 = to_mm(x2_u), to_mm(y2_u)
    cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
    hx, hy = abs(x2 - x1) / 2.0, abs(y2 - y1) / 2.0
    rad = math.radians(rot_deg)
    cos_a, sin_a = math.cos(rad), math.sin(rad)
    corners_kicad: List[Tuple[float, float]] = []
    for dx, dy in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)):
        rx = cx + dx * cos_a - dy * sin_a
        ry = cy + dx * sin_a + dy * cos_a
        kx, ky = rx, -ry
        ctx.bbox.include(kx, ky)
        corners_kicad.append((kx, ky))
    layer = map_layer_id(layer_id, mech_map)
    pts_str = " ".join(f"(xy {fmt(x)} {fmt(y)})" for x, y in corners_kicad)
    ctx.items.append("\n".join([
        "  (fp_poly",
        f"    (pts {pts_str})",
        "    (stroke (width 0) (type solid))",
        "    (fill yes)",
        f'    (layer "{layer}")',
        f'    (uuid "{ctx.next_uuid("fill")}")',
        "  )",
    ]))


def render_region(
    sub: bytes,
    ctx: FootprintContext,
    mech_map: Dict[int, str],
    fallback_encoding: str,
) -> None:
    if len(sub) < 26:
        return
    layer_id = sub[0]
    param_len = struct.unpack_from("<I", sub, 18)[0]
    param_end = 22 + param_len
    if param_end + 4 > len(sub):
        return
    params = parse_pipe_params(sub[22:param_end], fallback_encoding)
    kind = int(params.get("KIND", "0") or 0)
    is_keepout = params.get("ISKEEPOUT", "").upper() in ("TRUE", "T", "1")
    if kind in (1, 3):
        return
    vcount = struct.unpack_from("<I", sub, param_end)[0]
    pos = param_end + 4
    rem = len(sub) - pos
    if vcount < 3 or rem < vcount * 8:
        return
    pts_kicad: List[Tuple[float, float]] = []
    used_double = False
    if rem >= vcount * 16:
        cand: List[Tuple[float, float]] = []
        valid_double = True
        for i in range(vcount):
            vx, vy = struct.unpack_from("<dd", sub, pos + i * 16)
            if not (math.isfinite(vx) and math.isfinite(vy)):
                valid_double = False
                break
            if (vx != 0.0 and (abs(vx) < 1e-2 or abs(vx) > 1e11)) or (
                vy != 0.0 and (abs(vy) < 1e-2 or abs(vy) > 1e11)
            ):
                valid_double = False
                break
            cand.append(to_kicad_xy(vx, vy))
        if valid_double:
            pts_kicad = cand
            used_double = True
    if not used_double:
        for i in range(vcount):
            vx, vy = struct.unpack_from("<ii", sub, pos + i * 8)
            pts_kicad.append(to_kicad_xy(vx, vy))
    if len(pts_kicad) < 3:
        return
    for kx, ky in pts_kicad:
        ctx.bbox.include(kx, ky)
    if kind == 2:
        layer, fill_mode, stroke_w = "Edge.Cuts", "no", 0.1
    elif is_keepout:
        layer, fill_mode, stroke_w = "Margin", "no", 0.1
    else:
        layer = map_v7_layer(params.get("V7_LAYER"), layer_id, mech_map)
        fill_mode, stroke_w = "yes", 0.0
    pts_str = " ".join(f"(xy {fmt(x)} {fmt(y)})" for x, y in pts_kicad)
    ctx.items.append("\n".join([
        "  (fp_poly",
        f"    (pts {pts_str})",
        f"    (stroke (width {fmt(stroke_w)}) (type solid))",
        f"    (fill {fill_mode})",
        f'    (layer "{layer}")',
        f'    (uuid "{ctx.next_uuid("region")}")',
        "  )",
    ]))


def render_text(
    subs: List[bytes],
    ctx: FootprintContext,
    mech_map: Dict[int, str],
    widestrings: Dict[int, str],
    fallback_encoding: str,
) -> None:
    sub0, sub1 = subs[0], subs[1]
    if len(sub0) < 25:
        return
    layer_id = sub0[0]
    x_u, y_u, h_u = struct.unpack_from("<iii", sub0, 13)
    rot_deg = struct.unpack_from("<d", sub0, 27)[0] if len(sub0) >= 35 else 0.0
    is_mirrored = bool(sub0[35]) if len(sub0) >= 36 else False
    stroke_w_u = struct.unpack_from("<i", sub0, 36)[0] if len(sub0) >= 40 else 0
    text = decode_sub_string(sub1, fallback_encoding, expect_pascal=False).strip()
    if len(sub0) >= 127 and widestrings:
        ws_idx = struct.unpack_from("<i", sub0, 123)[0]
        if ws_idx in widestrings and widestrings[ws_idx].strip():
            text = widestrings[ws_idx].strip()
    if not text or text.lower() in (".designator", ".comment"):
        return
    x, y = to_kicad_xy(x_u, y_u)
    height = max(0.4, min(20.0, abs(to_mm(h_u))))
    thickness = max(0.08, abs(to_mm(stroke_w_u))) if stroke_w_u > 0 else max(0.1, height * 0.15)
    angle = norm_angle(rot_deg)
    layer = map_layer_id(layer_id, mech_map)
    just_tokens = ["left", "bottom"]
    if is_mirrored or layer.startswith("B."):
        just_tokens.append("mirror")
    ctx.bbox.include(x, y)
    ctx.items.append("\n".join([
        f'  (fp_text user "{escape_sexpr(text)}"',
        f"    (at {fmt(x)} {fmt(y)} {fmt(angle)})",
        f'    (layer "{layer}")',
        f'    (uuid "{ctx.next_uuid("text")}")',
        f"    (effects (font (size {fmt(height)} {fmt(height)}) (thickness {fmt(thickness)})) (justify {' '.join(just_tokens)}))",
        "  )",
    ]))


def render_via(sub: bytes, ctx: FootprintContext) -> None:
    if len(sub) < 31:
        return
    x_u, y_u, diam_u, hole_u = struct.unpack_from("<iiii", sub, 13)
    x, y = to_kicad_xy(x_u, y_u)
    diam = max(0.1, abs(to_mm(diam_u)))
    hole = max(0.05, abs(to_mm(hole_u)))
    ctx.bbox.include(x, y, diam / 2.0)
    ctx.items.append("\n".join([
        '  (pad "" thru_hole circle',
        f"    (at {fmt(x)} {fmt(y)})",
        f"    (size {fmt(diam)} {fmt(diam)})",
        f"    (drill {fmt(hole)})",
        '    (layers "*.Cu" "*.Mask")',
        f'    (uuid "{ctx.next_uuid("via")}")',
        "  )",
    ]))


def render_pad(subs: List[bytes], ctx: FootprintContext, fallback_encoding: str) -> None:
    sub0, sub4, sub5 = subs[0], subs[4], subs[5]
    if len(sub4) < 52:
        return
    pad_name = decode_sub_string(sub0, fallback_encoding, expect_pascal=True).strip()
    layer_id = sub4[0]
    (
        x_u, y_u, sx_top_u, sy_top_u,
        _sx_mid_u, _sy_mid_u, sx_bot_u, sy_bot_u, hole_u,
    ) = struct.unpack_from("<iiiiiiiii", sub4, 13)
    shape_top, _shape_mid, shape_bot = struct.unpack_from("<BBB", sub4, 49)
    rot_deg = struct.unpack_from("<d", sub4, 52)[0] if len(sub4) >= 60 else 0.0
    is_plated = bool(sub4[60]) if len(sub4) >= 61 else True

    solder_mask_margin: Optional[float] = None
    if len(sub4) >= 88 and sub4[87] == 2:
        sm_raw = struct.unpack_from("<i", sub4, 75)[0]
        sm_mm = to_mm(sm_raw)
        if -1.0 <= sm_mm <= 2.0 and abs(sm_mm) > 1e-5:
            solder_mask_margin = sm_mm

    x, y = to_kicad_xy(x_u, y_u)
    angle = norm_angle(rot_deg)
    if layer_id == 32 and sx_bot_u > 0 and sy_bot_u > 0:
        sx, sy, alt_shape, stack_idx = abs(to_mm(sx_bot_u)), abs(to_mm(sy_bot_u)), shape_bot, 31
    else:
        sx, sy, alt_shape, stack_idx = abs(to_mm(sx_top_u)), abs(to_mm(sy_top_u)), shape_top, 0
    hole = abs(to_mm(hole_u))

    slot_len = 0.0
    slot_rot = 0.0
    corner_pct = 0
    if len(sub5) >= 275:
        hole_shape = sub5[262]
        slot_raw = struct.unpack_from("<i", sub5, 263)[0]
        slot_rot_raw = struct.unpack_from("<d", sub5, 267)[0]
        cand_slot = abs(to_mm(slot_raw))
        if hole_shape == 2 and hole > 1e-4 and hole < cand_slot < 200.0:
            slot_len = cand_slot
            slot_rot = slot_rot_raw

    if len(sub5) >= 596:
        ext_shape = sub5[532 + stack_idx]
        pct = sub5[564 + stack_idx]
        if ext_shape == 9 or (sub5[531] == 1 and ext_shape == 1) or alt_shape == 9:
            alt_shape = 9
            if 1 <= pct <= 100:
                corner_pct = pct

    if hole > 1e-4 or layer_id == 74:
        if is_plated:
            pad_type = "thru_hole"
            layers_str = '"*.Cu" "*.Mask"'
            ctx.has_th = True
        else:
            pad_type = "np_thru_hole"
            layers_str = '"*.Cu" "*.Mask"'
            pad_name = ""
            sx = max(sx, hole)
            sy = max(sy, hole)
    else:
        pad_type = "smd"
        ctx.has_smd = True
        layers_str = '"B.Cu" "B.Mask" "B.Paste"' if layer_id == 32 else '"F.Cu" "F.Mask" "F.Paste"'

    sx = max(sx, 0.05)
    sy = max(sy, 0.05)
    extra_lines: List[str] = []
    if alt_shape == 1:
        pad_shape = "circle" if abs(sx - sy) < 1e-4 else "oval"
    elif alt_shape == 2:
        pad_shape = "rect"
    elif alt_shape == 3:
        pad_shape = "roundrect"
        extra_lines.append("    (roundrect_rratio 0)")
        extra_lines.append("    (chamfer_ratio 0.2929)")
        extra_lines.append("    (chamfer top_left top_right bottom_left bottom_right)")
    elif alt_shape == 9:
        pad_shape = "roundrect"
        rratio = (corner_pct / 200.0) if corner_pct > 0 else 0.25
        rratio = max(0.01, min(0.5, rratio))
        extra_lines.append(f"    (roundrect_rratio {fmt(rratio)})")
    else:
        pad_shape = "rect"

    if solder_mask_margin is not None:
        extra_lines.append(f"    (solder_mask_margin {fmt(solder_mask_margin)})")

    drill_line = ""
    if hole > 1e-4:
        if slot_len > hole:
            rel_rot = (slot_rot - rot_deg) % 180.0
            dx, dy = (hole, slot_len) if 45.0 <= rel_rot <= 135.0 else (slot_len, hole)
            drill_line = f"    (drill oval {fmt(dx)} {fmt(dy)})"
        else:
            drill_line = f"    (drill {fmt(hole)})"

    ctx.bbox.include(x, y, max(sx, sy) / 2.0)
    lines = [
        f'  (pad "{escape_sexpr(pad_name)}" {pad_type} {pad_shape}',
        f"    (at {fmt(x)} {fmt(y)} {fmt(angle)})",
        f"    (size {fmt(sx)} {fmt(sy)})",
    ]
    if drill_line:
        lines.append(drill_line)
    lines.append(f"    (layers {layers_str})")
    lines.extend(extra_lines)
    lines.append(f'    (uuid "{ctx.next_uuid("pad")}")')
    lines.append("  )")
    ctx.items.append("\n".join(lines))


def render_component_body(
    sub: bytes,
    ctx: FootprintContext,
    embedded_models: Dict[str, EmbeddedModel],
    fallback_encoding: str,
) -> None:
    if not embedded_models or len(sub) < 26:
        return
    param_len = struct.unpack_from("<I", sub, 18)[0]
    param_end = 22 + param_len
    if param_end > len(sub):
        return
    params = parse_pipe_params(sub[22:param_end], fallback_encoding)
    model_id = params.get("MODELID", "").strip().upper()
    if not model_id or model_id not in embedded_models:
        return
    model = embedded_models[model_id]
    embed_name = ctx.register_embedded_model(model)
    off_x = parse_altium_measure_mm(params.get("MODEL.2D.X"))
    off_y = parse_altium_measure_mm(params.get("MODEL.2D.Y"))
    dz_body = parse_altium_measure_mm(params.get("MODEL.3D.DZ"))
    standoff = parse_altium_measure_mm(params.get("STANDOFFHEIGHT"))
    off_z = dz_body if abs(dz_body) > 1e-6 else (standoff if abs(standoff) > 1e-6 else model.dz_mm)
    rx = float(params.get("MODEL.3D.ROTX", model.rotx) or 0.0)
    ry = float(params.get("MODEL.3D.ROTY", model.roty) or 0.0)
    rz = float(params.get("MODEL.3D.ROTZ", model.rotz) or 0.0)
    r2d = float(params.get("MODEL.2D.ROTATION", "0") or 0.0)
    k_rx = norm_angle(-rx)
    k_ry = norm_angle(-ry)
    k_rz = norm_angle(-(rz + r2d))
    ctx.models.append("\n".join([
        f'  (model "kicad-embed://{escape_sexpr(embed_name)}"',
        f"    (offset (xyz {fmt(off_x)} {fmt(off_y)} {fmt(off_z)}))",
        "    (scale (xyz 1 1 1))",
        f"    (rotate (xyz {fmt(k_rx)} {fmt(k_ry)} {fmt(k_rz)}))",
        "  )",
    ]))


def convert_footprint(
    ole: Any,
    storage: str,
    mech_map: Dict[int, str],
    toc_descrs: Dict[str, str],
    embedded_models: Dict[str, EmbeddedModel],
    embed_3d: bool,
    fallback_encoding: str,
) -> Tuple[str, str, int]:
    fp_name = storage
    descr = ""
    if ole.exists([storage, "Parameters"]):
        raw_p = ole.openstream([storage, "Parameters"]).read()
        if len(raw_p) >= 4:
            p_len = struct.unpack_from("<I", raw_p, 0)[0] & 0x00FFFFFF
            p_dict = parse_pipe_params(raw_p[4 : 4 + p_len], fallback_encoding)
            if p_dict.get("PATTERN"):
                fp_name = p_dict["PATTERN"].strip()
            if p_dict.get("DESCRIPTION"):
                descr = p_dict["DESCRIPTION"].strip()
    if not descr and fp_name in toc_descrs:
        descr = toc_descrs[fp_name]

    widestrings = read_widestrings(ole, storage, fallback_encoding)
    data = ole.openstream([storage, "Data"]).read()
    pos = 0
    total = len(data)
    if pos + 4 <= total:
        name_blk_len = struct.unpack_from("<I", data, pos)[0] & 0x00FFFFFF
        pos += 4
        if pos + name_blk_len <= total:
            data_name = decode_sub_string(data[pos : pos + name_blk_len], fallback_encoding, expect_pascal=True)
            if data_name.strip() and fp_name == storage:
                fp_name = data_name.strip()
            pos += name_blk_len

    ctx = FootprintContext(name=fp_name, storage=storage, description=descr)
    while pos < total:
        prim_id = data[pos]
        pos += 1
        if prim_id == 0:
            break
        sub_count = PRIMITIVE_SUBRECORDS.get(prim_id)
        if sub_count is None:
            break
        subs: List[bytes] = []
        truncated = False
        for _ in range(sub_count):
            if pos + 4 > total:
                truncated = True
                break
            sub_len = struct.unpack_from("<I", data, pos)[0] & 0x00FFFFFF
            pos += 4
            if pos + sub_len > total:
                truncated = True
                break
            subs.append(data[pos : pos + sub_len])
            pos += sub_len
        if truncated:
            break
        if prim_id == 0x01:
            render_pcb_arc(subs[0], ctx, mech_map)
        elif prim_id == 0x02:
            render_pad(subs, ctx, fallback_encoding)
        elif prim_id == 0x03:
            render_via(subs[0], ctx)
        elif prim_id == 0x04:
            render_track(subs[0], ctx, mech_map)
        elif prim_id == 0x05:
            render_text(subs, ctx, mech_map, widestrings, fallback_encoding)
        elif prim_id == 0x06:
            render_fill(subs[0], ctx, mech_map)
        elif prim_id == 0x0B:
            render_region(subs[0], ctx, mech_map, fallback_encoding)
        elif prim_id == 0x0C and embed_3d:
            render_component_body(subs[0], ctx, embedded_models, fallback_encoding)

    if ctx.bbox.valid:
        ref_y = ctx.bbox.min_y - 1.27
        val_y = ctx.bbox.max_y + 1.27
    else:
        ref_y, val_y = -2.0, 2.0

    attr_line = "  (attr through_hole)" if ctx.has_th else ("  (attr smd)" if ctx.has_smd else "")
    lines = [
        f'(footprint "{escape_sexpr(fp_name)}"',
        "  (version 20260206)",
        '  (generator "pcblib2kicad10")',
        '  (generator_version "10.0")',
        '  (layer "F.Cu")',
    ]
    if descr:
        lines.append(f'  (descr "{escape_sexpr(descr)}")')
    lines.extend([
        '  (property "Reference" "REF**"',
        f"    (at 0 {fmt(ref_y)} 0)",
        '    (layer "F.SilkS")',
        f'    (uuid "{det_uuid(fp_name + ":prop:Reference")}")',
        "    (effects (font (size 1 1) (thickness 0.15)))",
        "  )",
        f'  (property "Value" "{escape_sexpr(fp_name)}"',
        f"    (at 0 {fmt(val_y)} 0)",
        '    (layer "F.Fab")',
        f'    (uuid "{det_uuid(fp_name + ":prop:Value")}")',
        "    (effects (font (size 1 1) (thickness 0.15)))",
        "  )",
        '  (property "Datasheet" ""',
        "    (at 0 0 0)",
        '    (layer "F.Fab")',
        "    (hide yes)",
        f'    (uuid "{det_uuid(fp_name + ":prop:Datasheet")}")',
        "    (effects (font (size 1 1) (thickness 0.15)))",
        "  )",
        f'  (property "Description" "{escape_sexpr(descr)}"',
        "    (at 0 0 0)",
        '    (layer "F.Fab")',
        "    (hide yes)",
        f'    (uuid "{det_uuid(fp_name + ":prop:Description")}")',
        "    (effects (font (size 1 1) (thickness 0.15)))",
        "  )",
    ])
    if attr_line:
        lines.append(attr_line)
    lines.append("  (duplicate_pad_numbers_are_jumpers no)")
    lines.extend(ctx.items)
    lines.append("  (embedded_fonts no)")
    if embed_3d:
        embed_block = render_embedded_files_block(ctx)
        if embed_block:
            lines.append(embed_block)
        lines.extend(ctx.models)
    lines.append(")")
    return fp_name, "\n".join(lines) + "\n", len(ctx.embedded_by_id)


def parse_mech_map_arg(spec: Optional[str]) -> Dict[int, str]:
    overrides: Dict[int, str] = {}
    if not spec:
        return overrides
    for token in spec.split(","):
        if "=" not in token:
            continue
        k, v = token.split("=", 1)
        k, v = k.strip(), v.strip()
        if k.isdigit() and v:
            overrides[int(k)] = v
    return overrides


def convert_pcblib_to_kicad10(
    input_path: Path,
    output_pretty: Path,
    embed_3d: bool = True,
    mech_overrides: Optional[Dict[int, str]] = None,
    fallback_encoding: str = "cp1251",
    progress_cb: Optional[Callable[[int, int, str], None]] = None,
    pause_event: Optional[threading.Event] = None,
    cancel_event: Optional[threading.Event] = None,
) -> Tuple[int, int]:
    if not HAS_OLEFILE or olefile is None:
        raise RuntimeError("Пакет 'olefile' не установлен. Установите: pip install -r requirements.txt")
    if not olefile.isOleFile(input_path):
        raise ValueError(f"Файл '{input_path}' не является OLE2-контейнером Altium .PcbLib")
    if embed_3d and _zstandard is None and _stdlib_zstd is None:
        raise RuntimeError("Для сжатия 3D-моделей установите пакет: pip install zstandard")

    output_pretty.mkdir(parents=True, exist_ok=True)
    used_filenames: set = set()
    fp_count = 0
    embedded_count = 0

    with olefile.OleFileIO(input_path) as ole:
        mech_map = parse_mech_layer_map(ole, fallback_encoding, mech_overrides)
        toc_descrs = read_toc_descriptions(ole, fallback_encoding)
        embedded_models = extract_embedded_models(ole, fallback_encoding) if embed_3d else {}

        storages: List[str] = []
        seen: set = set()
        for entry in ole.listdir(streams=True, storages=False):
            if len(entry) == 2 and entry[1].lower() == "data":
                top = entry[0]
                if top.lower() not in SYSTEM_STORAGES and top.lower() not in seen:
                    seen.add(top.lower())
                    storages.append(top)

        total = max(1, len(storages))
        for idx, storage in enumerate(storages, start=1):
            if pause_event is not None:
                pause_event.wait()
            if cancel_event is not None and cancel_event.is_set():
                return fp_count, embedded_count
            fp_name, mod_content, n_emb = convert_footprint(
                ole=ole,
                storage=storage,
                mech_map=mech_map,
                toc_descrs=toc_descrs,
                embedded_models=embedded_models,
                embed_3d=embed_3d,
                fallback_encoding=fallback_encoding,
            )
            base_fn = sanitize_filename(fp_name)
            fn = base_fn
            suffix = 2
            while fn.lower() in used_filenames:
                fn = f"{base_fn}_{suffix}"
                suffix += 1
            used_filenames.add(fn.lower())
            (output_pretty / f"{fn}.kicad_mod").write_text(mod_content, encoding="utf-8")
            fp_count += 1
            embedded_count += n_emb
            if progress_cb is not None:
                progress_cb(idx, total, fp_name)

    return fp_count, embedded_count


# ===========================================================================
# PART 3: Cockpit GUI (Styled after VRXFILE-FILE-TAPE.py)
# ===========================================================================

FILE_EXT_COLORS_DARK: Dict[str, str] = {
    "dir": "#38BDF8",
    "schlib": "#4ADE80",
    "pcblib": "#FACC15",
    "kicad_sym": "#67E8F9",
    "pretty": "#C084FC",
    "kicad_mod": "#FB923C",
}

FILE_EXT_COLORS_LIGHT: Dict[str, str] = {
    "dir": "#0369A1",
    "schlib": "#15803D",
    "pcblib": "#A16207",
    "kicad_sym": "#0E7490",
    "pretty": "#7E22CE",
    "kicad_mod": "#C2410C",
}


_TK_TOPLEVEL_BASE = tk.Toplevel if HAS_TK else object


class ConversionDialog(_TK_TOPLEVEL_BASE):
    """Modal progress dialog matching VRXFILE-FILE-TAPE.py TransferDialog."""

    def __init__(
        self,
        parent: tk.Tk,
        lang: str,
        title: str,
        subtitle: str,
        worker_fn: Callable[["ConversionDialog"], None],
    ) -> None:
        super().__init__(parent)
        self.lang = lang
        self.worker_fn = worker_fn
        self.t = TRANSLATIONS[lang]

        self.title(title)
        self.configure(bg=COLORS["bg"])
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.geometry("580x360")

        self.pause_event = threading.Event()
        self.pause_event.set()
        self.cancel_event = threading.Event()
        self.started = False
        self.finished = False

        frame = tk.Frame(
            self,
            bg=COLORS["panel_bg"],
            highlightbackground=COLORS["border"],
            highlightthickness=2,
            padx=16,
            pady=14,
        )
        frame.pack(fill="both", expand=True, padx=8, pady=8)

        tk.Label(
            frame,
            text=title,
            bg=COLORS["panel_bg"],
            fg=COLORS["accent"],
            font=("Segoe UI", 11, "bold"),
            anchor="w",
        ).pack(fill="x")

        tk.Label(
            frame,
            text=subtitle,
            bg=COLORS["panel_bg"],
            fg=COLORS["text_dim"],
            font=("Consolas", 9),
            anchor="w",
        ).pack(fill="x", pady=(4, 8))

        self.lbl_status = tk.Label(
            frame,
            text=self.t["st_idle"],
            bg=COLORS["lcd_bg"],
            fg=COLORS["text"],
            font=("Consolas", 9),
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            anchor="w",
            padx=8,
            pady=6,
        )
        self.lbl_status.pack(fill="x", pady=(0, 8))

        self.log_box = tk.Text(
            frame,
            height=6,
            bg=COLORS["dial_bg"],
            fg=COLORS["text_dim"],
            font=("Consolas", 8),
            relief="flat",
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            state="disabled",
        )
        self.log_box.pack(fill="both", expand=True, pady=(0, 8))

        self.progress_var = tk.DoubleVar(value=0.0)
        self.progress_bar = ttk.Progressbar(
            frame,
            orient="horizontal",
            mode="determinate",
            maximum=100.0,
            variable=self.progress_var,
        )
        self.progress_bar.pack(fill="x", pady=(0, 4))

        self.lbl_pct = tk.Label(
            frame,
            text="0.0%",
            bg=COLORS["panel_bg"],
            fg=COLORS["accent"],
            font=("Consolas", 10, "bold"),
            anchor="e",
        )
        self.lbl_pct.pack(fill="x", pady=(0, 10))

        btn_row = tk.Frame(frame, bg=COLORS["panel_bg"])
        btn_row.pack(fill="x", side="bottom")

        self.btn_start = tk.Button(
            btn_row,
            text=self.t["btn_start"],
            command=self.on_start_or_resume,
            bg=COLORS["about_bg"],
            fg=COLORS["on_accent"],
            activebackground=COLORS["about_act"],
            activeforeground=COLORS["on_accent"],
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=16,
            pady=5,
            cursor="hand2",
        )
        self.btn_start.pack(side="left", padx=(0, 6))

        self.btn_pause = tk.Button(
            btn_row,
            text=self.t["btn_pause"],
            command=self.on_pause,
            state="disabled",
            bg=COLORS["graph_bg"],
            fg=COLORS["on_accent"],
            activebackground=COLORS["graph_act"],
            activeforeground=COLORS["on_accent"],
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=16,
            pady=5,
            cursor="hand2",
        )
        self.btn_pause.pack(side="left", padx=6)

        self.btn_cancel = tk.Button(
            btn_row,
            text=self.t["btn_cancel"],
            command=self.on_cancel,
            bg=COLORS["danger_bg"],
            fg=COLORS["on_accent"],
            activebackground=COLORS["danger_act"],
            activeforeground=COLORS["on_accent"],
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=16,
            pady=5,
            cursor="hand2",
        )
        self.btn_cancel.pack(side="right")

        self.protocol("WM_DELETE_WINDOW", self.on_cancel)

    def append_log(self, line: str) -> None:
        def _apply() -> None:
            if not self.winfo_exists():
                return
            self.log_box.config(state="normal")
            self.log_box.insert("end", line + "\n")
            self.log_box.see("end")
            self.log_box.config(state="disabled")
        self.after(0, _apply)

    def update_progress(self, pct: float, status_text: str) -> None:
        def _apply() -> None:
            if not self.winfo_exists():
                return
            clamped = max(0.0, min(100.0, pct))
            self.progress_var.set(clamped)
            self.lbl_pct.config(text=f"{clamped:.1f}%")
            self.lbl_status.config(text=status_text)
        self.after(0, _apply)

    def mark_complete(self, msg: str, is_error: bool = False) -> None:
        def _apply() -> None:
            if not self.winfo_exists():
                return
            self.finished = True
            if not is_error:
                self.progress_var.set(100.0)
                self.lbl_pct.config(text="100.0%")
            self.lbl_status.config(text=msg, fg=COLORS["danger"] if is_error else COLORS["success_text"])
            self.btn_start.config(state="disabled")
            self.btn_pause.config(state="disabled")
            self.btn_cancel.config(text=self.t["btn_close"], bg=COLORS["accent_dark"])
        self.after(0, _apply)

    def on_start_or_resume(self) -> None:
        if not self.started:
            self.started = True
            self.pause_event.set()
            self.btn_start.config(state="disabled")
            self.btn_pause.config(state="normal")
            self.lbl_status.config(text=self.t["st_running"])
            threading.Thread(target=self.worker_fn, args=(self,), daemon=True).start()
        else:
            self.pause_event.set()
            self.btn_start.config(state="disabled")
            self.btn_pause.config(state="normal")

    def on_pause(self) -> None:
        if self.started and not self.finished:
            self.pause_event.clear()
            self.btn_pause.config(state="disabled")
            self.btn_start.config(text=self.t["btn_resume"], state="normal")
            self.lbl_status.config(text=self.t["st_paused"])

    def on_cancel(self) -> None:
        self.cancel_event.set()
        self.pause_event.set()
        self.destroy()


class AltiumToKiCadApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.lang = "ru"
        self.theme = "dark"
        COLORS.update(THEMES[self.theme])

        self.src_dir = os.path.expanduser("~")
        self.dst_dir = os.path.join(self.src_dir, "KiCad10_Output")
        self.active_pane = "src"
        self.filter_mode = "all"  # 'all' | 'schlib' | 'pcblib'
        self.embed_3d = True

        self.encoding_var = tk.StringVar(value="cp1251")
        self.mech_map_var = tk.StringVar(value="13=F.Fab,14=B.Fab,15=F.CrtYd,16=B.CrtYd")
        self.theme_var = tk.StringVar(value=THEME_NAMES[self.lang][self.theme])
        self.lang_var = tk.StringVar(value=LANG_LABELS[self.lang])

        self._about_win: Optional[tk.Toplevel] = None
        self._info_win: Optional[tk.Toplevel] = None
        self.converted_meta: Dict[str, str] = {}

        self.root.title(TRANSLATIONS[self.lang]["window_title"])
        self.root.geometry("1180x700")
        self.root.minsize(960, 580)
        self.root.configure(bg=COLORS["bg"])

        self._style = ttk.Style(self.root)
        self._build_header()
        self._build_controls_bar()
        self._build_dual_panes()
        self._build_action_bar()
        self._build_status_bar()
        self._apply_theme()
        self._refresh_src_pane()
        self._refresh_dst_pane()

        self.root.bind("<F5>", lambda _e: self.on_convert_selected())

    def _build_header(self) -> None:
        t = TRANSLATIONS[self.lang]
        self.header = tk.Frame(
            self.root,
            bg=COLORS["bg"],
            height=46,
            highlightbackground=COLORS["border"],
            highlightthickness=1,
        )
        self.header.pack(fill="x", side="top", padx=6, pady=(6, 4))
        self.header.pack_propagate(False)

        self.lbl_title = tk.Label(
            self.header,
            text=t["header_title"],
            bg=COLORS["bg"],
            fg=COLORS["accent"],
            font=("Segoe UI", 12, "bold"),
            padx=10,
        )
        self.lbl_title.pack(side="left", fill="y")

        self.hdr_controls = tk.Frame(self.header, bg=COLORS["bg"])
        self.hdr_controls.pack(side="right", padx=8, pady=6)

        self.btn_exit = tk.Button(
            self.hdr_controls,
            text=t["btn_exit"],
            command=self.root.destroy,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            bd=0,
            highlightthickness=1,
            padx=10,
            pady=3,
            cursor="hand2",
        )
        self.btn_exit.pack(side="right", padx=(4, 0))

        self.btn_about = tk.Button(
            self.hdr_controls,
            text=t["btn_about"],
            command=self.open_about,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            bd=0,
            highlightthickness=1,
            padx=10,
            pady=3,
            cursor="hand2",
        )
        self.btn_about.pack(side="right", padx=3)

        self.cmb_lang = ttk.Combobox(
            self.hdr_controls,
            textvariable=self.lang_var,
            values=[LANG_LABELS[k] for k in LANG_LIST],
            state="readonly",
            width=14,
        )
        self.cmb_lang.pack(side="right", padx=3)
        self.cmb_lang.bind("<<ComboboxSelected>>", self.on_language_selected)

        self.lbl_lang = tk.Label(
            self.hdr_controls,
            text=t["lbl_lang"],
            bg=COLORS["bg"],
            fg=COLORS["text_dim"],
            font=("Segoe UI", 9, "bold"),
        )
        self.lbl_lang.pack(side="right", padx=(4, 2))

        self.cmb_theme = ttk.Combobox(
            self.hdr_controls,
            textvariable=self.theme_var,
            values=[THEME_NAMES[self.lang][k] for k in THEME_LIST],
            state="readonly",
            width=20,
        )
        self.cmb_theme.pack(side="right", padx=3)
        self.cmb_theme.bind("<<ComboboxSelected>>", self.on_theme_selected)

        self.lbl_theme = tk.Label(
            self.hdr_controls,
            text=t["lbl_theme"],
            bg=COLORS["bg"],
            fg=COLORS["text_dim"],
            font=("Segoe UI", 9, "bold"),
        )
        self.lbl_theme.pack(side="right", padx=(4, 2))

    def _build_controls_bar(self) -> None:
        t = TRANSLATIONS[self.lang]
        self.ctrl_frame = tk.Frame(
            self.root,
            bg=COLORS["panel_bg"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=10,
            pady=8,
        )
        self.ctrl_frame.pack(fill="x", padx=6, pady=(0, 4))

        # Row 1: Filter Mode Buttons + Encoding + Info button
        row1 = tk.Frame(self.ctrl_frame, bg=COLORS["panel_bg"])
        row1.pack(fill="x", pady=(0, 6))
        self.ctrl_row1 = row1

        self.lbl_filter = tk.Label(row1, text=t["lbl_filter"], font=("Segoe UI", 9, "bold"))
        self.lbl_filter.pack(side="left", padx=(0, 6))

        self.btn_filter_all = tk.Button(
            row1, text=t["filter_all"], command=lambda: self._set_filter("all"),
            font=("Segoe UI", 9, "bold"), relief="flat", bd=0, highlightthickness=1, padx=10, pady=2, cursor="hand2",
        )
        self.btn_filter_all.pack(side="left", padx=(0, 2))

        self.btn_filter_sch = tk.Button(
            row1, text=t["filter_schlib"], command=lambda: self._set_filter("schlib"),
            font=("Segoe UI", 9, "bold"), relief="flat", bd=0, highlightthickness=1, padx=10, pady=2, cursor="hand2",
        )
        self.btn_filter_sch.pack(side="left", padx=(0, 2))

        self.btn_filter_pcb = tk.Button(
            row1, text=t["filter_pcblib"], command=lambda: self._set_filter("pcblib"),
            font=("Segoe UI", 9, "bold"), relief="flat", bd=0, highlightthickness=1, padx=10, pady=2, cursor="hand2",
        )
        self.btn_filter_pcb.pack(side="left", padx=(0, 16))

        self.lbl_encoding = tk.Label(row1, text=t["lbl_encoding"], font=("Segoe UI", 9, "bold"))
        self.lbl_encoding.pack(side="left", padx=(0, 6))
        self.cmb_encoding = ttk.Combobox(row1, textvariable=self.encoding_var, values=ENCODING_LIST, state="readonly", width=10)
        self.cmb_encoding.pack(side="left", padx=(0, 12))

        self.btn_info = tk.Button(
            row1,
            text=t["btn_info"],
            command=self.open_info_dialog,
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            bd=0,
            highlightthickness=1,
            padx=10,
            pady=2,
            cursor="hand2",
        )
        self.btn_info.pack(side="right")

        # Row 2: 3D STEP Embedding Toggle Switch + Mechanical Layer Map input
        row2 = tk.Frame(self.ctrl_frame, bg=COLORS["panel_bg"])
        row2.pack(fill="x")
        self.ctrl_row2 = row2

        self.embed3d_canvas = tk.Canvas(row2, width=36, height=18, highlightthickness=0, bd=0, cursor="hand2")
        self.embed3d_canvas.pack(side="left", padx=(0, 6))
        self.embed3d_canvas.bind("<Button-1>", lambda _e: self.toggle_embed_3d())

        self.lbl_embed_3d = tk.Label(row2, text=t["lbl_embed_3d"], font=("Segoe UI", 9, "bold"), cursor="hand2")
        self.lbl_embed_3d.pack(side="left", padx=(0, 18))
        self.lbl_embed_3d.bind("<Button-1>", lambda _e: self.toggle_embed_3d())

        self.lbl_mech_map = tk.Label(row2, text=t["lbl_mech_map"], font=("Segoe UI", 9, "bold"))
        self.lbl_mech_map.pack(side="left", padx=(0, 6))

        self.ent_mech_map = tk.Entry(
            row2,
            textvariable=self.mech_map_var,
            font=("Consolas", 9),
            relief="flat",
            highlightthickness=1,
            width=42,
        )
        self.ent_mech_map.pack(side="left", fill="x", expand=True)

    def _build_dual_panes(self) -> None:
        t = TRANSLATIONS[self.lang]
        self.panes_container = tk.Frame(self.root, bg=COLORS["bg"])
        self.panes_container.pack(fill="both", expand=True, padx=6, pady=(0, 4))
        self.panes_container.grid_columnconfigure(0, weight=1, uniform="pane")
        self.panes_container.grid_columnconfigure(1, weight=1, uniform="pane")
        self.panes_container.grid_rowconfigure(0, weight=1)

        # Left Pane: Altium Source Libraries
        self.left_pane = tk.Frame(self.panes_container, highlightthickness=1, bd=0)
        self.left_pane.grid(row=0, column=0, sticky="nsew", padx=(0, 3))

        self.left_hdr = tk.Frame(self.left_pane, height=28)
        self.left_hdr.pack(fill="x")
        self.left_hdr.pack_propagate(False)
        self.lbl_left_title = tk.Label(self.left_hdr, text=t["pane_src"], font=("Segoe UI", 9, "bold"), anchor="w", padx=8)
        self.lbl_left_title.pack(side="left", fill="y")

        self.btn_src_refresh = tk.Button(self.left_hdr, text=t["btn_refresh"], command=self._refresh_src_pane, relief="flat", font=("Segoe UI", 8, "bold"), padx=6, cursor="hand2")
        self.btn_src_refresh.pack(side="right", padx=2, pady=2)
        self.btn_src_up = tk.Button(self.left_hdr, text=t["btn_up"], command=self.go_src_parent, relief="flat", font=("Segoe UI", 8, "bold"), padx=6, cursor="hand2")
        self.btn_src_up.pack(side="right", padx=2, pady=2)
        self.btn_src_browse = tk.Button(self.left_hdr, text=t["btn_browse"], command=self.browse_src_dir, relief="flat", font=("Segoe UI", 8, "bold"), padx=6, cursor="hand2")
        self.btn_src_browse.pack(side="right", padx=2, pady=2)

        self.lbl_src_path = tk.Label(self.left_pane, text=self.src_dir, font=("Consolas", 8), anchor="w", padx=8, pady=3)
        self.lbl_src_path.pack(fill="x")

        self.left_tree_frame = tk.Frame(self.left_pane, bg=COLORS["panel_bg"])
        self.left_tree_frame.pack(fill="both", expand=True, padx=4, pady=4)
        self.left_tree_frame.grid_rowconfigure(0, weight=1)
        self.left_tree_frame.grid_columnconfigure(0, weight=1)

        self.tree_src = ttk.Treeview(self.left_tree_frame, columns=("type", "size", "date"), show="tree headings", selectmode="extended")
        self.tree_src.heading("#0", text=t["col_name"], anchor="w")
        self.tree_src.heading("type", text=t["col_type"], anchor="center")
        self.tree_src.heading("size", text=t["col_size"], anchor="e")
        self.tree_src.heading("date", text=t["col_date"], anchor="e")
        self.tree_src.column("#0", width=230, minwidth=120)
        self.tree_src.column("type", width=75, minwidth=60, anchor="center")
        self.tree_src.column("size", width=85, minwidth=65, anchor="e")
        self.tree_src.column("date", width=120, minwidth=95, anchor="e")

        src_vsb = ttk.Scrollbar(self.left_tree_frame, orient="vertical", command=self.tree_src.yview)
        src_hsb = ttk.Scrollbar(self.left_tree_frame, orient="horizontal", command=self.tree_src.xview)
        self.tree_src.configure(yscrollcommand=src_vsb.set, xscrollcommand=src_hsb.set)
        self.tree_src.grid(row=0, column=0, sticky="nsew")
        src_vsb.grid(row=0, column=1, sticky="ns")
        src_hsb.grid(row=1, column=0, sticky="ew")
        self.tree_src.bind("<<TreeviewSelect>>", lambda _e: self._set_active_pane("src"))
        self.tree_src.bind("<Double-1>", self._on_src_dblclick)

        # Right Pane: KiCad v10 Output Folder
        self.right_pane = tk.Frame(self.panes_container, highlightthickness=1, bd=0)
        self.right_pane.grid(row=0, column=1, sticky="nsew", padx=(3, 0))

        self.right_hdr = tk.Frame(self.right_pane, height=28)
        self.right_hdr.pack(fill="x")
        self.right_hdr.pack_propagate(False)
        self.lbl_right_title = tk.Label(self.right_hdr, text=t["pane_dst"], font=("Segoe UI", 9, "bold"), anchor="w", padx=8)
        self.lbl_right_title.pack(side="left", fill="y")

        self.btn_dst_refresh = tk.Button(self.right_hdr, text=t["btn_refresh"], command=self._refresh_dst_pane, relief="flat", font=("Segoe UI", 8, "bold"), padx=6, cursor="hand2")
        self.btn_dst_refresh.pack(side="right", padx=2, pady=2)
        self.btn_dst_up = tk.Button(self.right_hdr, text=t["btn_up"], command=self.go_dst_parent, relief="flat", font=("Segoe UI", 8, "bold"), padx=6, cursor="hand2")
        self.btn_dst_up.pack(side="right", padx=2, pady=2)
        self.btn_dst_browse = tk.Button(self.right_hdr, text=t["btn_browse"], command=self.browse_dst_dir, relief="flat", font=("Segoe UI", 8, "bold"), padx=6, cursor="hand2")
        self.btn_dst_browse.pack(side="right", padx=2, pady=2)

        self.lbl_dst_path = tk.Label(self.right_pane, text=self.dst_dir, font=("Consolas", 8), anchor="w", padx=8, pady=3)
        self.lbl_dst_path.pack(fill="x")

        self.right_tree_frame = tk.Frame(self.right_pane, bg=COLORS["panel_bg"])
        self.right_tree_frame.pack(fill="both", expand=True, padx=4, pady=4)
        self.right_tree_frame.grid_rowconfigure(0, weight=1)
        self.right_tree_frame.grid_columnconfigure(0, weight=1)

        self.tree_dst = ttk.Treeview(self.right_tree_frame, columns=("format", "items", "size", "date"), show="tree headings", selectmode="browse")
        self.tree_dst.heading("#0", text=t["col_name"], anchor="w")
        self.tree_dst.heading("format", text=t["col_format"], anchor="center")
        self.tree_dst.heading("items", text=t["col_items"], anchor="center")
        self.tree_dst.heading("size", text=t["col_size"], anchor="e")
        self.tree_dst.heading("date", text=t["col_date"], anchor="e")
        self.tree_dst.column("#0", width=190, minwidth=110)
        self.tree_dst.column("format", width=85, minwidth=65, anchor="center")
        self.tree_dst.column("items", width=95, minwidth=70, anchor="center")
        self.tree_dst.column("size", width=75, minwidth=55, anchor="e")
        self.tree_dst.column("date", width=110, minwidth=90, anchor="e")

        dst_vsb = ttk.Scrollbar(self.right_tree_frame, orient="vertical", command=self.tree_dst.yview)
        dst_hsb = ttk.Scrollbar(self.right_tree_frame, orient="horizontal", command=self.tree_dst.xview)
        self.tree_dst.configure(yscrollcommand=dst_vsb.set, xscrollcommand=dst_hsb.set)
        self.tree_dst.grid(row=0, column=0, sticky="nsew")
        dst_vsb.grid(row=0, column=1, sticky="ns")
        dst_hsb.grid(row=1, column=0, sticky="ew")
        self.tree_dst.bind("<<TreeviewSelect>>", lambda _e: self._set_active_pane("dst"))
        self.tree_dst.bind("<Double-1>", self._on_dst_dblclick)

    def _build_action_bar(self) -> None:
        t = TRANSLATIONS[self.lang]
        self.action_bar = tk.Frame(self.root, bg=COLORS["bg"], height=38)
        self.action_bar.pack(fill="x", padx=6, pady=(0, 4))
        self.action_bar.pack_propagate(False)

        self.btn_convert_sel = tk.Button(
            self.action_bar,
            text=t["btn_convert_sel"],
            command=self.on_convert_selected,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            bd=0,
            highlightthickness=1,
            padx=18,
            pady=5,
            cursor="hand2",
        )
        self.btn_convert_sel.pack(side="left", padx=(0, 8), pady=2)

        self.btn_convert_all = tk.Button(
            self.action_bar,
            text=t["btn_convert_all"],
            command=self.on_convert_batch,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            bd=0,
            highlightthickness=1,
            padx=18,
            pady=5,
            cursor="hand2",
        )
        self.btn_convert_all.pack(side="left", padx=4, pady=2)

    def _build_status_bar(self) -> None:
        self.status_bar = tk.Frame(self.root, height=24, highlightthickness=1)
        self.status_bar.pack(fill="x", side="bottom", padx=6, pady=(0, 6))
        self.status_bar.pack_propagate(False)
        self.lbl_status = tk.Label(
            self.status_bar,
            text=TRANSLATIONS[self.lang]["status_ready"],
            font=("Segoe UI", 8),
            anchor="w",
            padx=8,
        )
        self.lbl_status.pack(side="left", fill="y")

    def toggle_embed_3d(self) -> None:
        self.embed_3d = not self.embed_3d
        self._draw_embed3d_switch()

    def _draw_embed3d_switch(self) -> None:
        c = self.embed3d_canvas
        c.config(bg=COLORS["panel_bg"])
        c.delete("all")
        if self.embed_3d:
            c.create_rectangle(1, 1, 35, 17, fill=COLORS["about_bg"], outline=COLORS["about_border"], width=1)
            c.create_rectangle(19, 3, 33, 15, fill=COLORS["on_accent"], outline="")
        else:
            c.create_rectangle(1, 1, 35, 17, fill=COLORS["bar_bg"], outline=COLORS["border"], width=1)
            c.create_rectangle(3, 3, 17, 15, fill=COLORS["text_dim"], outline="")

    def _set_filter(self, mode: str) -> None:
        self.filter_mode = mode
        self._update_filter_buttons_style()
        self._refresh_src_pane()

    def _update_filter_buttons_style(self) -> None:
        for btn, mode in (
            (self.btn_filter_all, "all"),
            (self.btn_filter_sch, "schlib"),
            (self.btn_filter_pcb, "pcblib"),
        ):
            active = self.filter_mode == mode
            btn.config(
                bg=COLORS["accent"] if active else COLORS["lcd_bg"],
                fg=COLORS["on_accent"] if active else COLORS["text_dim"],
                highlightbackground=COLORS["border"],
            )

    def _set_active_pane(self, pane: str) -> None:
        self.active_pane = pane
        if pane == "src":
            self.left_hdr.config(bg=COLORS["accent"])
            self.lbl_left_title.config(bg=COLORS["accent"])
            self.right_hdr.config(bg=COLORS["accent_dark"])
            self.lbl_right_title.config(bg=COLORS["accent_dark"])
        else:
            self.right_hdr.config(bg=COLORS["accent"])
            self.lbl_right_title.config(bg=COLORS["accent"])
            self.left_hdr.config(bg=COLORS["accent_dark"])
            self.lbl_left_title.config(bg=COLORS["accent_dark"])

    @staticmethod
    def _fmt_size(n: int) -> str:
        if n < 1024:
            return f"{n} B"
        if n < 1024 * 1024:
            return f"{n / 1024.0:.1f} KB"
        return f"{n / (1024.0 * 1024.0):.2f} MB"

    def _refresh_src_pane(self) -> None:
        self.tree_src.delete(*self.tree_src.get_children())
        self.lbl_src_path.config(text=self.src_dir)
        try:
            entries = sorted(os.scandir(self.src_dir), key=lambda e: (not e.is_dir(), e.name.lower()))
            for entry in entries:
                try:
                    st = entry.stat()
                    dt = datetime.datetime.fromtimestamp(st.st_mtime).strftime("%d.%m.%Y %H:%M")
                    if entry.is_dir():
                        self.tree_src.insert("", "end", iid=entry.path, text=f"[DIR] {entry.name}", values=("DIR", "<DIR>", dt), tags=("ext_dir",))
                    else:
                        ext = os.path.splitext(entry.name)[1].lower()
                        if ext not in (".schlib", ".pcblib"):
                            continue
                        if self.filter_mode == "schlib" and ext != ".schlib":
                            continue
                        if self.filter_mode == "pcblib" and ext != ".pcblib":
                            continue
                        ftype = "SchLib" if ext == ".schlib" else "PcbLib"
                        tag = "ext_schlib" if ext == ".schlib" else "ext_pcblib"
                        self.tree_src.insert("", "end", iid=entry.path, text=entry.name, values=(ftype, self._fmt_size(st.st_size), dt), tags=(tag,))
                except OSError:
                    continue
        except OSError:
            pass

    def _refresh_dst_pane(self) -> None:
        self.tree_dst.delete(*self.tree_dst.get_children())
        self.lbl_dst_path.config(text=self.dst_dir)
        if not os.path.isdir(self.dst_dir):
            return
        try:
            entries = sorted(os.scandir(self.dst_dir), key=lambda e: (not e.is_dir(), e.name.lower()))
            for entry in entries:
                try:
                    st = entry.stat()
                    dt = datetime.datetime.fromtimestamp(st.st_mtime).strftime("%d.%m.%Y %H:%M")
                    low = entry.name.lower()
                    if entry.is_dir():
                        if low.endswith(".pretty"):
                            mod_cnt = sum(1 for x in os.listdir(entry.path) if x.lower().endswith(".kicad_mod"))
                            meta = self.converted_meta.get(entry.path, f"{mod_cnt} mod")
                            self.tree_dst.insert("", "end", iid=entry.path, text=entry.name, values=(".pretty", meta, "<LIB>", dt), tags=("ext_pretty",))
                        else:
                            self.tree_dst.insert("", "end", iid=entry.path, text=f"[DIR] {entry.name}", values=("DIR", "—", "<DIR>", dt), tags=("ext_dir",))
                    else:
                        if low.endswith(".kicad_sym"):
                            meta = self.converted_meta.get(entry.path, "20251024")
                            self.tree_dst.insert("", "end", iid=entry.path, text=entry.name, values=(".kicad_sym", meta, self._fmt_size(st.st_size), dt), tags=("ext_kicad_sym",))
                        elif low.endswith(".kicad_mod"):
                            self.tree_dst.insert("", "end", iid=entry.path, text=entry.name, values=(".kicad_mod", "20260206", self._fmt_size(st.st_size), dt), tags=("ext_kicad_mod",))
                except OSError:
                    continue
        except OSError:
            pass

    def _on_src_dblclick(self, _event: Any) -> None:
        sel = self.tree_src.selection()
        if not sel:
            return
        if os.path.isdir(sel[0]):
            self.src_dir = sel[0]
            self._refresh_src_pane()

    def _on_dst_dblclick(self, _event: Any) -> None:
        sel = self.tree_dst.selection()
        if not sel:
            return
        if os.path.isdir(sel[0]):
            self.dst_dir = sel[0]
            self._refresh_dst_pane()

    def go_src_parent(self) -> None:
        parent = os.path.dirname(self.src_dir)
        if parent and parent != self.src_dir:
            self.src_dir = parent
            self._refresh_src_pane()

    def go_dst_parent(self) -> None:
        parent = os.path.dirname(self.dst_dir)
        if parent and parent != self.dst_dir:
            self.dst_dir = parent
            self._refresh_dst_pane()

    def browse_src_dir(self) -> None:
        chosen = filedialog.askdirectory(initialdir=self.src_dir)
        if chosen:
            self.src_dir = chosen
            self._refresh_src_pane()

    def browse_dst_dir(self) -> None:
        chosen = filedialog.askdirectory(initialdir=self.dst_dir if os.path.isdir(self.dst_dir) else self.src_dir)
        if chosen:
            self.dst_dir = chosen
            self._refresh_dst_pane()

    def _run_conversion_files(self, files: List[Path]) -> None:
        t = TRANSLATIONS[self.lang]
        encoding = self.encoding_var.get() or "cp1251"
        embed_3d = self.embed_3d
        mech_overrides = parse_mech_map_arg(self.mech_map_var.get())
        dst_root = Path(self.dst_dir)

        def _worker(dlg: ConversionDialog) -> None:
            total_files = len(files)
            errors = 0
            try:
                dst_root.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                dlg.append_log(f"[ERR] {exc}")
                dlg.mark_complete(str(exc), is_error=True)
                return

            for f_idx, src_path in enumerate(files):
                dlg.pause_event.wait()
                if dlg.cancel_event.is_set():
                    return
                ext = src_path.suffix.lower()
                base_pct = (f_idx / float(total_files)) * 100.0
                span_pct = 100.0 / float(total_files)
                dlg.append_log(f"[{f_idx + 1}/{total_files}] {src_path.name} ...")

                def _item_progress(cur: int, tot: int, label: str) -> None:
                    pct = base_pct + (cur / float(max(1, tot))) * span_pct
                    dlg.update_progress(pct, f"{src_path.name} → {label} ({cur}/{tot})")

                try:
                    if ext == ".schlib":
                        out_sym = dst_root / f"{src_path.stem}.kicad_sym"
                        count = convert_schlib_to_kicad_sym(
                            src_path, out_sym, encoding, _item_progress, dlg.pause_event, dlg.cancel_event
                        )
                        self.converted_meta[str(out_sym)] = f"{count} sym"
                        dlg.append_log(f"  OK: {count} symbols → {out_sym.name}")
                    elif ext == ".pcblib":
                        out_pretty = dst_root / f"{src_path.stem}.pretty"
                        fp_cnt, emb_cnt = convert_pcblib_to_kicad10(
                            src_path, out_pretty, embed_3d, mech_overrides, encoding, _item_progress, dlg.pause_event, dlg.cancel_event
                        )
                        self.converted_meta[str(out_pretty)] = f"{fp_cnt} fp / {emb_cnt} 3D"
                        dlg.append_log(f"  OK: {fp_cnt} footprints, {emb_cnt} 3D STEP → {out_pretty.name}")
                except Exception as exc:
                    errors += 1
                    dlg.append_log(f"  ERROR: {exc}")

            self.root.after(0, self._refresh_dst_pane)
            if dlg.cancel_event.is_set():
                return
            if errors:
                dlg.mark_complete(f"{t['st_done']} (errors: {errors})", is_error=True)
            else:
                dlg.mark_complete(t["st_done"], is_error=False)

        subtitle = f"{len(files)} file(s) → {self.dst_dir}  |  {encoding} · 3D={'ON' if embed_3d else 'OFF'}"
        ConversionDialog(self.root, self.lang, t["dlg_conv_title"], subtitle, _worker)

    def on_convert_selected(self) -> None:
        t = TRANSLATIONS[self.lang]
        sel = self.tree_src.selection()
        files = [
            Path(p) for p in sel
            if os.path.isfile(p) and os.path.splitext(p)[1].lower() in (".schlib", ".pcblib")
        ]
        if not files:
            messagebox.showwarning(t["window_title"], t["warn_select_file"])
            return
        self._run_conversion_files(files)

    def on_convert_batch(self) -> None:
        t = TRANSLATIONS[self.lang]
        files: List[Path] = []
        try:
            for entry in sorted(os.scandir(self.src_dir), key=lambda e: e.name.lower()):
                if not entry.is_file():
                    continue
                ext = os.path.splitext(entry.name)[1].lower()
                if ext not in (".schlib", ".pcblib"):
                    continue
                if self.filter_mode == "schlib" and ext != ".schlib":
                    continue
                if self.filter_mode == "pcblib" and ext != ".pcblib":
                    continue
                files.append(Path(entry.path))
        except OSError:
            pass
        if not files:
            messagebox.showwarning(t["window_title"], t["warn_no_files"])
            return
        self._run_conversion_files(files)

    def on_theme_selected(self, _event: Any = None) -> None:
        selected_label = self.theme_var.get()
        for key in THEME_LIST:
            if THEME_NAMES[self.lang][key] == selected_label:
                self.theme = key
                break
        COLORS.update(THEMES[self.theme])
        self._apply_theme()

    def _update_theme_combobox(self) -> None:
        self.cmb_theme["values"] = [THEME_NAMES[self.lang][k] for k in THEME_LIST]
        self.theme_var.set(THEME_NAMES[self.lang][self.theme])

    def on_language_selected(self, _event: Any = None) -> None:
        selected_label = self.lang_var.get()
        for code in LANG_LIST:
            if LANG_LABELS[code] == selected_label:
                self.lang = code
                break
        t = TRANSLATIONS[self.lang]
        self.root.title(t["window_title"])
        self.lbl_title.config(text=t["header_title"])
        self.lbl_theme.config(text=t["lbl_theme"])
        self.lbl_lang.config(text=t["lbl_lang"])
        self._update_theme_combobox()
        self.btn_about.config(text=t["btn_about"])
        self.btn_exit.config(text=t["btn_exit"])
        self.lbl_filter.config(text=t["lbl_filter"])
        self.btn_filter_all.config(text=t["filter_all"])
        self.btn_filter_sch.config(text=t["filter_schlib"])
        self.btn_filter_pcb.config(text=t["filter_pcblib"])
        self.lbl_encoding.config(text=t["lbl_encoding"])
        self.lbl_embed_3d.config(text=t["lbl_embed_3d"])
        self.lbl_mech_map.config(text=t["lbl_mech_map"])
        self.btn_info.config(text=t["btn_info"])
        self.lbl_left_title.config(text=t["pane_src"])
        self.lbl_right_title.config(text=t["pane_dst"])
        self.tree_src.heading("#0", text=t["col_name"])
        self.tree_src.heading("type", text=t["col_type"])
        self.tree_src.heading("size", text=t["col_size"])
        self.tree_src.heading("date", text=t["col_date"])
        self.tree_dst.heading("#0", text=t["col_name"])
        self.tree_dst.heading("format", text=t["col_format"])
        self.tree_dst.heading("items", text=t["col_items"])
        self.tree_dst.heading("size", text=t["col_size"])
        self.tree_dst.heading("date", text=t["col_date"])
        self.btn_src_up.config(text=t["btn_up"])
        self.btn_src_browse.config(text=t["btn_browse"])
        self.btn_dst_up.config(text=t["btn_up"])
        self.btn_dst_browse.config(text=t["btn_browse"])
        self.btn_convert_sel.config(text=t["btn_convert_sel"])
        self.btn_convert_all.config(text=t["btn_convert_all"])
        self.lbl_status.config(text=t["status_ready"])

    def _apply_theme(self) -> None:
        self.root.configure(bg=COLORS["bg"])
        self.header.config(bg=COLORS["bg"], highlightbackground=COLORS["border"])
        self.lbl_title.config(bg=COLORS["bg"], fg=COLORS["accent"])
        self.hdr_controls.config(bg=COLORS["bg"])
        self.lbl_theme.config(bg=COLORS["bg"], fg=COLORS["text_dim"])
        self.lbl_lang.config(bg=COLORS["bg"], fg=COLORS["text_dim"])
        self._update_theme_combobox()
        self.btn_about.config(bg=COLORS["about_bg"], fg=COLORS["on_accent"], activebackground=COLORS["about_act"], highlightbackground=COLORS["about_border"])
        self.btn_exit.config(bg=COLORS["danger_bg"], fg=COLORS["on_accent"], activebackground=COLORS["danger_act"], highlightbackground=COLORS["danger"])

        self.ctrl_frame.config(bg=COLORS["panel_bg"], highlightbackground=COLORS["border"])
        self.ctrl_row1.config(bg=COLORS["panel_bg"])
        self.ctrl_row2.config(bg=COLORS["panel_bg"])
        for lbl in (self.lbl_filter, self.lbl_encoding, self.lbl_embed_3d, self.lbl_mech_map):
            lbl.config(bg=COLORS["panel_bg"], fg=COLORS["text_dim"])
        self.ent_mech_map.config(bg=COLORS["lcd_bg"], fg=COLORS["text"], insertbackground=COLORS["accent"], highlightbackground=COLORS["border"], highlightcolor=COLORS["accent"])
        self.btn_info.config(bg=COLORS["lcd_bg"], fg=COLORS["accent"], activebackground=COLORS["bar_bg"], activeforeground=COLORS["accent"], highlightbackground=COLORS["border"])
        self._update_filter_buttons_style()
        self._draw_embed3d_switch()

        self.panes_container.config(bg=COLORS["bg"])
        self.left_pane.config(bg=COLORS["panel_bg"], highlightbackground=COLORS["border"])
        self.right_pane.config(bg=COLORS["panel_bg"], highlightbackground=COLORS["border"])
        self.lbl_left_title.config(fg=COLORS["on_accent"])
        self.lbl_right_title.config(fg=COLORS["on_accent"])
        for b in (self.btn_src_up, self.btn_src_browse, self.btn_src_refresh, self.btn_dst_up, self.btn_dst_browse, self.btn_dst_refresh):
            b.config(bg=COLORS["panel_bg"], fg=COLORS["text"])
        self.lbl_src_path.config(bg=COLORS["lcd_bg"], fg=COLORS["text_dim"])
        self.lbl_dst_path.config(bg=COLORS["lcd_bg"], fg=COLORS["text_dim"])
        self.left_tree_frame.config(bg=COLORS["panel_bg"])
        self.right_tree_frame.config(bg=COLORS["panel_bg"])

        self.action_bar.config(bg=COLORS["bg"])
        self.btn_convert_sel.config(bg=COLORS["graph_bg"], fg=COLORS["on_accent"], activebackground=COLORS["graph_act"], highlightbackground=COLORS["graph_border"])
        self.btn_convert_all.config(bg=COLORS["lang_bg"], fg=COLORS["on_accent"], activebackground=COLORS["lang_act"], highlightbackground=COLORS["lang_border"])

        self.status_bar.config(bg=COLORS["bg"], highlightbackground=COLORS["border"])
        self.lbl_status.config(bg=COLORS["bg"], fg=COLORS["text_dim"])

        self._style.theme_use("clam")
        self._style.configure("TCombobox", fieldbackground=COLORS["lcd_bg"], background=COLORS["theme_bg"], foreground=COLORS["text"], bordercolor=COLORS["border"], arrowcolor=COLORS["accent"])
        self._style.map("TCombobox", fieldbackground=[("readonly", COLORS["lcd_bg"])], foreground=[("readonly", COLORS["text"])], selectbackground=[("readonly", COLORS["accent_dark"])], selectforeground=[("readonly", COLORS["on_accent"])])
        self._style.configure("TProgressbar", troughcolor=COLORS["bar_bg"], background=COLORS["accent"], bordercolor=COLORS["border"])
        self._style.configure("Treeview", background=COLORS["dial_bg"], foreground=COLORS["text"], fieldbackground=COLORS["dial_bg"], bordercolor=COLORS["border"], font=("Consolas", 9))
        self._style.configure("Treeview.Heading", background=COLORS["bezel_bg"], foreground=COLORS["text_dim"], font=("Segoe UI", 9, "bold"))
        self._style.map("Treeview", background=[("selected", COLORS["accent_dark"])], foreground=[("selected", COLORS["on_accent"])])
        for sb_style in ("Vertical.TScrollbar", "Horizontal.TScrollbar"):
            self._style.configure(sb_style, troughcolor=COLORS["lcd_bg"], background=COLORS["accent_dark"], bordercolor=COLORS["border"], arrowcolor=COLORS["accent"], gripcount=0)
            self._style.map(sb_style, background=[("active", COLORS["accent"]), ("pressed", COLORS["accent"])], arrowcolor=[("active", COLORS["on_accent"])])

        ext_palette = FILE_EXT_COLORS_LIGHT if self.theme == "light" else FILE_EXT_COLORS_DARK
        for cat, fg in ext_palette.items():
            self.tree_src.tag_configure(f"ext_{cat}", foreground=fg)
            self.tree_dst.tag_configure(f"ext_{cat}", foreground=fg)
        self._set_active_pane(self.active_pane)

    def open_about(self) -> None:
        if self._about_win and self._about_win.winfo_exists():
            self._about_win.lift()
            return
        t = TRANSLATIONS[self.lang]
        win = tk.Toplevel(self.root)
        self._about_win = win
        win.title(t["about_title"])
        win.configure(bg=COLORS["bg"])
        win.resizable(False, False)
        win.transient(self.root)
        win.grab_set()
        win.geometry("460x220")

        frame = tk.Frame(win, bg=COLORS["panel_bg"], highlightbackground=COLORS["border"], highlightthickness=2, padx=18, pady=14)
        frame.pack(fill="both", expand=True, padx=8, pady=8)

        tk.Label(frame, text=t["about_prog"], bg=COLORS["panel_bg"], fg=COLORS["accent"], font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 10))
        for label_txt, val_txt in (
            (t["about_author"], AUTHOR_NAME),
            (t["about_email"], AUTHOR_EMAILS),
            (t["about_ver"], APP_VERSION),
        ):
            row = tk.Frame(frame, bg=COLORS["panel_bg"])
            row.pack(fill="x", pady=3)
            tk.Label(row, text=label_txt, bg=COLORS["panel_bg"], fg=COLORS["text_dim"], font=("Segoe UI", 9, "bold"), width=17, anchor="w").pack(side="left")
            tk.Label(row, text=val_txt, bg=COLORS["panel_bg"], fg=COLORS["text"], font=("Consolas", 9), anchor="w").pack(side="left", fill="x", expand=True)

        tk.Button(
            frame, text=t["about_close"], command=win.destroy,
            bg=COLORS["accent_dark"], fg=COLORS["on_accent"], activebackground=COLORS["accent"],
            font=("Segoe UI", 9, "bold"), relief="flat", padx=18, pady=4, cursor="hand2",
        ).pack(side="bottom", pady=(12, 0))

    def open_info_dialog(self) -> None:
        if self._info_win and self._info_win.winfo_exists():
            self._info_win.lift()
            return
        t = TRANSLATIONS[self.lang]
        win = tk.Toplevel(self.root)
        self._info_win = win
        win.title(t["info_title"])
        win.configure(bg=COLORS["bg"])
        win.resizable(False, False)
        win.transient(self.root)
        win.grab_set()
        win.geometry("580x390")

        frame = tk.Frame(win, bg=COLORS["panel_bg"], highlightbackground=COLORS["border"], highlightthickness=2, padx=18, pady=14)
        frame.pack(fill="both", expand=True, padx=8, pady=8)

        for hdr_key, body_key in (
            ("info_sch_hdr", "info_sch_body"),
            ("info_pcb_hdr", "info_pcb_body"),
            ("info_mech_hdr", "info_mech_body"),
        ):
            box = tk.Frame(frame, bg=COLORS["lcd_bg"], highlightbackground=COLORS["border"], highlightthickness=1, padx=10, pady=8)
            box.pack(fill="x", pady=(0, 8))
            tk.Label(box, text=t[hdr_key], bg=COLORS["lcd_bg"], fg=COLORS["accent"], font=("Segoe UI", 9, "bold"), anchor="w").pack(fill="x")
            tk.Label(box, text=t[body_key], bg=COLORS["lcd_bg"], fg=COLORS["text"], font=("Segoe UI", 8), anchor="w", justify="left", wraplength=510).pack(fill="x", pady=(3, 0))

        tk.Button(
            frame, text=t["btn_close"], command=win.destroy,
            bg=COLORS["accent_dark"], fg=COLORS["on_accent"], activebackground=COLORS["accent"],
            font=("Segoe UI", 9, "bold"), relief="flat", padx=18, pady=4, cursor="hand2",
        ).pack(side="bottom", pady=(6, 0))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Конвертер библиотек Altium Designer v25 (.SchLib / .PcbLib) в KiCad v10 (GUI и CLI)"
    )
    parser.add_argument("input", nargs="?", type=Path, help="Входной файл .SchLib или .PcbLib (если не указан — запуск GUI)")
    parser.add_argument("-o", "--output", type=Path, help="Выходной файл .kicad_sym или папка .pretty")
    parser.add_argument("--mech-map", default=None, help="Переопределение механических слоёв Altium (например: 2=F.CrtYd,16=F.Fab)")
    parser.add_argument("--no-3d", action="store_true", help="Не встраивать 3D-модели (.PcbLib)")
    parser.add_argument("--encoding", default="cp1251", help="Резервная кодировка не-UTF8 строк (cp1251)")
    args = parser.parse_args()

    if args.input is not None:
        ext = args.input.suffix.lower()
        try:
            if ext == ".schlib":
                out_path = args.output or args.input.with_suffix(".kicad_sym")
                count = convert_schlib_to_kicad_sym(args.input, out_path, args.encoding)
                print(f"Готово: сконвертировано символов — {count} -> {out_path}")
            elif ext == ".pcblib":
                out_dir = args.output or args.input.with_suffix(".pretty")
                fp_count, emb_count = convert_pcblib_to_kicad10(
                    input_path=args.input,
                    output_pretty=out_dir,
                    embed_3d=not args.no_3d,
                    mech_overrides=parse_mech_map_arg(args.mech_map),
                    fallback_encoding=args.encoding,
                )
                print(f"Готово: посадочных мест — {fp_count}, встроено 3D-моделей — {emb_count} -> {out_dir}")
            else:
                print(f"Неподдерживаемое расширение: {args.input.suffix} (ожидается .SchLib или .PcbLib)", file=sys.stderr)
                sys.exit(1)
        except Exception as exc:
            print(f"Ошибка конвертации: {exc}", file=sys.stderr)
            sys.exit(1)
        return

    if not HAS_TK:
        print("Tkinter недоступен. Установите python3-tk для запуска GUI или передайте файл в CLI.", file=sys.stderr)
        sys.exit(1)

    root = tk.Tk()
    AltiumToKiCadApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
