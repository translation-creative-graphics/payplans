#!/usr/bin/env python3
"""
CRE8 Members (PayPlans) language pack builder.

For every non-en-GB locale present in the repo, builds one installable ZIP:
  dist/com_payplans_{locale}.zip

Each ZIP contains:
  payplans_{locale}.xml            — Joomla file-extension manifest (root)
  administrator/language/{locale}/ — admin .ini files (if any)
  language/{locale}/               — site .ini files (if any)
"""

import re
import zipfile
from datetime import date
from pathlib import Path
from xml.etree.ElementTree import (
    Element, SubElement, ElementTree, indent
)


QQ_RE = re.compile(rb'\\*"?_QQ_\\*"?')
BARE_QUOTE_RE = re.compile(rb'(?<!\\)"')
LINE_RE = re.compile(rb'^(\s*[A-Za-z0-9_.\-]+\s*=\s*")(.*)("\s*\r?)$')


def fix_quotes(data: bytes) -> bytes:
    """Escape quotes inside values: Weblate writes them as "_QQ_", which Joomla 4+ no longer converts."""
    out = []
    for line in data.split(b'\n'):
        m = LINE_RE.match(line)
        if m:
            value = QQ_RE.sub(rb'\\"', m.group(2))
            value = BARE_QUOTE_RE.sub(rb'\\"', value)
            line = m.group(1) + value + m.group(3)
        out.append(line)
    return b'\n'.join(out)

REPO       = Path(__file__).parent
DIST       = REPO / "dist"
VERSION    = "6.1.0"
AUTHOR     = "Erik Winnelinckx, Pascal Kemper"
EMAIL      = "info@creative-graphics.ch"
URL        = "https://creative-graphics.ch/en"
COPYRIGHT  = f"Copyright {date.today().year} Creative Graphics. All rights reserved"
LICENSE    = "GPL License"

LOCALE_NAMES = {
    "af-ZA": "Afrikaans",
    "sq-AL": "Albanian",
    "am-ET": "Amharic",
    "ar-SA": "Arabic",
    "hy-AM": "Armenian",
    "az-AZ": "Azerbaijani",
    "eu-ES": "Basque",
    "be-BY": "Belarusian",
    "bn-BD": "Bengali",
    "bs-BA": "Bosnian",
    "bg-BG": "Bulgarian",
    "ca-ES": "Catalan",
    "zh-HK": "Chinese (Hong Kong)",
    "zh-CN": "Chinese (Simplified)",
    "zh-TW": "Chinese (Traditional)",
    "hr-HR": "Croatian",
    "cs-CZ": "Czech",
    "da-DK": "Danish",
    "nl-NL": "Dutch",
    "nl-BE": "Dutch (Belgium)",
    "et-EE": "Estonian",
    "fi-FI": "Finnish",
    "fr-FR": "French",
    "fr-BE": "French (Belgium)",
    "fr-CA": "French (Canada)",
    "fr-CH": "French (Switzerland)",
    "gl-ES": "Galician",
    "ka-GE": "Georgian",
    "de-DE": "German",
    "de-AT": "German (Austria)",
    "de-CH": "German (Switzerland)",
    "el-GR": "Greek",
    "gu-IN": "Gujarati",
    "he-IL": "Hebrew",
    "hi-IN": "Hindi",
    "hu-HU": "Hungarian",
    "is-IS": "Icelandic",
    "id-ID": "Indonesian",
    "it-IT": "Italian",
    "ja-JP": "Japanese",
    "kk-KZ": "Kazakh",
    "km-KH": "Khmer",
    "ko-KR": "Korean",
    "lv-LV": "Latvian",
    "lt-LT": "Lithuanian",
    "mk-MK": "Macedonian",
    "ms-MY": "Malay",
    "mr-IN": "Marathi",
    "mn-MN": "Mongolian",
    "nb-NO": "Norwegian",
    "fa-IR": "Persian",
    "pl-PL": "Polish",
    "pt-PT": "Portuguese",
    "pt-BR": "Portuguese (Brazil)",
    "ro-RO": "Romanian",
    "ru-RU": "Russian",
    "sr-RS": "Serbian",
    "sk-SK": "Slovak",
    "sl-SI": "Slovenian",
    "es-ES": "Spanish",
    "es-AR": "Spanish (Argentina)",
    "es-BO": "Spanish (Bolivia)",
    "es-CL": "Spanish (Chile)",
    "es-CO": "Spanish (Colombia)",
    "es-CR": "Spanish (Costa Rica)",
    "es-EC": "Spanish (Ecuador)",
    "es-SV": "Spanish (El Salvador)",
    "es-MX": "Spanish (Mexico)",
    "es-NI": "Spanish (Nicaragua)",
    "es-PE": "Spanish (Peru)",
    "es-US": "Spanish (US)",
    "es-VE": "Spanish (Venezuela)",
    "sw-KE": "Swahili",
    "sv-SE": "Swedish",
    "ta-IN": "Tamil",
    "te-IN": "Telugu",
    "th-TH": "Thai",
    "tr-TR": "Turkish",
    "uk-UA": "Ukrainian",
    "ur-PK": "Urdu",
    "vi-VN": "Vietnamese",
}

