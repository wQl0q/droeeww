from pathlib import Path
import json

root = Path("ScriptRunner/app/src/main/java/com/example/scriptrunner")
root.mkdir(parents=True, exist_ok=True)

# 1) Extend Scripty with dedicated analysis and generation prompt shortcuts.
scripty = root / "ScriptyRedesigned.kt"
src = scripty.read_text(encoding="utf-8")
anchor = '''        HorizontalDivider(Modifier.padding(vertical = 8.dp))
        if (messages.isEmpty()) {'''
replacement = '''        HorizontalDivider(Modifier.padding(vertical = 8.dp))
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedButton(
                onClick = { draft = "Проанализируй этот JavaScript-код. Найди синтаксические и логические ошибки, объясни их и предложи исправленный вариант. Не запускай код.\\\\n\\\\n" + draft },
                enabled = !busy,
                modifier = Modifier.weight(1f)
            ) { Text("Проверить код") }
            OutlinedButton(
                onClick = { draft = "Создай JavaScript-скрипт по моему описанию. Верни полный код в отдельном блоке, объясни как он работает и какие API ScriptRunner предполагает. Не запускай код.\\\\n\\\\n" + draft },
                enabled = !busy,
                modifier = Modifier.weight(1f)
            ) { Text("Создать скрипт") }
        }
        if (messages.isEmpty()) {'''
if "Проверить код" not in src:
    if anchor not in src:
        raise RuntimeError("Could not find Scripty chat insertion point")
    src = src.replace(anchor, replacement, 1)
scripty.write_text(src, encoding="utf-8")

