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


# Refresh the main ScriptRunner screen with a clearer, card-based dark UI.
from pathlib import Path as _Path
import re as _re

_main = _Path("ScriptRunner/app/src/main/java/com/example/scriptrunner/MainActivity.kt")
if _main.exists():
    _src = _main.read_text(encoding="utf-8")
    _start = _src.find("@Composable\\nfun App()")
    _end = _src.find("@Composable\\nfun Editor(", _start)
    if _start >= 0 and _end > _start:
        _app = r'''@Composable
fun App() {
    val ctx = LocalContext.current
    val dir = remember { File(ctx.filesDir, "scripts").apply { mkdirs() } }
    fun list() = dir.listFiles()?.sortedByDescending { it.lastModified() } ?: emptyList()
    var files by remember { mutableStateOf(list()) }
    var open by remember { mutableStateOf<File?>(null) }
    var tab by remember { mutableIntStateOf(0) }
    var editId by remember { mutableStateOf<Int?>(null) }
    var search by remember { mutableStateOf("") }
    val f = open
    val eid = editId
    if (eid != null) WidgetEditor(eid) { editId = null }
    else if (f != null) Editor(f) { open = null; files = list() }
    else Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        floatingActionButton = {
            if (tab == 0) FloatingActionButton(
                onClick = {
                    val file = File(dir, "Мой_скрипт_${System.currentTimeMillis() / 1000}.js")
                    file.writeText("// Мой первый скрипт\\nconsole.log('Привет из ScriptRunner!');\\n")
                    files = list()
                    open = file
                },
                containerColor = MaterialTheme.colorScheme.primary,
                contentColor = MaterialTheme.colorScheme.onPrimary
            ) { Text("+", fontSize = 26.sp) }
        },
        bottomBar = {
            NavigationBar(containerColor = MaterialTheme.colorScheme.surface) {
                NavigationBarItem(selected = tab == 0, onClick = { tab = 0 }, icon = { Text("⌘") }, label = { Text("Скрипты") })
                NavigationBarItem(selected = tab == 1, onClick = { tab = 1 }, icon = { Text("▦") }, label = { Text("Виджеты") })
            }
        }
    ) { p ->
        if (tab == 0) {
            Column(
                Modifier.fillMaxSize().padding(p).statusBarsPadding()
                    .verticalScroll(rememberScrollState()).padding(horizontal = 20.dp)
            ) {
                Spacer(Modifier.height(18.dp))
                Text("SCRIPTRUNNER", style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.primary, letterSpacing = 2.sp)
                Spacer(Modifier.height(8.dp))
                Text("Твои скрипты.\nТвои правила.", style = MaterialTheme.typography.headlineLarge,
                    color = MaterialTheme.colorScheme.onBackground)
                Spacer(Modifier.height(8.dp))
                Text("Создавай, запускай и сохраняй JavaScript в одном месте.",
                    style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
                Spacer(Modifier.height(20.dp))
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.primaryContainer)
                ) {
                    Column(Modifier.padding(18.dp)) {
                        Text("БЫСТРЫЙ СТАРТ", style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.onPrimaryContainer, letterSpacing = 1.5.sp)
                        Spacer(Modifier.height(6.dp))
                        Text("Создай первый скрипт", style = MaterialTheme.typography.titleLarge,
                            color = MaterialTheme.colorScheme.onPrimaryContainer)
                        Spacer(Modifier.height(4.dp))
                        Text("Начни с готового примера и измени его под себя.",
                            style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onPrimaryContainer)
                        Spacer(Modifier.height(12.dp))
                        Button(onClick = {
                            val file = File(dir, "Мой_скрипт_${System.currentTimeMillis() / 1000}.js")
                            file.writeText("// Мой первый скрипт\\nconsole.log('Привет из ScriptRunner!');\\n")
                            files = list()
                            open = file
                        }) { Text("＋  Новый скрипт") }
                    }
                }
                Spacer(Modifier.height(22.dp))
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    Text("Мои проекты", style = MaterialTheme.typography.titleLarge)
                    Text("${files.size} файлов", style = MaterialTheme.typography.labelMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
                Spacer(Modifier.height(10.dp))
                OutlinedTextField(
                    value = search, onValueChange = { search = it },
                    modifier = Modifier.fillMaxWidth(),
                    singleLine = true,
                    placeholder = { Text("Найти скрипт...") },
                    leadingIcon = { Text("⌕", fontSize = 20.sp) }
                )
                Spacer(Modifier.height(12.dp))
                val visible = files.filter { it.name.contains(search, ignoreCase = true) }
                if (visible.isEmpty()) {
                    Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceVariant),
                        modifier = Modifier.fillMaxWidth()) {
                        Column(Modifier.fillMaxWidth().padding(20.dp)) {
                            Text(if (search.isBlank()) "Здесь пока пусто" else "Ничего не найдено",
                                style = MaterialTheme.typography.titleMedium)
                            Spacer(Modifier.height(4.dp))
                            Text(if (search.isBlank()) "Нажми «Новый скрипт», чтобы создать первый проект."
                                else "Попробуй изменить запрос.",
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                style = MaterialTheme.typography.bodySmall)
                        }
                    }
                } else {
                    visible.forEach { file ->
                        Card(
                            modifier = Modifier.fillMaxWidth().padding(bottom = 9.dp).clickable { open = file },
                            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface)
                        ) {
                            Row(Modifier.fillMaxWidth().padding(15.dp), verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) {
                                Surface(shape = MaterialTheme.shapes.medium,
                                    color = MaterialTheme.colorScheme.surfaceVariant) {
                                    Text("</>", Modifier.padding(horizontal = 12.dp, vertical = 10.dp),
                                        color = MaterialTheme.colorScheme.primary, fontFamily = FontFamily.Monospace)
                                }
                                Spacer(Modifier.width(12.dp))
                                Column(Modifier.weight(1f)) {
                                    Text(file.name, style = MaterialTheme.typography.titleSmall)
                                    Text("JavaScript • ${file.length()} байт",
                                        style = MaterialTheme.typography.bodySmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant)
                                }
                                Text("›", fontSize = 24.sp, color = MaterialTheme.colorScheme.primary)
                            }
                        }
                    }
                }
                Spacer(Modifier.height(84.dp))
            }
        } else {
            Column(Modifier.fillMaxSize().padding(p).statusBarsPadding().padding(20.dp)) {
                Text("Виджеты", style = MaterialTheme.typography.headlineLarge)
                Spacer(Modifier.height(6.dp))
                Text("Создавай и настраивай виджеты на главном экране.",
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
                Spacer(Modifier.height(18.dp))
                WidgetList { editId = it }
            }
        }
    }
}

'''
        _src = _src[:_start] + _app + _src[_end:]
        _main.write_text(_src, encoding="utf-8")
        print("Updated ScriptRunner home screen UI")
    else:
        print("MainActivity UI markers not found; skipped UI refresh")
