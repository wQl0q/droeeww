from pathlib import Path

base = Path("ScriptRunner/app/src/main/java/com/example/scriptrunner")
main = base / "MainActivity.kt"
src = main.read_text(encoding="utf-8")

pairs = [
('val names = listOf("Проекты", "Scripty", "Виджеты", "Примеры", "Сообщество", "Галерея", "Обучение")',
 'val names = listOf("Проекты", "Scripty", "Виджеты", "Примеры", "Сообщество", "Галерея", "Обучение", "App Builder")'),
('val codes = listOf("01", "AI", "02", "03", "04", "05", "LEARN")',
 'val codes = listOf("01", "AI", "02", "03", "04", "05", "LEARN", "APP")'),
('                            else -> "Обучение"',
 '                            6 -> "Обучение"\n                            else -> "App Builder"'),
('                    else -> LearningHubScreen(onOpenEditor = { file -> open = file; refresh++ }, onOpenMentor = { tab = 1 })',
 '                    6 -> LearningHubScreen(onOpenEditor = { file -> open = file; refresh++ }, onOpenMentor = { tab = 1 })\n                    else -> AppBuilderScreen()')
]
for old, new in pairs:
    if old in src: src = src.replace(old, new, 1)
    elif new not in src: raise RuntimeError("App Builder navigation anchor missing: " + old[:60])

button_anchor = 'Stack.prototype.addText'
button_api = '''Stack.prototype.addButton = function (title, action) {
  var o = { type: 'button', title: String(title), action: action ? String(action) : '' };
  this.items.push(o); return o; };
'''
# The JavaScript runtime is not necessarily embedded in MainActivity.kt.
# Search all Kotlin source files and patch the file that actually owns Stack.
runtime_files = list(base.rglob("*.kt"))
runtime_file = next((p for p in runtime_files
                     if button_anchor in p.read_text(encoding="utf-8")), None)
if runtime_file is None:
    raise RuntimeError("Could not locate Stack API in Kotlin runtime sources")
runtime_src = runtime_file.read_text(encoding="utf-8")
if "Stack.prototype.addButton" not in runtime_src:
    runtime_src = runtime_src.replace(button_anchor, button_api + button_anchor, 1)
    runtime_file.write_text(runtime_src, encoding="utf-8")
print("Installed addButton API in " + str(runtime_file))

main.write_text(src, encoding="utf-8")