# 2) Add a combined gallery and a conservative plugin registry UI.
extensions = r'''package com.example.scriptrunner

import android.appwidget.AppWidgetManager
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.widget.Toast
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import java.io.File

private data class RunnerTemplate(val title: String, val category: String, val description: String, val code: String)
private data class RunnerPlugin(val id: String, val title: String, val description: String)

private val runnerTemplates = listOf(
    RunnerTemplate("Приветствие", "Начало", "Простой скрипт с сообщением в консоли.", "console.log('Привет из ScriptRunner!');"),
    RunnerTemplate("Текущая дата", "Утилиты", "Получить и вывести текущую дату.", "const now = new Date();\nconsole.log(now.toLocaleString());"),
    RunnerTemplate("Список задач", "Инструменты", "Небольшой массив задач с выводом в консоль.", "const tasks = ['Изучить JavaScript', 'Создать виджет', 'Сохранить проект'];\ntasks.forEach((task, index) => console.log((index + 1) + '. ' + task));"),
    RunnerTemplate("Таймер", "Утилиты", "Пример таймера с периодическим сообщением.", "let seconds = 0;\nconst timer = setInterval(() => {\n  seconds++;\n  console.log('Прошло секунд: ' + seconds);\n  if (seconds >= 5) clearInterval(timer);\n}, 1000);")
)

private val runnerPlugins = listOf(
    RunnerPlugin("console-tools", "Инструменты консоли", "Дополнительные команды и форматирование вывода."),
    RunnerPlugin("json-tools", "JSON-инструменты", "Форматирование и проверка JSON."),
    RunnerPlugin("date-tools", "Дата и время", "Утилиты для работы с датами и временем.")
)

@Composable
fun ScriptRunnerExtensionsScreen() {
    val context = LocalContext.current
    var section by remember { mutableIntStateOf(0) }
    var category by remember { mutableStateOf("Все") }
    var query by remember { mutableStateOf("") }
    val prefs = remember { context.getSharedPreferences("scriptrunner_plugins", Context.MODE_PRIVATE) }
    var enabled by remember {
        mutableStateOf(runnerPlugins.associate { it.id to prefs.getBoolean(it.id, true) })
    }
    val categories = listOf("Все", "Начало", "Утилиты", "Инструменты")
    val filtered = runnerTemplates.filter {
        (category == "Все" || it.category == category) &&
            (query.isBlank() || it.title.contains(query, true) || it.description.contains(query, true))
    }

    Column(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("Галерея и расширения", style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.Bold)
        Text("Шаблоны ScriptRunner, Android-виджеты и дополнительные модули.",
            color = MaterialTheme.colorScheme.onSurfaceVariant)
        SingleChoiceSegmentedButtonRow(Modifier.fillMaxWidth()) {
            SegmentedButton(selected = section == 0, onClick = { section = 0 }, shape = SegmentedButtonDefaults.itemShape(0, 3)) { Text("Шаблоны") }
            SegmentedButton(selected = section == 1, onClick = { section = 1 }, shape = SegmentedButtonDefaults.itemShape(1, 3)) { Text("Android") }
            SegmentedButton(selected = section == 2, onClick = { section = 2 }, shape = SegmentedButtonDefaults.itemShape(2, 3)) { Text("Плагины") }
        }
        when (section) {
            0 -> {
                OutlinedTextField(query, { query = it }, Modifier.fillMaxWidth(), label = { Text("Поиск шаблонов") }, singleLine = true)
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    categories.forEach { item ->
                        FilterChip(selected = category == item, onClick = { category = item }, label = { Text(item) })
                    }
                }
                LazyColumn(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    items(filtered) { template ->
                        Card(Modifier.fillMaxWidth()) {
                            Column(Modifier.padding(14.dp)) {
                                Text(template.title, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)
                                Text(template.description, color = MaterialTheme.colorScheme.onSurfaceVariant)
                                Spacer(Modifier.height(8.dp))
                                Button(onClick = {
                                    val dir = ScriptFs.root(context)
                                    val file = File(dir, "template_" + System.currentTimeMillis() + ".js")
                                    file.writeText(template.code + "\n")
                                    Toast.makeText(context, "Шаблон добавлен в проекты", Toast.LENGTH_SHORT).show()
                                }) { Text("Добавить в проекты") }
                            }
                        }
                    }
                }
            }
            1 -> {
                LazyColumn(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    item {
                        Card(Modifier.fillMaxWidth()) {
                            Column(Modifier.padding(16.dp)) {
                                Text("ScriptRunner: быстрый виджет", style = MaterialTheme.typography.titleLarge)
                                Text("Показывает дату и время на главном экране Android. Добавляется через системный выбор виджетов.",
                                    color = MaterialTheme.colorScheme.onSurfaceVariant)
                                Spacer(Modifier.height(10.dp))
                                Button(onClick = {
                                    val manager = AppWidgetManager.getInstance(context)
                                    val provider = ComponentName(context, ScriptRunnerHomeWidget::class.java)
                                    val intent = Intent("android.appwidget.action.APPWIDGET_PICK").apply {
                                        putExtra(AppWidgetManager.EXTRA_APPWIDGET_PROVIDER, provider)
                                    }
                                    context.startActivity(intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                                }) { Text("Открыть выбор виджетов") }
                            }
                        }
                    }
                    item {
                        Text("Другие Android-виджеты можно будет добавить сюда по мере появления готовых модулей.",
                            color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            }
            else -> {
                LazyColumn(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    items(runnerPlugins) { plugin ->
                        val isOn = enabled[plugin.id] ?: true
                        Card(Modifier.fillMaxWidth()) {
                            Row(Modifier.fillMaxWidth().padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
                                Column(Modifier.weight(1f)) {
                                    Text(plugin.title, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)
                                    Text(plugin.description, color = MaterialTheme.colorScheme.onSurfaceVariant)
                                    Text(if (isOn) "Включён" else "Выключен", style = MaterialTheme.typography.labelSmall,
                                        color = if (isOn) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant)
                                }
                                Switch(checked = isOn, onCheckedChange = { value ->
                                    enabled = enabled + (plugin.id to value)
                                    prefs.edit().putBoolean(plugin.id, value).apply()
                                })
                            }
                        }
                    }
                    item {
                        Text("Это базовый реестр встроенных плагинов. Загрузка стороннего исполняемого кода пока отключена — плагины не получают скрытый доступ к файлам или сети.",
                            style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            }
        }
    }
}
'''
extensions = extensions.replace(
    "@Composable\nfun ScriptRunnerExtensionsScreen()",
    "@OptIn(ExperimentalMaterial3Api::class)\n@Composable\nfun ScriptRunnerExtensionsScreen()",
    1
)
(root / "ScriptRunnerExtensions.kt").write_text(extensions, encoding="utf-8")

