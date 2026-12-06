from pathlib import Path
import re

root = Path("ScriptRunner/app/src/main")
main = root / "java/com/example/scriptrunner/MainActivity.kt"
src = main.read_text(encoding="utf-8")

imports = [
    "import androidx.compose.ui.graphics.Color",
    "import androidx.compose.foundation.shape.RoundedCornerShape",
    "import androidx.compose.ui.unit.dp",
]
for item in imports:
    if item not in src:
        src = re.sub(r"(?m)^import ", item + "\nimport ", src, count=1)

theme = """MaterialTheme(
                colorScheme = darkColorScheme(
                    primary = Color(0xFFF2F2F2),
                    onPrimary = Color(0xFF080808),
                    secondary = Color(0xFFBDBDBD),
                    onSecondary = Color(0xFF080808),
                    background = Color(0xFF080808),
                    onBackground = Color(0xFFF2F2F2),
                    surface = Color(0xFF101010),
                    onSurface = Color(0xFFF2F2F2),
                    surfaceVariant = Color(0xFF181818),
                    onSurfaceVariant = Color(0xFF9A9A9A),
                    outline = Color(0xFF343434),
                    error = Color(0xFFE0E0E0)
                ),
                shapes = Shapes(
                    extraSmall = RoundedCornerShape(2.dp),
                    small = RoundedCornerShape(2.dp),
                    medium = RoundedCornerShape(2.dp),
                    large = RoundedCornerShape(2.dp),
                    extraLarge = RoundedCornerShape(2.dp)
                )
            )"""
pattern = r"MaterialTheme\\s*\\(\\s*colorScheme\\s*=\\s*darkColorScheme\\(\\)\\s*\\)"
if re.search(pattern, src):
    src = re.sub(pattern, theme, src, count=1)
elif "primary = Color(0xFFF2F2F2)" not in src:
    raise RuntimeError("Could not locate the app MaterialTheme declaration")
main.write_text(src, encoding="utf-8")

def gray(hex_value):
    value = int(hex_value, 16)
    if len(hex_value) == 8:
        alpha, rgb = value >> 24, value & 0xFFFFFF
    else:
        alpha, rgb = None, value
    r, g, b = (rgb >> 16) & 255, (rgb >> 8) & 255, rgb & 255
    y = round(0.2126 * r + 0.7152 * g + 0.0722 * b)
    out = f"{y:02X}{y:02X}{y:02X}"
    return (f"{alpha:02X}" + out) if alpha is not None else out

changed = 0
for file in root.rglob("*"):
    if not file.is_file() or file.suffix not in (".kt", ".xml"):
        continue
    try:
        text = file.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        continue
    original = text
    text = re.sub(r"#([0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})",
                  lambda m: "#" + gray(m.group(1)), text)
    text = re.sub(r"0x([0-9A-Fa-f]{8})",
                  lambda m: "0x" + gray(m.group(1)), text)
    if text != original:
        file.write_text(text, encoding="utf-8")
        changed += 1

print(f"Applied strict monochrome minimal theme; normalized colors in {changed} UI source files.")
