from pathlib import Path

path = Path("ScriptRunner/app/src/main/java/com/example/scriptrunner/ScriptyRedesigned.kt")
if not path.exists():
    raise RuntimeError("ScriptyRedesigned.kt was not generated")

source = path.read_text(encoding="utf-8")

if "import androidx.compose.foundation.text.selection.SelectionContainer" not in source:
    source = source.replace("import androidx.compose.foundation.layout.", "import androidx.compose.foundation.text.selection.SelectionContainer\nimport androidx.compose.foundation.layout.", 1)

imports = """import android.content.ClipData
import android.content.ClipboardManager
import android.widget.Toast
"""
if "import android.content.ClipboardManager" not in source:
    source = source.replace(
        "import android.content.Context\n",
        "import android.content.Context\n" + imports,
        1
    )

anchor = "                            Text(message.text)\n"
copy_button = """                            SelectionContainer {
                                Text(message.text)
                            }
                            if (!user) {
                                TextButton(
                                    onClick = {
                                        val clipboard = context.getSystemService(ClipboardManager::class.java)
                                        clipboard.setPrimaryClip(ClipData.newPlainText("Scripty", message.text))
                                        Toast.makeText(context, "Скопировано", Toast.LENGTH_SHORT).show()
                                    },
                                    contentPadding = PaddingValues(horizontal = 0.dp, vertical = 2.dp)
                                ) {
                                    Text("Копировать")
                                }
                            }
"""
if 'Text("Копировать")' not in source:
    if anchor not in source:
        raise RuntimeError("Could not find Scripty message text insertion point")
    source = source.replace(anchor, copy_button, 1)

path.write_text(source, encoding="utf-8")
print("Added text selection and a copy action to Scripty assistant responses.")