else:
    print("MainActivity.kt not found; skipped UI refresh")

# Diagnose actual Compose declarations in the packaged project.
for _candidate in _Path("ScriptRunner/app/src/main/java").rglob("*.kt"):
    _lines = _candidate.read_text(encoding="utf-8").splitlines()
    for _i, _line in enumerate(_lines):
        if "@Composable" in _line or "fun " in _line and any(_word in _line for _word in ("App(", "Home(", "Screen(", "Editor(")):
            print(f"UI DECL {_candidate}:{_i+1}: {_line.strip()}")

# Inspect the actual activity source so the screen replacement targets the packaged app.
_inspect = _Path("ScriptRunner/app/src/main/java/com/example/scriptrunner/MainActivity.kt")
if _inspect.exists():
    print("MAINACTIVITY SOURCE BEGIN")
    for _n, _line in enumerate(_inspect.read_text(encoding="utf-8").splitlines(), 1):
        print(f"MAIN {_n}: {_line}")
    print("MAINACTIVITY SOURCE END")


# REAL APP REDESIGN: replace App() by declaration lookup rather than brittle newline matching.
from pathlib import Path as _RedesignPath
_redesign_main = _RedesignPath("ScriptRunner/app/src/main/java/com/example/scriptrunner/MainActivity.kt")
_redesign_src = _redesign_main.read_text(encoding="utf-8")
_redesign_fun = _redesign_src.find("fun App() {")
if _redesign_fun < 0:
    raise RuntimeError("Could not locate real App() composable")
_redesign_start = _redesign_src.rfind("@Composable", 0, _redesign_fun)
if _redesign_start < 0:
    raise RuntimeError("Could not locate @Composable annotation for App()")
