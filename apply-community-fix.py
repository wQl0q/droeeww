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

# Use an explicit alias for Android's graphics Color to avoid Compose Color ambiguity.
widget = Path("ScriptRunner/app/src/main/java/com/example/scriptrunner/Widget.kt")
if widget.exists():
    w = widget.read_text(encoding="utf-8")
    w = w.replace("android.graphics.Color.", "AndroidColor.")
    w = w.replace("AndroidColor.", "AndroidColor.")
    w = re.sub(r"(?<!Android)Color\.(argb|parseColor|WHITE|BLACK|TRANSPARENT)\b", r"AndroidColor.\1", w)
    alias = "import android.graphics.Color as AndroidColor"
    if alias not in w:
        lines = w.splitlines()
        package_index = next((i for i, line in enumerate(lines) if line.startswith("package ")), -1)
        if package_index < 0:
            raise RuntimeError("Widget.kt package declaration not found")
        lines.insert(package_index + 1, alias)
        w = "\n".join(lines) + "\n"
    widget.write_text(w, encoding="utf-8")
    print("Widget AndroidColor alias configured:", alias in w)

# Install the ScriptRunner launcher icon (adaptive icon + legacy vector fallback).
res = Path("ScriptRunner/app/src/main/res")
for folder in ("drawable", "mipmap-anydpi-v26", "mipmap-anydpi", "values"):
    (res / folder).mkdir(parents=True, exist_ok=True)
foreground = """<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">
    <path android:fillColor="#00000000" android:strokeColor="#B69CFF" android:strokeWidth="4" android:strokeLineCap="round" android:strokeLineJoin="round" android:pathData="M18,29 Q18,21 27,21 L81,21 Q90,21 90,30 L90,77 Q90,86 81,86 L27,86 Q18,86 18,77 Z"/>
    <path android:fillColor="#FF456B" android:pathData="M29,31 m-3,0 a3,3 0,1 0,6 0 a3,3 0,1 0,-6 0"/>
    <path android:fillColor="#FFC83D" android:pathData="M40,31 m-3,0 a3,3 0,1 0,6 0 a3,3 0,1 0,-6 0"/>
    <path android:fillColor="#35E69A" android:pathData="M51,31 m-3,0 a3,3 0,1 0,6 0 a3,3 0,1 0,-6 0"/>
    <path android:fillColor="#F4F0FF" android:pathData="M34,43 L46,53 L34,63 L37,67 L52,55 L52,51 L37,39 Z"/>
    <path android:fillColor="#8DD6FF" android:pathData="M56,64 L67,64 L67,68 L56,68 Z"/>
    <path android:fillColor="#8B5CFF" android:pathData="M65,43 Q65,40 69,42 L86,53 Q90,56 86,59 L69,70 Q65,72 65,68 Z"/>
</vector>
"""
(res / "drawable/ic_launcher_foreground.xml").write_text(foreground, encoding="utf-8")
(res / "values/ic_launcher_colors.xml").write_text('<resources><color name="ic_launcher_background">#0D0B14</color></resources>', encoding="utf-8")
adaptive = """<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/ic_launcher_background"/>
    <foreground android:drawable="@drawable/ic_launcher_foreground"/>
</adaptive-icon>
"""
(res / "mipmap-anydpi-v26/ic_launcher.xml").write_text(adaptive, encoding="utf-8")
(res / "mipmap-anydpi/ic_launcher.xml").write_text(foreground.replace('android:width="108dp" android:height="108dp"', 'android:width="48dp" android:height="48dp"'), encoding="utf-8")
for manifest in Path("ScriptRunner/app/src/main").rglob("AndroidManifest.xml"):
    m = manifest.read_text(encoding="utf-8")
    if "<application" in m:
        if 'android:icon=' in m:
            m = re.sub(r'android:icon="[^"]+"', 'android:icon="@mipmap/ic_launcher"', m, count=1)
        else:
            m = m.replace("<application", '<application android:icon="@mipmap/ic_launcher"', 1)
        if 'android:roundIcon=' in m:
            m = re.sub(r'android:roundIcon="[^"]+"', 'android:roundIcon="@mipmap/ic_launcher"', m, count=1)
        manifest.write_text(m, encoding="utf-8")
        print("Configured launcher icon in", manifest)
        break
print("Installed ScriptRunner launcher icon resources")
