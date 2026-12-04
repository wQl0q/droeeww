from pathlib import Path
import re

path = Path("ScriptRunner/app/src/main/java/com/example/scriptrunner/CommunityLibrary.kt")
source = path.read_text(encoding="utf-8")

start = source.index("    fun submissionUrl(")
end = source.index("\n    /** Opens a prefilled", start)
new_function = """    fun submissionUrl(ctx: Context, title: String, description: String, code: String, author: String): String {
        require(CommunityConfig.ready(ctx)) { "Сначала настрой GitHub-репозиторий" }
        require(title.isNotBlank() && title.length <= 80) { "Название должно быть от 1 до 80 символов" }
        require(description.length <= 300) { "Описание должно быть не длиннее 300 символов" }
        require(code.isNotBlank() && code.length <= 65536) { "Код пустой или превышает 64 КБ" }
        val issueTitle = URLEncoder.encode("[SCRIPT] ${title.trim()}", "UTF-8")
        val template = URLEncoder.encode("community-script.yml", "UTF-8")
        val label = URLEncoder.encode("community-submission", "UTF-8")
        return "https://github.com/${CommunityConfig.owner(ctx)}/${CommunityConfig.repo(ctx)}/issues/new?template=$template&title=$issueTitle&labels=$label"
    }
"""
source = source[:start] + new_function + source[end:]

marker = "    if (publish) PublishScriptDialog("
start = source.index(marker)
end_marker = "\n}\n\n@Composable\nprivate fun GitHubSetupDialog"
end = source.index(end_marker, start)
new_submit = """    if (publish) PublishScriptDialog(onDismiss = { publish = false }, onSubmit = { title, description, code, author ->
        try {
            val clipboard = ctx.getSystemService(Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager
            clipboard.setPrimaryClip(android.content.ClipData.newPlainText("JavaScript для библиотеки", code.trim()))
            val url = CommunityApi.submissionUrl(ctx, title, description, code, author)
            ctx.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)))
            publish = false
        } catch (t: Throwable) { error = t.message ?: "Не удалось подготовить заявку" }
    })"""
source = source[:start] + new_submit + source[end:]

source = source.replace(
    'Text("Заявка откроется на GitHub. Скрипт попадёт в каталог только после проверки модератором.", style = MaterialTheme.typography.bodySmall)',
    'Text("Код будет скопирован. В форме GitHub вставь его в поле «Исходный код JavaScript», затем отправь заявку. Публикация появится после проверки.", style = MaterialTheme.typography.bodySmall)'
)
source = source.replace(
    'label = { Text("Псевдоним автора") }',
    'label = { Text("Псевдоним автора (необязательно)") }'
)
source = source.replace(
    'enabled = title.isNotBlank() && author.isNotBlank() && code.isNotBlank() && code.length <= 6000',
    'enabled = title.isNotBlank() && code.isNotBlank() && code.length <= 65536'
)

path.write_text(source, encoding="utf-8")
print("Patched", path)

# Apply a consistent violet Material 3 palette to the real Android project.
for kt in Path("ScriptRunner/app/src/main/java").rglob("*.kt"):
    ui = kt.read_text(encoding="utf-8")
    if "darkColorScheme()" not in ui:
        continue
    ui = ui.replace(
        "darkColorScheme()",
        """darkColorScheme(
            primary = Color(0xFFB69CFF),
            onPrimary = Color(0xFF24104F),
            secondary = Color(0xFF8DD6FF),
            onSecondary = Color(0xFF08283A),
            tertiary = Color(0xFFFFB4D2),
            background = Color(0xFF0D0B14),
            surface = Color(0xFF15121F),
            surfaceVariant = Color(0xFF282235),
            onBackground = Color(0xFFF3EFFA),
            onSurface = Color(0xFFF3EFFA),
            onSurfaceVariant = Color(0xFFC8BED8),
            outline = Color(0xFF716780)
        )"""
    )
    if "import androidx.compose.ui.graphics.Color" not in ui:
        lines = ui.splitlines()
        package_index = next((i for i, line in enumerate(lines) if line.startswith("package ")), -1)
        if package_index >= 0:
            lines.insert(package_index + 1, "import androidx.compose.ui.graphics.Color")
            ui = "\n".join(lines) + "\n"
    kt.write_text(ui, encoding="utf-8")
    print("Applied violet theme:", kt)

# Fix Android graphics color calls in the widget renderer. The Compose Color
# type does not expose Android's static color helpers/constants.
widget = Path("ScriptRunner/app/src/main/java/com/example/scriptrunner/Widget.kt")
if widget.exists():
    w = widget.read_text(encoding="utf-8")
    for member in ("argb", "parseColor", "WHITE", "BLACK", "TRANSPARENT"):
        w = w.replace("Color." + member, "android.graphics.Color." + member)
    widget.write_text(w, encoding="utf-8")
    print("Fixed Android Color references:", widget)

# Use an explicit import alias for Android's graphics Color to avoid package-name
# resolution conflicts inside the widget renderer.
widget = Path("ScriptRunner/app/src/main/java/com/example/scriptrunner/Widget.kt")
if widget.exists():
    w = widget.read_text(encoding="utf-8")
    w = w.replace("android.graphics.Color.", "AndroidColor.")
    if "import android.graphics.Color as AndroidColor" not in w:
        lines = w.splitlines()
        import_index = next((i for i, line in enumerate(lines) if line.startswith("import ")), -1)
        if import_index >= 0:
            lines.insert(import_index, "import android.graphics.Color as AndroidColor")
        else:
            package_index = next((i for i, line in enumerate(lines) if line.startswith("package ")), -1)
            lines.insert(package_index + 1, "import android.graphics.Color as AndroidColor")
        w = "\n".join(lines) + "\n"
    widget.write_text(w, encoding="utf-8")
    print("Aliased Android graphics Color:", widget)
