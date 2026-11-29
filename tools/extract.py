"""Pull the data constants out of the desktop dashboard so the phone app
always shows the same (fact-checked) content.

Returns JavaScript source: one `const NAME=...;` statement per constant.
"""
from pathlib import Path

DASH = Path(__file__).resolve().parents[2] / "ukraine-war-dashboard.html"
NAMES = ["YT", "YTS", "WEAPONS", "CITIES", "SECTORS", "OBJ_RU", "OBJ_UA", "NEWS",
         "MED", "MED_TYPES", "RES", "KPIS", "MED_KPIS", "WATCH", "RU_KPIS",
         "RU_HITS", "RU_LINKS", "PHOTOS", "WPH", "VIDS", "FRONT", "OCC_TAIL", "CRIMEA"]


def _statement(src: str, name: str) -> str:
    key = f"const {name}="
    i = src.find(key)
    if i < 0:
        raise KeyError(name)
    j = i + len(key)
    depth, quote, esc = 0, None, False
    while j < len(src):
        c = src[j]
        if quote:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == quote:
                quote = None
        elif c in "\"'`":
            quote = c
        elif c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif c in ";\n" and depth == 0:
            return src[i:j].rstrip() + ";"
        j += 1
    raise ValueError(name)


def data_js() -> str:
    src = DASH.read_text(encoding="utf-8")
    return "\n".join(_statement(src, n) for n in NAMES)


if __name__ == "__main__":
    import sys, io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    js = data_js()
    print(len(js), "chars")
    for line in js.splitlines():
        if line.startswith("const "):
            print(line[:60])
