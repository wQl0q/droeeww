from pathlib import Path
import re

base = Path("ScriptRunner/app/src/main/java/com/example/scriptrunner")
main = base / "MainActivity.kt"
src = main.read_text(encoding="utf-8")
src = src.replace(
    'Text("Твоя среда для JavaScript.", style = MaterialTheme.typography.headlineSmall,\n                                    fontWeight = FontWeight.Medium)',
    'Text("Файлы и проекты", style = MaterialTheme.typography.titleLarge,\n                                    fontWeight = FontWeight.Medium)'
)
main.write_text(src, encoding="utf-8")

chat = base / "ScriptyRedesigned.kt"
if chat.exists():
    src = chat.read_text(encoding="utf-8")
    src = src.replace('Text("Чем помочь с кодом?", style = MaterialTheme.typography.titleLarge)',
                      'Text("Новый диалог", style = MaterialTheme.typography.titleLarge)')
    src = src.replace(
        'Text("Опиши задачу или вставь JavaScript-код. Ответ генерируется локально.",',
        'Text("Опиши задачу или вставь фрагмент JavaScript.",'
    )
    chat.write_text(src, encoding="utf-8")

for file in base.rglob("*.kt"):
    text = file.read_text(encoding="utf-8")
    updated = re.sub(
        r"CardDefaults\\.cardElevation\\(\\s*(?:defaultElevation\\s*=\\s*)?[-0-9.]+\\.dp\\s*\\)",
        "CardDefaults.cardElevation(defaultElevation = 0.dp)",
        text
    )
    if updated != text:
        file.write_text(updated, encoding="utf-8")

print("Applied restrained product-copy and flat-surface pass.")
