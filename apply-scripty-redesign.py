from pathlib import Path

root = Path("ScriptRunner/app/src/main/java/com/example/scriptrunner")
root.mkdir(parents=True, exist_ok=True)

source = r'''package com.example.scriptrunner

import android.app.DownloadManager
import android.content.Context
import android.net.Uri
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
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.io.RandomAccessFile

private data class ScriptyUiModel(
    val id: String, val title: String, val size: String, val file: String,
    val url: String, val minimumBytes: Long
)
private data class ScriptyUiMessage(val role: String, val text: String)

private val scriptyUiModels = listOf(
    ScriptyUiModel("qwen3-0.6b-q4", "Qwen3 0.6B", "≈ 480 МБ",
        "Qwen_Qwen3-0.6B-Q4_K_M.gguf",
        "https://huggingface.co/bartowski/Qwen_Qwen3-0.6B-GGUF/resolve/main/Qwen3-0.6B-Q4_K_M.gguf", 450_000_000L),
    ScriptyUiModel("qwen3-1.7b-q4", "Qwen3 1.7B", "≈ 1,28 ГБ",
        "Qwen3-1.7B-Q4_K_M.gguf",
        "https://huggingface.co/ggml-org/Qwen3-1.7B-GGUF/resolve/main/Qwen3-1.7B-Q4_K_M.gguf", 1_200_000_000L),
    ScriptyUiModel("qwen3-4b-q4", "Qwen3 4B", "≈ 2,5 ГБ",
        "Qwen3-4B-Q4_K_M.gguf",
        "https://huggingface.co/ggml-org/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf", 2_350_000_000L)
)

private fun scriptyUiModelFile(context: Context, model: ScriptyUiModel): File {
    val dir = File(context.getExternalFilesDir(null) ?: context.filesDir, "scripty/models")
    if (!dir.exists()) dir.mkdirs()
    return File(dir, model.file)
}

@Composable
fun ScriptyRedesignedEntryScreen() {
    val context = LocalContext.current
    val prefs = remember { context.getSharedPreferences("scripty_settings", Context.MODE_PRIVATE) }
    var selectedId by remember {
        mutableStateOf(prefs.getString("preferred_local_model", null) ?: scriptyUiModels.first().id)
    }
    var settings by remember { mutableStateOf(false) }
    var refresh by remember { mutableIntStateOf(0) }
    val model = scriptyUiModels.firstOrNull { it.id == selectedId } ?: scriptyUiModels.first()
    val file = remember(selectedId, refresh) { scriptyUiModelFile(context, model) }

    if (settings || !file.exists()) {
        ScriptyRedesignedSettings(
            selectedId = selectedId,
            onSelect = {
                selectedId = it
                prefs.edit().putString("preferred_local_model", it).apply()
                refresh++
            },
            onBack = { settings = false },
            onDownloaded = { refresh++ },
            showBack = settings && file.exists()
        )
    } else {
        ScriptyRedesignedChat(modelName = model.title, modelFile = file, onSettings = { settings = true })
    }
}

@Composable
private fun ScriptyRedesignedSettings(
    selectedId: String,
    onSelect: (String) -> Unit,
    onBack: () -> Unit,
    onDownloaded: () -> Unit,
    showBack: Boolean
) {
    val context = LocalContext.current
    val manager = remember { context.getSystemService(Context.DOWNLOAD_SERVICE) as DownloadManager }
    var downloadId by remember { mutableLongStateOf(-1L) }
    var progress by remember { mutableIntStateOf(0) }
    var status by remember { mutableStateOf("") }
    var downloading by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }
    val model = scriptyUiModels.first { it.id == selectedId }
    val file = remember(selectedId) { scriptyUiModelFile(context, model) }

    LaunchedEffect(downloadId) {
        if (downloadId < 0L) return@LaunchedEffect
        while (downloading) {
            var state = DownloadManager.STATUS_FAILED
            var got = 0L
            var total = -1L
            var reason = 0
            manager.query(DownloadManager.Query().setFilterById(downloadId))?.use { cursor ->
                if (cursor.moveToFirst()) {
                    state = cursor.getInt(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS))
                    got = cursor.getLong(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_BYTES_DOWNLOADED_SO_FAR))
                    total = cursor.getLong(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_TOTAL_SIZE_BYTES))
                    reason = cursor.getInt(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_REASON))
                }
            }
            if (total > 0) progress = ((got * 100L) / total).toInt().coerceIn(0, 100)
            when (state) {
                DownloadManager.STATUS_PENDING -> status = "Подготовка загрузки…"
                DownloadManager.STATUS_RUNNING -> status = "Загрузка модели…"
                DownloadManager.STATUS_PAUSED -> status = "Загрузка приостановлена"
                DownloadManager.STATUS_SUCCESSFUL -> {
                    val part = File(file.parentFile, file.name + ".part")
                    val valid = part.exists() && part.length() >= model.minimumBytes &&
                        try {
                            RandomAccessFile(part, "r").use {
                                val magic = ByteArray(4)
                                it.readFully(magic)
                                String(magic, Charsets.US_ASCII) == "GGUF"
                            }
                        } catch (_: Exception) { false }
                    if (valid && part.renameTo(file)) {
                        status = "Модель загружена и проверена."
                        downloading = false
                        onDownloaded()
                    } else {
                        error = "Файл неполный или повреждён. Попробуй загрузить ещё раз."
                        downloading = false
                        part.delete()
                    }
                    break
                }
                DownloadManager.STATUS_FAILED -> {
                    error = "Загрузка не удалась. Код: $reason"
                    downloading = false
                    break
                }
            }
            delay(1000)
        }
    }

    Column(Modifier.fillMaxSize().padding(20.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("Настройки Scripty", style = MaterialTheme.typography.headlineMedium)
                Text("Локальный режим · Worker не нужен", color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            if (showBack) TextButton(onClick = onBack) { Text("Назад") }
        }
        Text("Локальная модель", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.SemiBold)
        scriptyUiModels.forEach { item ->
            val active = item.id == selectedId
            Card(
                onClick = { if (!downloading) onSelect(item.id) },
                modifier = Modifier.fillMaxWidth(),
                colors = CardDefaults.cardColors(
                    containerColor = if (active) MaterialTheme.colorScheme.secondaryContainer
                    else MaterialTheme.colorScheme.surfaceVariant
                )
            ) {
                Row(Modifier.fillMaxWidth().padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
                    RadioButton(selected = active, onClick = { if (!downloading) onSelect(item.id) })
                    Column(Modifier.weight(1f)) {
                        Text(item.title, fontWeight = FontWeight.SemiBold)
                        Text(item.size, style = MaterialTheme.typography.bodySmall)
                    }
                }
            }
        }
        if (file.exists()) {
            Text("Файл модели найден: \${file.length() / 1_000_000} МБ", color = MaterialTheme.colorScheme.primary)
            Button(onClick = onBack, modifier = Modifier.fillMaxWidth()) { Text("Вернуться в чат") }
        } else {
            Button(
                onClick = {
                    error = null
                    val part = File(file.parentFile, file.name + ".part")
                    part.delete()
                    val request = DownloadManager.Request(Uri.parse(model.url))
                        .setTitle("Scripty — \${model.title}")
                        .setDescription("Загрузка локальной модели")
                        .setMimeType("application/octet-stream")
                        .setAllowedOverRoaming(false)
                        .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
                        .setDestinationInExternalFilesDir(context, null, "scripty/models/\${model.file}.part")
                    downloadId = manager.enqueue(request)
                    downloading = true
                    status = "Загрузка поставлена в очередь…"
                },
                enabled = !downloading,
                modifier = Modifier.fillMaxWidth()
            ) { Text("Загрузить \${model.title}") }
        }
        if (downloading) {
            LinearProgressIndicator(progress = { progress / 100f }, modifier = Modifier.fillMaxWidth())
            Text("$status  $progress%")
        }
        error?.let { Text(it, color = MaterialTheme.colorScheme.error) }
        Text(
            "Облачные запросы здесь не используются. Текст переписки остаётся на устройстве.",
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
    }
}

@Composable
private fun ScriptyRedesignedChat(modelName: String, modelFile: File, onSettings: () -> Unit) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val messages = remember { mutableStateListOf<ScriptyUiMessage>() }
    var draft by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }

    Column(Modifier.fillMaxSize().padding(horizontal = 16.dp, vertical = 10.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("Scripty", style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.Bold)
                Text("$modelName · локально", style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.primary)
            }
            TextButton(onClick = onSettings) { Text("Настройки") }
        }
        HorizontalDivider(Modifier.padding(vertical = 8.dp))
        if (messages.isEmpty()) {
            Column(
                Modifier.weight(1f).fillMaxWidth(),
                verticalArrangement = Arrangement.Center,
                horizontalAlignment = Alignment.CenterHorizontally
            ) {
                Text("Чем помочь с кодом?", style = MaterialTheme.typography.titleLarge)
                Text("Опиши задачу или вставь JavaScript-код. Ответ генерируется локально.",
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
        } else {
            LazyColumn(Modifier.weight(1f).fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                items(messages) { message ->
                    val user = message.role == "user"
                    Card(
                        modifier = Modifier.fillMaxWidth(),
                        colors = CardDefaults.cardColors(
                            containerColor = if (user) MaterialTheme.colorScheme.secondaryContainer
                            else MaterialTheme.colorScheme.surfaceVariant
                        )
                    ) {
                        Column(Modifier.padding(12.dp)) {
                            Text(if (user) "Ты" else "Scripty", fontWeight = FontWeight.SemiBold)
                            Spacer(Modifier.height(4.dp))
                            Text(message.text)
                        }
                    }
                }
                if (busy) item { LinearProgressIndicator(Modifier.fillMaxWidth()) }
            }
        }
        error?.let { Text(it, color = MaterialTheme.colorScheme.error) }
        Row(verticalAlignment = Alignment.Bottom, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedTextField(
                value = draft, onValueChange = { draft = it }, modifier = Modifier.weight(1f),
                placeholder = { Text("Напиши сообщение…") }, enabled = !busy, maxLines = 5
            )
            Button(
                onClick = {
                    val prompt = draft.trim()
                    if (prompt.isNotEmpty() && !busy) {
                        draft = ""
                        error = null
                        messages.add(ScriptyUiMessage("user", prompt))
                        busy = true
                        scope.launch {
                            try {
                                val history = messages.map { it.role to it.text }
                                val answer = withContext(Dispatchers.IO) {
                                    ScriptyLocalAI.generate(context, modelFile.absolutePath, history)
                                }
                                messages.add(ScriptyUiMessage("assistant", answer))
                            } catch (e: Exception) {
                                error = e.message ?: "Не удалось получить ответ локальной модели."
                            } finally {
                                busy = false
                            }
                        }
                    }
                },
                enabled = !busy && draft.isNotBlank() && modelFile.exists()
            ) { Text("Отправить") }
        }
    }
}
'''

(root / "ScriptyRedesigned.kt").write_text(source, encoding="utf-8")
main = root / "MainActivity.kt"
text = main.read_text(encoding="utf-8")
text = text.replace("else -> ScriptyEntryScreen()", "else -> ScriptyRedesignedEntryScreen()", 1)
if "else -> ScriptyRedesignedEntryScreen()" not in text:
    raise RuntimeError("Could not switch MainActivity to the redesigned Scripty screen")
main.write_text(text, encoding="utf-8")
print("Installed standalone Scripty chat/settings UI.")
