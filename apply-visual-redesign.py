from pathlib import Path
import re

main = Path("ScriptRunner/app/src/main/java/com/example/scriptrunner/MainActivity.kt")
src = main.read_text(encoding="utf-8")
if "import androidx.compose.ui.text.font.FontWeight" not in src:
    src = re.sub(r"(?m)^import ", "import androidx.compose.ui.text.font.FontWeight\\nimport ", src, count=1)
    if "import androidx.compose.ui.text.font.FontWeight" not in src:
        raise RuntimeError("Could not insert FontWeight import")
match = re.search(r"@Composable\s+fun App\(\)\s*\{", src)
if not match: raise RuntimeError("App composable not found")
start = match.start()
brace = src.find("{", match.start())
depth = 0
i = brace
in_string = False
triple = False
escaped = False
while i < len(src):
    if not in_string and src.startswith('"""', i):
        triple = not triple
        i += 3
        continue
    ch = src[i]
    if not triple:
        if ch == '"' and not escaped: in_string = not in_string
        if not in_string:
            if ch == '{': depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
    if ch == "\\" and not escaped: escaped = True
    else: escaped = False
    i += 1
else: raise RuntimeError("Could not parse App composable")

new_app = r'''@Composable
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
    val projectRoot = ScriptFs.root(ctx)
    val projectCount = remember(refresh) { projectRoot.walkTopDown().count { it.isFile && it.extension == "js" } }
    val folderCount = remember(refresh) { (projectRoot.walkTopDown().count { it.isDirectory } - 1).coerceAtLeast(0) }
    val widgetCount = remember(refresh) { ScriptWidget.prefs(ctx).all.keys.count { it.matches(Regex("w[0-9]+")) } }

    when {
        editId != null -> WidgetEditor(editId!!) { editId = null; refresh++ }
        open != null -> Editor(open!!, settings, { update(it) }) { open = null; refresh++ }
        else -> Scaffold(
            containerColor = MaterialTheme.colorScheme.background,
            bottomBar = {
                NavigationBar(containerColor = MaterialTheme.colorScheme.surface) {
                    val names = listOf("Проекты", "Scripty", "Виджеты", "Примеры", "Сообщество", "Галерея")
                    val codes = listOf("01", "AI", "02", "03", "04", "05")
                    names.forEachIndexed { index, name ->
                        NavigationBarItem(
                            selected = tab == index,
                            onClick = { tab = index },
                            icon = { Text(codes[index], fontFamily = androidx.compose.ui.text.font.FontFamily.Monospace, style = MaterialTheme.typography.labelMedium) },
                            label = { Text(name) }
                        )
                    }
                }
            }
        ) { padding ->
            Column(Modifier.fillMaxSize().padding(padding)) {
                Row(
                    Modifier.fillMaxWidth().padding(start = 20.dp, end = 16.dp, top = 14.dp, bottom = 12.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column(Modifier.weight(1f)) {
                        Text("SR / STUDIO", style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.primary,
                            fontFamily = androidx.compose.ui.text.font.FontFamily.Monospace,
                            letterSpacing = 2.sp)
                        Spacer(Modifier.height(3.dp))
                        Text(when (tab) {
                            0 -> "Проекты"
                            1 -> "Scripty"
                            2 -> "Виджеты"
                            3 -> "Примеры кода"
                            4 -> "Сообщество"
                            else -> "Галерея и плагины"
                        }, style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.SemiBold)
                    }
                    TextButton(onClick = { showSettings = true }) {
                        Text("НАСТРОЙКИ", style = MaterialTheme.typography.labelSmall,
                            fontFamily = androidx.compose.ui.text.font.FontFamily.Monospace)
                    }
                }
                HorizontalDivider(color = MaterialTheme.colorScheme.outline.copy(alpha = 0.55f))
                if (tab == 0) {
                    Column(Modifier.fillMaxWidth().padding(horizontal = 20.dp, vertical = 14.dp)) {
                        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                            Column {
                                Text("РАБОЧЕЕ ПРОСТРАНСТВО", style = MaterialTheme.typography.labelSmall,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    fontFamily = androidx.compose.ui.text.font.FontFamily.Monospace,
                                    letterSpacing = 1.2.sp)
                                Spacer(Modifier.height(5.dp))
                                Text("Твоя среда для JavaScript.", style = MaterialTheme.typography.headlineSmall,
                                    fontWeight = FontWeight.Medium)
                            }
                            Button(
                                onClick = {
                                    val file = ScriptFs.unique(projectRoot, "Новый_скрипт.js")
                                    file.writeText(SAMPLE)
                                    refresh++
                                    open = file
                                },
                                contentPadding = PaddingValues(horizontal = 14.dp, vertical = 10.dp)
                            ) { Text("+  НОВЫЙ") }
                        }
                        Spacer(Modifier.height(14.dp))
                        HorizontalDivider(color = MaterialTheme.colorScheme.outline.copy(alpha = 0.45f))
                        Row(Modifier.fillMaxWidth().padding(vertical = 11.dp),
                            horizontalArrangement = Arrangement.SpaceBetween) {
                            listOf("СКРИПТЫ" to projectCount, "ПАПКИ" to folderCount, "ВИДЖЕТЫ" to widgetCount)
                                .forEach { (label, value) ->
                                    Column {
                                        Text(value.toString(), style = MaterialTheme.typography.titleLarge,
                                            fontFamily = androidx.compose.ui.text.font.FontFamily.Monospace,
                                            color = MaterialTheme.colorScheme.primary)
                                        Text(label, style = MaterialTheme.typography.labelSmall,
                                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                                            fontFamily = androidx.compose.ui.text.font.FontFamily.Monospace)
                                    }
                                }
                        }
                        HorizontalDivider(color = MaterialTheme.colorScheme.outline.copy(alpha = 0.45f))
                    }
                }
                when (tab) {
                    0 -> FileManagerScreen(onOpen = { open = it }, refreshKey = refresh, onPublish = {
                        publishFile = it
                        publishError = null
                    })
                    1 -> ScriptyRedesignedEntryScreen()
                    2 -> WidgetList { editId = it }
                    3 -> SnippetsScreen { snippet ->
                        val file = ScriptFs.unique(projectRoot, "snippet_" + System.currentTimeMillis() / 1000 + ".js")
                        file.writeText(snippet.code)
                        refresh++
                        tab = 0
                        Toast.makeText(ctx, "Создан \${file.name}", Toast.LENGTH_SHORT).show()
                    }
                    4 -> CommunityLibrary { communityScript ->
                        val safeBase = communityScript.title.trim()
                            .replace(Regex("[^A-Za-z0-9А-Яа-яЁё_-]+"), "_").take(48)
                            .ifBlank { "community_script" }
                        val file = ScriptFs.unique(projectRoot, "\${safeBase}.js")
                        file.writeText(communityScript.code)
                        refresh++
                        tab = 0
                        Toast.makeText(ctx, "Добавлен \${file.name}", Toast.LENGTH_SHORT).show()
                    }
                    else -> ScriptRunnerExtensionsScreen()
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
}'''
src = src[:start] + new_app + src[end:]
main.write_text(src, encoding="utf-8")

palette = {
    "B69CFF":"C7F36B", "24104F":"202817",
    "8DD6FF":"B9D98A", "08283A":"202918",
    "FFB4D2":"E6A35C", "0D0B14":"10120F",
    "15121F":"181B16", "282235":"242920",
    "F3EFFA":"E8EBDD", "C8BED8":"A9B09E",
    "716780":"454D3F"
}
for file in Path("ScriptRunner/app/src/main").rglob("*"):
    if file.is_file() and file.suffix in (".kt", ".xml"):
        try: text = file.read_text(encoding="utf-8")
        except Exception: continue
        old = text
        for a,b in palette.items(): text = text.replace(a,b)
        if text != old: file.write_text(text, encoding="utf-8")
print("Applied ScriptRunner editorial/industrial redesign.")
