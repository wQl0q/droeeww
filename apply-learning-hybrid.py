from pathlib import Path
base = Path("ScriptRunner/app/src/main/java/com/example/scriptrunner")
main = base / "MainActivity.kt"
src = main.read_text(encoding="utf-8")
src = src.replace(
    'val names = listOf("Проекты", "Scripty", "Виджеты", "Примеры", "Сообщество", "Галерея")',
    'val names = listOf("Проекты", "Scripty", "Виджеты", "Примеры", "Сообщество", "Галерея", "Обучение")'
)
src = src.replace(
    'val codes = listOf("01", "AI", "02", "03", "04", "05")',
    'val codes = listOf("01", "AI", "02", "03", "04", "05", "LEARN")'
)
src = src.replace(
    '                            else -> "Галерея и плагины"\n                        }, style = MaterialTheme.typography.headlineMedium',
    '                            5 -> "Галерея и плагины"\n                            else -> "Обучение"\n                        }, style = MaterialTheme.typography.headlineMedium'
)
src = src.replace(
    '                    else -> ScriptRunnerExtensionsScreen()\n                }',
    '                    5 -> ScriptRunnerExtensionsScreen()\n                    else -> LearningHubScreen(onOpenEditor = { file -> open = file; refresh++ }, onOpenMentor = { tab = 1 })\n                }'
)
if "LearningHubScreen(" not in src:
    raise RuntimeError("Learning hub navigation anchors were not found")
main.write_text(src, encoding="utf-8")