# 3) Add a native Android App Widget provider. It is separate from JS widgets.
res = Path("ScriptRunner/app/src/main/res")
(res / "layout").mkdir(parents=True, exist_ok=True)
(res / "xml").mkdir(parents=True, exist_ok=True)
(res / "layout/scriptrunner_home_widget.xml").write_text(r'''<?xml version="1.0" encoding="utf-8"?>
<LinearLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:layout_width="match_parent"
    android:layout_height="match_parent"
    android:orientation="vertical"
    android:gravity="center_vertical"
    android:padding="16dp"
    android:background="#20242C">
    <TextView
        android:id="@+id/widget_title"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:text="ScriptRunner"
        android:textColor="#FFFFFF"
        android:textSize="16sp"
        android:textStyle="bold" />
    <TextView
        android:id="@+id/widget_date"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:layout_marginTop="6dp"
        android:textColor="#D8E2F0"
        android:textSize="13sp"
        android:text="Дата" />
    <TextView
        android:id="@+id/widget_time"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:textColor="#FFFFFF"
        android:textSize="24sp"
        android:textStyle="bold"
        android:text="Время" />
</LinearLayout>
''', encoding="utf-8")
(res / "xml/scriptrunner_home_widget_info.xml").write_text(r'''<?xml version="1.0" encoding="utf-8"?>
<appwidget-provider xmlns:android="http://schemas.android.com/apk/res/android"
    android:minWidth="160dp"
    android:minHeight="90dp"
    android:updatePeriodMillis="1800000"
    android:initialLayout="@layout/scriptrunner_home_widget"
    android:resizeMode="horizontal|vertical"
    android:widgetCategory="home_screen" />
''', encoding="utf-8")

widget = r'''package com.example.scriptrunner

import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.Context
import android.widget.RemoteViews
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

class ScriptRunnerHomeWidget : AppWidgetProvider() {
    override fun onUpdate(context: Context, manager: AppWidgetManager, ids: IntArray) {
        val date = SimpleDateFormat("EEE, d MMM", Locale.getDefault()).format(Date())
        val time = SimpleDateFormat("HH:mm", Locale.getDefault()).format(Date())
        ids.forEach { id ->
            val views = RemoteViews(context.packageName, R.layout.scriptrunner_home_widget)
            views.setTextViewText(R.id.widget_date, date)
            views.setTextViewText(R.id.widget_time, time)
            manager.updateAppWidget(id, views)
        }
    }
}
'''
(root / "ScriptRunnerHomeWidget.kt").write_text(widget, encoding="utf-8")

# Register the widget receiver and metadata in the real app manifest.
manifest = next(Path("ScriptRunner/app/src/main").rglob("AndroidManifest.xml"))
m = manifest.read_text(encoding="utf-8")
if "ScriptRunnerHomeWidget" not in m:
    receiver = '''
        <receiver
            android:name=".ScriptRunnerHomeWidget"
            android:exported="true">
            <intent-filter>
                <action android:name="android.appwidget.action.APPWIDGET_UPDATE" />
            </intent-filter>
            <meta-data
                android:name="android.appwidget.provider"
                android:resource="@xml/scriptrunner_home_widget_info" />
        </receiver>
'''
    m = m.replace("</application>", receiver + "    </application>", 1)
    manifest.write_text(m, encoding="utf-8")

# Add a dedicated Extensions tab after Scripty in the dashboard.
main = root / "MainActivity.kt"
ms = main.read_text(encoding="utf-8")
if 'label = { Text("Галерея") }' not in ms:
    nav_anchor = 'NavigationBarItem(selected = tab == 4, onClick = { tab = 4 },\n                        icon = { Text("✦") }, label = { Text("Scripty") })'
    if nav_anchor not in ms:
        raise RuntimeError("Could not find Scripty navigation item in MainActivity")
    ms = ms.replace(nav_anchor, nav_anchor + '''
                    NavigationBarItem(selected = tab == 5, onClick = { tab = 5 },
                        icon = { Text("▧") }, label = { Text("Галерея") })''', 1)
    ms = ms.replace(
        '3 -> "Библиотека сообщества"; else -> "Scripty — AI-помощник" },',
        '3 -> "Библиотека сообщества"; 4 -> "Scripty — AI-помощник"; else -> "Галерея и плагины" },',
        1
    )
    ms = ms.replace(
        '                    else -> ScriptyRedesignedEntryScreen()',
        '                    4 -> ScriptyRedesignedEntryScreen()\n                    else -> ScriptRunnerExtensionsScreen()',
        1
    )
    main.write_text(ms, encoding="utf-8")

print("Added Scripty code tools, combined widget/template gallery, native Android home widget and plugin registry.")