_redesign_app = r'''@Composable
fun App() {
    val ctx = LocalContext.current
    var settings by remember { mutableStateOf(SettingsStore.load(ctx)) }
    var open by remember { mutableStateOf<File?>(null) }
    var tab by remember { mutableIntStateOf(0) }
    var editId by remember { mutableStateOf<Int?>(null) }
    var refresh by remember { mutableIntStateOf(0) }
    var showSettings by remember { mutableStateOf(false) }
    var publishFile by remember { mutableStateOf<File?>(null) }
    var publishAuthor by remember { mutableStateOf("") }
    var publishError by remember { mutableStateOf<String?>(null) }
    var publishing by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()
    fun update(s: EditorSettings) { settings = s; SettingsStore.save(ctx, s) }
    val f = open
    val eid = editId

    if (eid != null) {
        WidgetEditor(eid) { editId = null }
    } else if (f != null) {
        Editor(f, settings, { update(it) }) { open = null; refresh++ }
    } else {
        Scaffold(
            containerColor = MaterialTheme.colorScheme.background,
            bottomBar = {
                NavigationBar(containerColor = MaterialTheme.colorScheme.surface) {
                    NavigationBarItem(selected = tab == 0, onClick = { tab = 0 },
                        icon = { Text("</>", fontFamily = androidx.compose.ui.text.font.FontFamily.Monospace) },
                        label = { Text("Проекты") })
                    NavigationBarItem(selected = tab == 1, onClick = { tab = 1 },
                        icon = { Text("▦") }, label = { Text("Виджеты") })
                    NavigationBarItem(selected = tab == 2, onClick = { tab = 2 },
                        icon = { Text("⌘") }, label = { Text("Примеры") })
                    NavigationBarItem(selected = tab == 3, onClick = { tab = 3 },
                        icon = { Text("◎") }, label = { Text("Сообщество") })
                }
            }
        ) { padding ->
            Column(Modifier.fillMaxSize().padding(padding)) {
                Row(
                    Modifier.fillMaxWidth().padding(start = 20.dp, end = 12.dp, top = 14.dp, bottom = 10.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column(Modifier.weight(1f)) {
                        Text("SCRIPT / RUNNER", color = MaterialTheme.colorScheme.primary,
                            style = MaterialTheme.typography.labelMedium, letterSpacing = 2.sp)
                        Text(
                            when (tab) { 0 -> "Рабочее пространство"; 1 -> "Твои виджеты"; 2 -> "Галерея примеров"; else -> "Библиотека сообщества" },
                            style = MaterialTheme.typography.headlineSmall
                        )
                    }
                    TextButton(onClick = { showSettings = true }) { Text("⚙", fontSize = 23.sp) }
                }
                if (tab == 0) {
                    Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp)) {
                        Card(
                            modifier = Modifier.fillMaxWidth(),
                            shape = MaterialTheme.shapes.extraLarge,
                            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.primaryContainer)
                        ) {
                            Column(Modifier.padding(horizontal = 14.dp, vertical = 10.dp)) {
                                Text("ТВОЯ СРЕДА РАЗРАБОТКИ",
                                    style = MaterialTheme.typography.labelSmall,
                                    color = MaterialTheme.colorScheme.onPrimaryContainer,
                                    letterSpacing = 1.1.sp)
                                Spacer(Modifier.height(3.dp))
                                Text("Идеи превращаются в работающий код.",
                                    style = MaterialTheme.typography.titleMedium,
                                    color = MaterialTheme.colorScheme.onPrimaryContainer)
                                Spacer(Modifier.height(2.dp))
                                Text("Пиши JavaScript, запускай скрипты и создавай виджеты.",
                                    style = MaterialTheme.typography.bodySmall,
                                    color = MaterialTheme.colorScheme.onPrimaryContainer)
                                Spacer(Modifier.height(8.dp))
                                Button(onClick = {
                                    val file = ScriptFs.unique(ScriptFs.root(ctx), "Новый_скрипт.js")
                                    file.writeText(SAMPLE)
                                    refresh++
                                    open = file
                                }) { Text("＋  Создать скрипт") }
                            }
                        }
                        Spacer(Modifier.height(16.dp))
                        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                            Text("Мои проекты", style = MaterialTheme.typography.titleLarge,
                                modifier = Modifier.weight(1f))
                            Text("JavaScript", color = MaterialTheme.colorScheme.onSurfaceVariant,
                                style = MaterialTheme.typography.labelMedium)
                        }
                        Spacer(Modifier.height(4.dp))
                    }
                }
                when (tab) {
                    0 -> FileManagerScreen(onOpen = { open = it }, refreshKey = refresh, onPublish = {
                        publishFile = it
                        publishError = null
                    })
                    1 -> WidgetList { editId = it }
                    2 -> SnippetsScreen { snippet ->
                        val file = ScriptFs.unique(ScriptFs.root(ctx), "snippet_" + System.currentTimeMillis() / 1000 + ".js")
                        file.writeText(snippet.code)
                        refresh++
                        tab = 0
                        Toast.makeText(ctx, "Создан \${file.name}", Toast.LENGTH_SHORT).show()
                    }
                    else -> CommunityLibrary { communityScript ->
                        val safeBase = communityScript.title.trim()
                            .replace(Regex("[^A-Za-z0-9А-Яа-яЁё_-]+"), "_").take(48)
                            .ifBlank { "community_script" }
                        val file = ScriptFs.unique(ScriptFs.root(ctx), "\${safeBase}.js")
                        file.writeText(communityScript.code)
                        refresh++
                        tab = 0
                        Toast.makeText(ctx, "Добавлен \${file.name}", Toast.LENGTH_SHORT).show()
                    }
                }
            }
        }
    }

    if (showSettings) SettingsDialog(settings, { update(it) }) { showSettings = false }
    publishFile?.let { file ->
        AlertDialog(
            onDismissRequest = { if (!publishing) publishFile = null },
            title = { Text("Опубликовать \${file.name}") },
            text = { Column {
                Text("Файл станет доступен всем пользователям общей библиотеки. Не публикуй секреты и личные данные.")
                Spacer(Modifier.height(8.dp))
                OutlinedTextField(publishAuthor, { publishAuthor = it }, singleLine = true,
                    label = { Text("Твой псевдоним") })
                publishError?.let { Text(it, color = MaterialTheme.colorScheme.error) }
            } },
            confirmButton = {
                TextButton(enabled = publishAuthor.isNotBlank() && !publishing, onClick = {
                    publishing = true
                    scope.launch {
                        try {
                            CommunityApi.publish(ctx, file.nameWithoutExtension, file.readText(), publishAuthor)
                            Toast.makeText(ctx, "Заявка открыта в GitHub — отправь её и дождись проверки", Toast.LENGTH_LONG).show()
                            publishFile = null
                        } catch (t: Throwable) {
                            publishError = t.message ?: "Не удалось опубликовать"
                        } finally { publishing = false }
                    }
                }) { Text(if (publishing) "Отправка…" else "Опубликовать") }
            },
            dismissButton = {
                TextButton(enabled = !publishing, onClick = { publishFile = null }) { Text("Отмена") }
            }
        )
    }
}
'''
_redesign_src = _redesign_src[:_redesign_start] + _redesign_app + "\n"
_redesign_main.write_text(_redesign_src, encoding="utf-8")
print("REDESIGN APPLIED: replaced actual MainActivity.App() with dashboard and bottom navigation")