learning = r'''package com.example.scriptrunner
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.widget.Toast
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File

private data class LearnLesson(val id: String, val title: String, val concept: String,
    val task: String, val starter: String, val hint: String, val expected: String)

private val learnLessons = listOf(
    LearnLesson("vars", "Переменные", "Переменная хранит значение. const используют для постоянных значений, let — для изменяемых.",
        "Создай name со значением «Мира» и выведи «Привет, Мира!».",
        "const name = \"Мира\";\nconsole.log(\"Привет, \" + name + \"!\");",
        "Соедини текст и переменную оператором +.", "Привет, Мира!"),
    LearnLesson("if", "Условия if / else", "Условие выбирает, какой блок кода выполнить. else срабатывает, когда if ложно.",
        "Если age не меньше 18, выведи «Доступ разрешён».",
        "const age = 20;\nif (age >= 18) {\n console.log(\"Доступ разрешён\");\n} else {\n console.log(\"Доступ закрыт\");\n}",
        "Оператор «не меньше» — это >=.", "Доступ разрешён"),
    LearnLesson("loops", "Цикл for", "Цикл повторяет действия. В for задаются старт, условие и изменение счётчика.",
        "Выведи числа 1, 2 и 3 — каждое с новой строки.",
        "for (let i = 1; i <= 3; i++) {\n console.log(i);\n}",
        "Начни с 1, продолжай пока i <= 3 и увеличивай i через i++.", "1\n2\n3"),
    LearnLesson("functions", "Функции", "Функция объединяет действия. Параметры передают данные, return возвращает результат.",
        "Создай double(number), которая возвращает число, умноженное на 2. Проверь на 4.",
        "function double(number) {\n return number * 2;\n}\nconsole.log(double(4));",
        "Внутри функции используй return.", "8")
)

@Composable
fun LearningHubScreen(onOpenEditor: (File) -> Unit, onOpenMentor: () -> Unit) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val prefs = remember { context.getSharedPreferences("learning_progress", Context.MODE_PRIVATE) }
    var done by remember { mutableStateOf(prefs.getStringSet("done", emptySet())?.toSet() ?: emptySet()) }
    var selected by remember { mutableStateOf(learnLessons.first().id) }
    val lesson = learnLessons.first { it.id == selected }
    var code by remember(selected) { mutableStateOf(lesson.starter) }
    var hint by remember(selected) { mutableStateOf(false) }
    var output by remember { mutableStateOf("") }
    var running by remember { mutableStateOf(false) }
    var passed by remember { mutableStateOf(false) }

    Column(Modifier.fillMaxSize().padding(16.dp)) {
        Text("ТРАЕКТОРИЯ ОБУЧЕНИЯ", color = MaterialTheme.colorScheme.primary,
            style = MaterialTheme.typography.labelSmall, fontFamily = FontFamily.Monospace)
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
            Text("JavaScript с нуля", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.SemiBold)
            Text(done.size.toString() + "/" + learnLessons.size, fontFamily = FontFamily.Monospace)
        }
        LinearProgressIndicator(progress = { done.size.toFloat() / learnLessons.size }, modifier = Modifier.fillMaxWidth())
        Text("Пройдено уроков", style = MaterialTheme.typography.labelSmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant)
        Spacer(Modifier.height(8.dp))
        LazyColumn(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            item { Text("План курса", style = MaterialTheme.typography.titleMedium) }
            items(learnLessons) { item ->
                Card(Modifier.fillMaxWidth().clickable { selected = item.id; output = ""; passed = false },
                    colors = CardDefaults.cardColors(containerColor =
                        if (selected == item.id) MaterialTheme.colorScheme.secondaryContainer else MaterialTheme.colorScheme.surface)) {
                    Row(Modifier.fillMaxWidth().padding(12.dp), horizontalArrangement = Arrangement.SpaceBetween) {
                        Text(item.title, fontWeight = FontWeight.SemiBold)
                        Text(if (done.contains(item.id)) "ГОТОВО" else "→", color = MaterialTheme.colorScheme.primary)
                    }
                }
            }
            item {
                HorizontalDivider(Modifier.padding(vertical = 4.dp))
                Text(lesson.title, style = MaterialTheme.typography.titleLarge)
                Text(lesson.concept, style = MaterialTheme.typography.bodyMedium)
                Spacer(Modifier.height(8.dp))
                Text("ЗАДАНИЕ", color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.labelSmall)
                Text(lesson.task)
                OutlinedTextField(code, { code = it; passed = false }, Modifier.fillMaxWidth().heightIn(min = 120.dp),
                    textStyle = MaterialTheme.typography.bodySmall.copy(fontFamily = FontFamily.Monospace),
                    label = { Text("Твой JavaScript") }, enabled = !running)
                TextButton(onClick = { hint = !hint }) { Text(if (hint) "Скрыть подсказку" else "Подсказка") }
                if (hint) Text(lesson.hint, color = MaterialTheme.colorScheme.onSurfaceVariant)
                Button(onClick = {
                    running = true
                    scope.launch {
                        val result = withContext(Dispatchers.IO) {
                            val lines = mutableListOf<String>()
                            Runner.run(context, code) { line -> synchronized(lines) { lines.add(line) } }
                            synchronized(lines) { lines.joinToString("\n") }
                        }
                        output = result
                        passed = result.contains(lesson.expected)
                        if (passed) {
                            done = done + lesson.id
                            prefs.edit().putStringSet("done", done).apply()
                        }
                        running = false
                    }
                }, enabled = !running && code.isNotBlank(), modifier = Modifier.fillMaxWidth()) {
                    Text(if (running) "Проверка…" else "Запустить и проверить")
                }
                if (output.isNotBlank()) {
                    Text(if (passed) "Задание выполнено" else "Вывод консоли",
                        color = if (passed) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant)
                    Text(output, fontFamily = FontFamily.Monospace, style = MaterialTheme.typography.bodySmall)
                }
                if (passed) Text("Урок отмечен как пройденный.", color = MaterialTheme.colorScheme.primary)
                OutlinedButton(onClick = {
                    val file = ScriptFs.unique(ScriptFs.root(context), "lesson_" + lesson.id + ".js")
                    file.writeText(code + "\n")
                    onOpenEditor(file)
                }, modifier = Modifier.fillMaxWidth()) { Text("Продолжить в редакторе") }
                OutlinedButton(onClick = {
                    val clipboard = context.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                    val prompt = "Объясни тему " + lesson.title + " пошагово. Сначала дай подсказку, не показывай решение сразу. Мой код:\n\n" + code
                    clipboard.setPrimaryClip(ClipData.newPlainText("Scripty", prompt))
                    Toast.makeText(context, "Вопрос скопирован. Вставь его в Scripty.", Toast.LENGTH_SHORT).show()
                    onOpenMentor()
                }, modifier = Modifier.fillMaxWidth()) { Text("Разобрать тему с Scripty") }
                Spacer(Modifier.height(16.dp))
            }
        }
    }
}
'''
(base / "LearningHub.kt").write_text(learning, encoding="utf-8")
print("Added four beginner JavaScript lessons, runnable practice, saved progress, editor and Scripty handoff.")