builder = r'''package com.example.scriptrunner

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.io.File

private val appBuilderStarter = """// JavaScript -> нативный Android Preview
var app = new ListWidget();
app.backgroundColor = "#17191f";

var title = app.addText("Моё приложение");
title.textSize = 24;
title.bold = true;

app.addText("Это интерфейс Android на Jetpack Compose.");

app.addButton("Нажми меня", "toast('Привет из моего приложения!')");
app.addText("Измени код и снова нажми Preview.");
Script.setWidget(app);
"""

@Composable
fun AppBuilderScreen() {
    val context = LocalContext.current
    val root = remember { File(context.filesDir, "app_projects").apply { mkdirs() } }
    val scope = rememberCoroutineScope()
    var projects by remember { mutableStateOf(root.listFiles()?.filter { it.isDirectory }?.sortedBy { it.name } ?: emptyList()) }
    var selected by remember { mutableStateOf<File?>(null) }
    var code by remember { mutableStateOf("") }
    var preview by remember { mutableStateOf<JSONObject?>(null) }
    var output by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var showCreate by remember { mutableStateOf(false) }
    var newName by remember { mutableStateOf("Моё приложение") }

    fun refresh() { projects = root.listFiles()?.filter { it.isDirectory }?.sortedBy { it.name } ?: emptyList() }
    fun openProject(folder: File) {
        selected = folder
        val source = File(folder, "main.js")
        if (!source.exists()) source.writeText(appBuilderStarter)
        code = source.readText()
        preview = null
        output = ""
    }
    fun closeProject() {
        selected?.let { File(it, "main.js").writeText(code) }
        selected = null
        preview = null
        refresh()
    }

    BackHandler(enabled = selected != null) { closeProject() }

    if (selected == null) {
        Column(Modifier.fillMaxSize().padding(16.dp)) {
            Text("APP BUILDER", color = MaterialTheme.colorScheme.primary,
                style = MaterialTheme.typography.labelSmall, fontFamily = FontFamily.Monospace)
            Text("Нативные приложения", style = MaterialTheme.typography.headlineSmall)
            Text("Создавай интерфейсы на JavaScript и запускай их как Android Preview.",
                color = MaterialTheme.colorScheme.onSurfaceVariant)
            Spacer(Modifier.height(16.dp))
            Button(onClick = { showCreate = true }, modifier = Modifier.fillMaxWidth()) { Text("+ Новый проект") }
            Spacer(Modifier.height(12.dp))
            if (projects.isEmpty()) Text("Пока нет проектов. Создай первый проект.",
                color = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.padding(vertical = 24.dp))
            LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                items(projects, key = { it.absolutePath }) { folder ->
                    Card(Modifier.fillMaxWidth().clickable { openProject(folder) }) {
                        Row(Modifier.fillMaxWidth().padding(16.dp), horizontalArrangement = Arrangement.SpaceBetween) {
                            Column(Modifier.weight(1f)) {
                                Text(folder.name, style = MaterialTheme.typography.titleMedium)
                                Text("main.js · JavaScript project", color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    style = MaterialTheme.typography.labelSmall)
                            }
                            Text("Открыть", color = MaterialTheme.colorScheme.primary)
                        }
                    }
                }
            }
        }
        if (showCreate) AlertDialog(
            onDismissRequest = { showCreate = false },
            title = { Text("Новый проект") },
            text = { OutlinedTextField(newName, { newName = it }, label = { Text("Название") }, singleLine = true) },
            confirmButton = {
                TextButton(onClick = {
                    val safe = newName.trim().replace(Regex("[^A-Za-zА-Яа-я0-9 _-]"), "").take(40)
                    if (safe.isNotBlank()) {
                        val folder = File(root, safe)
                        if (!folder.exists()) { folder.mkdirs(); File(folder, "main.js").writeText(appBuilderStarter) }
                        showCreate = false
                        openProject(folder)
                    }
                }) { Text("Создать") }
            },
            dismissButton = { TextButton(onClick = { showCreate = false }) { Text("Отмена") } }
        )
    } else {
        Column(Modifier.fillMaxSize().systemBarsPadding().imePadding().padding(10.dp)) {
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                TextButton(onClick = { closeProject() }) { Text("‹ Проекты") }
                Text(selected?.name ?: "Проект", style = MaterialTheme.typography.titleMedium)
                Button(enabled = !busy, onClick = {
                    val folder = selected ?: return@Button
                    File(folder, "main.js").writeText(code)
                    busy = true
                    output = ""
                    scope.launch {
                        val result = withContext(Dispatchers.IO) {
                            var logs = ""
                            val json = Runner.run(context, code) { line -> logs += line + "\n" }
                            Pair(json, logs)
                        }
                        output = result.second
                        preview = try { result.first?.let { JSONObject(it) } } catch (e: Exception) {
                            output += "\nОшибка интерфейса: \${e.message}"
                            null
                        }
                        if (result.first == null) output += "\nСкрипт не вызвал Script.setWidget()."
                        busy = false
                    }
                }) { Text(if (busy) "Запуск…" else "▶ Preview") }
            }
            Text("JavaScript · main.js", style = MaterialTheme.typography.labelSmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant)
            OutlinedTextField(value = code, onValueChange = { code = it },
                modifier = Modifier.weight(1f).fillMaxWidth(),
                textStyle = TextStyle(fontFamily = FontFamily.Monospace, fontSize = 12.sp),
                label = { Text("Код приложения") })
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                TextButton(onClick = { selected?.let { File(it, "main.js").writeText(code) } }) { Text("Сохранить") }
                Text("Предпросмотр", style = MaterialTheme.typography.labelSmall)
            }
            if (output.isNotBlank()) Text(output, Modifier.fillMaxWidth().heightIn(max = 70.dp),
                fontFamily = FontFamily.Monospace, fontSize = 11.sp, color = MaterialTheme.colorScheme.error)
            preview?.let { NativeAppPreview(it) }
        }
    }
}

@Composable
private fun NativeAppPreview(spec: JSONObject) {
    val context = LocalContext.current
    val items = spec.optJSONArray("items") ?: JSONArray()
    val bg = runCatching { android.graphics.Color.parseColor(spec.optString("backgroundColor", "#202127")) }
        .getOrDefault(android.graphics.Color.DKGRAY)
    Card(Modifier.fillMaxWidth().heightIn(max = 270.dp),
        colors = CardDefaults.cardColors(containerColor = androidx.compose.ui.graphics.Color(bg))) {
        Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("ANDROID PREVIEW", style = MaterialTheme.typography.labelSmall,
                color = MaterialTheme.colorScheme.primary, fontFamily = FontFamily.Monospace)
            for (i in 0 until items.length()) {
                val item = items.optJSONObject(i) ?: continue
                when (item.optString("type")) {
                    "text" -> {
                        val color = runCatching { android.graphics.Color.parseColor(item.optString("textColor", "#ffffff")) }
                            .getOrDefault(android.graphics.Color.WHITE)
                        Text(item.optString("text"), color = androidx.compose.ui.graphics.Color(color),
                            fontSize = item.optDouble("textSize", 14.0).toFloat().coerceIn(8f, 32f).sp,
                            fontWeight = if (item.optBoolean("bold")) androidx.compose.ui.text.font.FontWeight.Bold else androidx.compose.ui.text.font.FontWeight.Normal)
                    }
                    "button" -> Button(onClick = {
                        val action = item.optString("action")
                        if (action.isNotBlank()) Runner.run(context, action) { }
                    }) { Text(item.optString("title", "Кнопка")) }
                    "spacer" -> Spacer(Modifier.height(item.optDouble("size", 8.0).toFloat().coerceIn(0f, 32f).dp))
                }
            }
        }
    }
}
'''
(base / "AppBuilderScreen.kt").write_text(builder, encoding="utf-8")
print("App Builder screen and navigation installed.")