# Ensure the community catalog always fetches fresh data from GitHub Raw.
_community = Path("ScriptRunner/app/src/main/java/com/example/scriptrunner/CommunityLibrary.kt")
if _community.exists():
    _cs = _community.read_text(encoding="utf-8")
    _cs = _cs.replace(
        'conn.setRequestProperty("User-Agent", "ScriptRunner-Android")',
        'conn.setRequestProperty("User-Agent", "ScriptRunner-Android")\n'
        '            conn.setRequestProperty("Cache-Control", "no-cache, no-store, max-age=0")\n'
        '            conn.setRequestProperty("Pragma", "no-cache")'
    )
    _cs = _cs.replace(
        'val json = read("\\u0024{rawBase(ctx)}/library/index.json")',
        'val json = read("\\u0024{rawBase(ctx)}/library/index.json?nocache=\\u0024{System.currentTimeMillis()}")'
    )
    _cs = _cs.replace(
        'val code = read("\\u0024{rawBase(ctx)}/library/\\u0024{file.split(\'/\').joinToString("/") { segment -> URLEncoder.encode(segment, "UTF-8").replace("+", "%20") }}")',
        'val code = read("\\u0024{rawBase(ctx)}/library/\\u0024{file.split(\'/\').joinToString("/") { segment -> URLEncoder.encode(segment, "UTF-8").replace("+", "%20") }}?nocache=\\u0024{System.currentTimeMillis()}")'
    )
    _community.write_text(_cs, encoding="utf-8")
    print("Configured no-cache community catalog requests")
else:
    raise RuntimeError("CommunityLibrary.kt not found")


# Source inspection removed after implementation.


# Feature pass 1: workspace statistics and community favorites.
_feat = Path('ScriptRunner/app/src/main/java/com/example/scriptrunner')
_main = _feat / 'MainActivity.kt'
_ms = _main.read_text(encoding='utf-8')
_ms = _ms.replace('    val eid = editId\n', '    val eid = editId\n    val projectRoot = ScriptFs.root(ctx)\n    val projectCount = projectRoot.walkTopDown().count { it.isFile && it.extension == "js" }\n    val folderCount = (projectRoot.walkTopDown().count { it.isDirectory } - 1).coerceAtLeast(0)\n    val widgetCount = ScriptWidget.prefs(ctx).all.keys.count { it.matches(Regex("w[0-9]+")) }\n')
_ms = _ms.replace('                        Spacer(Modifier.height(16.dp))\n                        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {\n                            Text("Мои проекты"', '                        Spacer(Modifier.height(12.dp))\n                        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {\n                            listOf("$projectCount скриптов", "$folderCount папок", "$widgetCount виджетов").forEach { metric ->\n                                Card(Modifier.weight(1f), shape = MaterialTheme.shapes.large, colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceVariant)) {\n                                    Text(metric, Modifier.padding(horizontal = 10.dp, vertical = 12.dp), style = MaterialTheme.typography.labelMedium, maxLines = 1)\n                                }\n                            }\n                        }\n                        Spacer(Modifier.height(12.dp))\n                        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {\n                            Text("Мои проекты"')
_main.write_text(_ms, encoding='utf-8')
_comm = _feat / 'CommunityLibrary.kt'
_cs = _comm.read_text(encoding='utf-8')
if 'import androidx.compose.ui.Alignment' not in _cs:
    _lines = _cs.splitlines()
    _lines.insert(1, 'import androidx.compose.ui.Alignment')
    _cs = chr(10).join(_lines) + chr(10)