SECTIONS = [
    "administrator/language",
    "language",
]


def make_manifest(locale: str, sections_files: dict[str, list[str]]) -> bytes:
    lang_name = LOCALE_NAMES.get(locale, locale)
    root = Element("extension", type="file", version="3.0.0", method="upgrade")
    SubElement(root, "name").text        = f"CRE8 Members - Language Pack {lang_name} ({locale})"
    SubElement(root, "version").text     = VERSION
    SubElement(root, "creationDate").text = date.today().strftime("%-d %B %Y")
    SubElement(root, "author").text      = AUTHOR
    SubElement(root, "authorEmail").text = EMAIL
    SubElement(root, "authorUrl").text   = URL
    SubElement(root, "copyright").text   = COPYRIGHT
    SubElement(root, "license").text     = LICENSE
    SubElement(root, "description").text = f"{lang_name} Language Pack for CRE8 Members {VERSION}"

    fileset = SubElement(root, "fileset")
    for section, filenames in sections_files.items():
        if not filenames:
            continue
        folder = f"{section}/{locale}"
        files_el = SubElement(fileset, "files", folder=folder, target=folder)
        for fname in sorted(filenames):
            SubElement(files_el, "filename").text = fname

    indent(root, space="    ")
    tree = ElementTree(root)

    import io
    buf = io.StringIO()
    buf.write('<?xml version="1.0" encoding="utf-8"?>\n')
    tree.write(buf, encoding="unicode", xml_declaration=False)
    return buf.getvalue().encode("utf-8")


def build_locale(locale: str) -> bool:
    sections_files: dict[str, list[str]] = {}
    any_files = False

    for section in SECTIONS:
        locale_dir = REPO / section / locale
        if locale_dir.is_dir():
            filenames = [f.name for f in sorted(locale_dir.glob("*.ini"))]
        else:
            filenames = []
        sections_files[section] = filenames
        if filenames:
            any_files = True

    if not any_files:
        print(f"  SKIP {locale}  (no .ini files found)")
        return False

    manifest_bytes = make_manifest(locale, sections_files)
    manifest_name  = f"payplans_{locale}.xml"
    zip_path       = DIST / f"com_payplans_{locale}.zip"

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(manifest_name, manifest_bytes)
        for section, filenames in sections_files.items():
            for fname in filenames:
                src = REPO / section / locale / fname
                zf.writestr(f"{section}/{locale}/{fname}", fix_quotes(src.read_bytes()))

    total = sum(len(v) for v in sections_files.values())
    print(f"  {locale:8s}  {total:3d} files  →  {zip_path.name}")
    return True


def main():
    DIST.mkdir(exist_ok=True)

    locales = sorted(
        d.name
        for d in (REPO / "language").iterdir()
        if d.is_dir() and d.name != "en-GB"
    )

    print(f"Building {len(locales)} language packs into {DIST}/\n")
    built = 0
    for locale in locales:
        if build_locale(locale):
            built += 1

    print(f"\nDone — {built} ZIPs written to {DIST}/")


if __name__ == "__main__":
    main()