_cs = _cs.replace('    var query by remember { mutableStateOf("") }\n', '    var query by remember { mutableStateOf("") }\n    var favoritesOnly by remember { mutableStateOf(false) }\n    var favoriteIds by remember { mutableStateOf(CommunityFavorites.load(ctx)) }\n')
_cs = _cs.replace('        when {\n            !CommunityConfig.ready(ctx)', '        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {\n            FilterChip(selected = !favoritesOnly, onClick = { favoritesOnly = false }, label = { Text("Все") })\n            FilterChip(selected = favoritesOnly, onClick = { favoritesOnly = true }, label = { Text("★ Избранное") })\n        }\n        when {\n            !CommunityConfig.ready(ctx)')
_cs = _cs.replace('val filtered = scripts.filter { it.title.contains(query, true) || it.code.contains(query, true) || it.author.contains(query, true) || it.description.contains(query, true) }', 'val filtered = scripts.filter { (!favoritesOnly || it.id in favoriteIds) && (it.title.contains(query, true) || it.code.contains(query, true) || it.author.contains(query, true) || it.description.contains(query, true)) }')
_cs = _cs.replace('                            Column(Modifier.padding(14.dp)) {\n                                Text(s.title, style = MaterialTheme.typography.titleMedium)', '                            Column(Modifier.padding(14.dp)) {\n                                Row(verticalAlignment = Alignment.CenterVertically) {\n                                    Text(s.title, style = MaterialTheme.typography.titleMedium, modifier = Modifier.weight(1f))\n                                    TextButton(onClick = { val next = if (s.id in favoriteIds) favoriteIds - s.id else favoriteIds + s.id; favoriteIds = next; CommunityFavorites.save(ctx, next) }) { Text(if (s.id in favoriteIds) "★" else "☆") }\n                                }')
_cs += '\nprivate object CommunityFavorites {\n    fun load(ctx: android.content.Context): Set<String> = ctx.getSharedPreferences("community_favorites", android.content.Context.MODE_PRIVATE).getStringSet("ids", emptySet())?.toSet() ?: emptySet()\n    fun save(ctx: android.content.Context, ids: Set<String>) { ctx.getSharedPreferences("community_favorites", android.content.Context.MODE_PRIVATE).edit().putStringSet("ids", ids.toSet()).apply() }\n}\n'
_comm.write_text(_cs, encoding='utf-8')
print('FEATURE PASS 1 APPLIED: workspace statistics + persistent community favorites')


# Feature pass 2: JavaScript completion and ZIP project backup/restore.
_editor = _feat / 'CodeEditor.kt'
_es = _editor.read_text(encoding='utf-8')
_es = _es.replace('        // ---- панель быстрых символов\n        if (!debugging) {', '''        // ---- подсказки JavaScript по текущему слову
        if (!debugging) {
            val cursor = tf.selection.start.coerceIn(0, tf.text.length)
            val prefix = tf.text.substring(0, cursor).takeLastWhile { it.isLetterOrDigit() || it == '_' }
            val words = listOf("console", "log", "warn", "error", "let", "const", "var", "function", "return", "if", "else", "for", "while", "true", "false", "null", "undefined", "document", "Math", "JSON", "Array", "Object", "Promise", "setTimeout")
            val matches = if (prefix.length >= 2) words.filter { it.startsWith(prefix, true) && it != prefix }.take(5) else emptyList()
            if (matches.isNotEmpty()) Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                matches.forEach { word -> Pill(word, false) {
                    val start = cursor - prefix.length
                    val next = tf.text.substring(0, start) + word + tf.text.substring(cursor)
                    tf = TextFieldValue(next, TextRange(start + word.length))
                } }
            }
        }
        // ---- панель быстрых символов
        if (!debugging) {''')
_editor.write_text(_es, encoding='utf-8')
_fm = _feat / 'FileManager.kt'
_fs = _fm.read_text(encoding='utf-8')
_fs = _fs.replace('import android.content.Context\n', 'import android.content.Context\nimport android.net.Uri\nimport androidx.activity.compose.rememberLauncherForActivityResult\nimport androidx.activity.result.contract.ActivityResultContracts\nimport java.util.zip.ZipEntry\nimport java.util.zip.ZipInputStream\nimport java.util.zip.ZipOutputStream\n')
_fs = _fs.replace('    fun toast(s: String) = Toast.makeText(ctx, s, Toast.LENGTH_SHORT).show()\n', '''    fun toast(s: String) = Toast.makeText(ctx, s, Toast.LENGTH_SHORT).show()
    val exportBackup = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("application/zip")) { uri ->
        if (uri != null) runCatching { writeProjectBackup(ctx, root, uri) }.onSuccess { toast("Резервная копия сохранена") }.onFailure { toast("Ошибка экспорта: ${it.message}") }
    }
    val importBackup = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) runCatching { readProjectBackup(ctx, root, uri) }.onSuccess { tick++; toast("Проекты восстановлены") }.onFailure { toast("Ошибка импорта: ${it.message}") }
    }
''')
_fs = _fs.replace('                TextButton(onClick = { sortByDate = !sortByDate }) { Text(if (sortByDate) "↓ Дата" else "↓ Имя") }', '''                TextButton(onClick = { exportBackup.launch("scriptrunner-backup.zip") }) { Text("Экспорт") }
                TextButton(onClick = { importBackup.launch(arrayOf("application/zip", "application/octet-stream")) }) { Text("Импорт") }
                TextButton(onClick = { sortByDate = !sortByDate }) { Text(if (sortByDate) "↓ Дата" else "↓ Имя") }''')
_fs += '''

private fun writeProjectBackup(ctx: Context, root: File, uri: Uri) {
    ctx.contentResolver.openOutputStream(uri)?.use { output ->
        ZipOutputStream(output).use { zip ->
            root.walkTopDown().filter { it.isFile && it.extension == "js" }.forEach { file ->
                val name = file.relativeTo(root).invariantSeparatorsPath
                zip.putNextEntry(ZipEntry(name))
                file.inputStream().use { it.copyTo(zip) }
                zip.closeEntry()
            }
        }
    } ?: error("Не удалось открыть файл для записи")
}

private fun readProjectBackup(ctx: Context, root: File, uri: Uri) {
    ctx.contentResolver.openInputStream(uri)?.use { input ->
        ZipInputStream(input).use { zip ->
            while (true) {
                val entry = zip.nextEntry ?: break
                val target = File(root, entry.name).canonicalFile
                require(target.canonicalPath.startsWith(root.canonicalPath + File.separator)) { "Недопустимый путь в архиве" }
                if (entry.isDirectory) target.mkdirs() else {
                    require(target.extension == "js") { "В архиве разрешены только .js файлы" }
                    target.parentFile?.mkdirs()
                    target.outputStream().use { zip.copyTo(it) }
                }
                zip.closeEntry()
            }
        }
    } ?: error("Не удалось открыть архив")
}
'''
_fm.write_text(_fs, encoding='utf-8')
print('FEATURE PASS 2 APPLIED: JavaScript completion + ZIP export/import')


# Feature pass 3: copy the complete script and select all editor text.
_editor = _feat / 'CodeEditor.kt'
_es = _editor.read_text(encoding='utf-8')
_anchor = '        // ---- панель быстрых символов'
_toolbar = '''        val editorClipboardContext = androidx.compose.ui.platform.LocalContext.current\n        // ---- быстрые действия с исходным кодом
        Row(
            Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            TextButton(onClick = {
                val clipboard = editorClipboardContext.getSystemService(android.content.Context.CLIPBOARD_SERVICE) as android.content.ClipboardManager
                clipboard.setPrimaryClip(android.content.ClipData.newPlainText("JavaScript", tf.text))
            }) { Text("Копировать код") }
            TextButton(onClick = {
                tf = tf.copy(selection = TextRange(0, tf.text.length))
            }) { Text("Выделить всё") }
        }
        // ---- панель быстрых символов'''
if 'Копировать код' not in _es:
    if _anchor not in _es:
        raise RuntimeError("Could not locate CodeEditor toolbar insertion point")
    _es = _es.replace(_anchor, _toolbar, 1)
    _es = _es.replace(
        '    var tf by remember',
        '    val editorClipboardContext = androidx.compose.ui.platform.LocalContext.current' + chr(10) + '    var tf by remember',
        1
    )
    _editor.write_text(_es, encoding='utf-8')
    print("FEATURE PASS 3 APPLIED: copy script + select all")
else:
    print("FEATURE PASS 3 ALREADY PRESENT")


# Scripty AI assistant: Android chat + local history + Cloudflare Worker endpoint.
from pathlib import Path as _ScriptyPath

_scripty_dir = _ScriptyPath("ScriptRunner/app/src/main/java/com/example/scriptrunner")
_scripty_dir.mkdir(parents=True, exist_ok=True)
_scripty_source = r'''package com.example.scriptrunner

import android.content.Context
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

private data class ScriptyMessage(val role: String, val content: String)

private object ScriptyHistory {
    private const val PREFS = "scripty_local_history"

    fun load(context: Context): List<ScriptyMessage> {
        val raw = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .getString("messages", "[]") ?: "[]"
        return runCatching {
            val array = JSONArray(raw)
            (0 until array.length()).mapNotNull { index ->
                val item = array.optJSONObject(index) ?: return@mapNotNull null
                val role = item.optString("role")
                val content = item.optString("content")
                if ((role == "user" || role == "assistant") && content.isNotBlank()) {
                    ScriptyMessage(role, content)
                } else null
            }
        }.getOrDefault(emptyList())
    }

    fun save(context: Context, messages: List<ScriptyMessage>) {
        val array = JSONArray()
        messages.takeLast(60).forEach { message ->
            array.put(JSONObject().put("role", message.role).put("content", message.content))
        }
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
            .putString("messages", array.toString()).apply()
    }
}

private object ScriptyApi {
    suspend fun send(endpoint: String, messages: List<ScriptyMessage>): String =
        withContext(Dispatchers.IO) {
            val url = URL(endpoint.trim().trimEnd('/') + "/chat")
            val connection = (url.openConnection() as HttpURLConnection).apply {
                requestMethod = "POST"
                connectTimeout = 20000
                readTimeout = 90000
                doOutput = true
                setRequestProperty("Content-Type", "application/json; charset=utf-8")
                setRequestProperty("Accept", "application/json")
            }
            try {
                val payload = JSONObject().put("messages", JSONArray().apply {
                    messages.takeLast(12).forEach { message ->
                        put(JSONObject().put("role", message.role).put("content", message.content))
                    }
                }).toString()
                connection.outputStream.bufferedWriter(Charsets.UTF_8).use { it.write(payload) }
                val status = connection.responseCode
                val stream = if (status in 200..299) connection.inputStream else connection.errorStream
                val raw = stream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() } ?: ""
                if (status !in 200..299) {
                    val message = runCatching { JSONObject(raw).optString("error") }.getOrDefault("")
                    throw IllegalStateException(message.ifBlank { "Сервер ответил с кодом " + status })
                }
                JSONObject(raw).optString("reply").ifBlank {
                    throw IllegalStateException("Сервер вернул пустой ответ")
                }
            } finally {
                connection.disconnect()
            }
        }
}

@Composable
fun ScriptyScreen() {
    val context = LocalContext.current
    val prefs = remember { context.getSharedPreferences("scripty_settings", Context.MODE_PRIVATE) }
    var endpoint by remember { mutableStateOf(prefs.getString("endpoint", "") ?: "") }
    var endpointDraft by remember { mutableStateOf(endpoint) }
    var showSettings by remember { mutableStateOf(endpoint.isBlank()) }
    var draft by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }
    val messages = remember { mutableStateListOf<ScriptyMessage>() }
    val scope = rememberCoroutineScope()

    LaunchedEffect(Unit) {
        if (messages.isEmpty()) messages.addAll(ScriptyHistory.load(context))
    }

    Column(
        Modifier.fillMaxSize().padding(horizontal = 16.dp, vertical = 10.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("Scripty", style = MaterialTheme.typography.titleLarge)
                Text("AI-помощник ScriptRunner", style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            TextButton(onClick = {
                endpointDraft = endpoint
                showSettings = true
            }) { Text("Настройки") }
            TextButton(onClick = {
                messages.clear()
                ScriptyHistory.save(context, messages)
                error = null
            }, enabled = messages.isNotEmpty() && !busy) { Text("Очистить") }
        }

        if (endpoint.isBlank()) {
            Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.secondaryContainer)) {
                Column(Modifier.padding(14.dp)) {
                    Text("Подключи Scripty", style = MaterialTheme.typography.titleMedium)
                    Text("Сначала укажи адрес опубликованного Cloudflare Worker в настройках.",
                        style = MaterialTheme.typography.bodySmall)
                    TextButton(onClick = { endpointDraft = endpoint; showSettings = true }) {
                        Text("Настроить подключение")
                    }
                }
            }
        }

        LazyColumn(
            Modifier.weight(1f).fillMaxWidth(),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            if (messages.isEmpty()) {
                item {
                    Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceVariant)) {
                        Column(Modifier.padding(16.dp)) {
                            Text("Привет! Я Scripty.", style = MaterialTheme.typography.titleMedium)
                            Text("Могу объяснять JavaScript, помогать писать скрипты и разбирать ошибки. Пока отправляется только текст твоих сообщений — код проекта не передаётся автоматически.",
                                style = MaterialTheme.typography.bodyMedium)
                        }
                    }
                }
            }
            items(messages) { message ->
                val isUser = message.role == "user"
                Row(Modifier.fillMaxWidth(), horizontalArrangement =
                    if (isUser) Arrangement.End else Arrangement.Start) {
                    Card(
                        modifier = Modifier.fillMaxWidth(0.92f),
                        shape = RoundedCornerShape(16.dp),
                        colors = CardDefaults.cardColors(
                            containerColor = if (isUser) MaterialTheme.colorScheme.primaryContainer
                            else MaterialTheme.colorScheme.surfaceVariant
                        )
                    ) {
                        Column(Modifier.padding(12.dp)) {
                            Text(if (isUser) "Ты" else "Scripty",
                                style = MaterialTheme.typography.labelMedium,
                                color = MaterialTheme.colorScheme.primary)
                            Spacer(Modifier.height(4.dp))
                            Text(message.content, style = MaterialTheme.typography.bodyMedium)
                        }
                    }
                }
            }
            if (busy) {
                item {
                    Row(verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        CircularProgressIndicator()
                        Text("Scripty думает…", color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            }
        }

        error?.let {
            Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
        }

        OutlinedTextField(
            value = draft,
            onValueChange = { if (it.length <= 4000) draft = it },
            modifier = Modifier.fillMaxWidth(),
            enabled = !busy,
            placeholder = { Text("Напиши сообщение Scripty…") },
            minLines = 2,
            maxLines = 5
        )
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
            Button(
                enabled = !busy && draft.isNotBlank() && endpoint.startsWith("https://"),
                onClick = {
                    val text = draft.trim()
                    draft = ""
                    error = null
                    messages.add(ScriptyMessage("user", text))
                    ScriptyHistory.save(context, messages)
                    busy = true
                    scope.launch {
                        try {
                            val answer = ScriptyApi.send(endpoint, messages.toList())
                            messages.add(ScriptyMessage("assistant", answer))
                            ScriptyHistory.save(context, messages)
                        } catch (failure: Exception) {
                            error = failure.message ?: "Не удалось связаться с Scripty"
                        } finally {
                            busy = false
                        }
                    }
                }
            ) { Text("Отправить") }
        }
        Text("История хранится на этом устройстве. Не отправляй пароли, личные данные или секретные ключи.",
            style = MaterialTheme.typography.labelSmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant)
    }

    if (showSettings) {
        AlertDialog(
            onDismissRequest = { if (endpoint.isNotBlank()) showSettings = false },
            title = { Text("Подключение Scripty") },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("Вставь HTTPS-адрес опубликованного Cloudflare Worker. Например: https://имя.аккаунт.workers.dev",
                        style = MaterialTheme.typography.bodySmall)
                    OutlinedTextField(
                        value = endpointDraft,
                        onValueChange = { endpointDraft = it.trim() },
                        modifier = Modifier.fillMaxWidth(),
                        singleLine = true,
                        label = { Text("Адрес Worker") },
                        placeholder = { Text("https://...workers.dev") }
                    )
                }
            },
            confirmButton = {
                TextButton(onClick = {
                    endpoint = endpointDraft.trim().trimEnd('/')
                    prefs.edit().putString("endpoint", endpoint).apply()
                    showSettings = false
                }, enabled = endpointDraft.isBlank() || endpointDraft.startsWith("https://")) {
                    Text("Сохранить")
                }
            },
            dismissButton = {
                if (endpoint.isNotBlank()) TextButton(onClick = { showSettings = false }) {
                    Text("Отмена")
                }
            }
        )
    }
}
'''
(_scripty_dir / "ScriptyScreen.kt").write_text(_scripty_source, encoding="utf-8")
print("Added ScriptyScreen.kt")

_main_file = _scripty_dir / "MainActivity.kt"
_main_source = _main_file.read_text(encoding="utf-8")
if 'label = { Text("Scripty") }' not in _main_source:
    _main_source = _main_source.replace(
        'label = { Text("Сообщество") })',
        'label = { Text("Сообщество") })\n'
        '                    NavigationBarItem(selected = tab == 4, onClick = { tab = 4 },\n'
        '                        icon = { Text("✦") }, label = { Text("Scripty") })',
        1
    )
    _main_source = _main_source.replace(
        'else -> "Библиотека сообщества" },',
        '3 -> "Библиотека сообщества"; else -> "Scripty — AI-помощник" },',
        1
    )
    _main_source = _main_source.replace(
        '                    else -> CommunityLibrary { communityScript ->',
        '                    3 -> CommunityLibrary { communityScript ->',
        1
    )
    _when_end = '\n                }\n            }\n        }\n    }\n\n    if (showSettings)'
    if _when_end not in _main_source:
        raise RuntimeError("Could not locate MainActivity tab switch end for Scripty integration")
    _main_source = _main_source.replace(
        _when_end,
        '\n                    else -> ScriptyScreen()' + _when_end,
        1
    )
    _main_file.write_text(_main_source, encoding="utf-8")
    print("Added Scripty bottom navigation tab")
else:
    print("Scripty navigation already present")

# The existing community features already need internet; make the permission explicit.
for _manifest in _ScriptyPath("ScriptRunner/app/src/main").rglob("AndroidManifest.xml"):
    _manifest_text = _manifest.read_text(encoding="utf-8")
    if "android.permission.INTERNET" not in _manifest_text:
        _manifest_text = _manifest_text.replace(
            "<application",
            '<uses-permission android:name="android.permission.INTERNET" />\n    <application',
            1
        )
        _manifest.write_text(_manifest_text, encoding="utf-8")
        print("Added INTERNET permission")
    break
