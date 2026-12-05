from pathlib import Path
import re

root = Path("ScriptRunner/app/src/main/java/com/example/scriptrunner")
root.mkdir(parents=True, exist_ok=True)

source = r'''package com.example.scriptrunner

import android.app.DownloadManager
import android.content.Context
import android.net.Uri
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.delay
import java.io.File
import java.io.RandomAccessFile

private data class ScriptyModel(
    val id: String,
    val name: String,
    val size: String,
    val fileName: String,
    val url: String,
    val minimumBytes: Long,
    val description: String
)

private val scriptyModels = listOf(
    ScriptyModel(
        "qwen3-0.6b-q4", "Qwen3 0.6B Q4_K_M", "≈ 480 МБ",
        "Qwen_Qwen3-0.6B-Q4_K_M.gguf",
        "https://huggingface.co/bartowski/Qwen_Qwen3-0.6B-GGUF/resolve/main/Qwen3-0.6B-Q4_K_M.gguf",
        450_000_000L, "Компактная модель для простых запросов."
    ),
    ScriptyModel(
        "qwen3-1.7b-q4", "Qwen3 1.7B Q4_K_M", "≈ 1,28 ГБ",
        "Qwen3-1.7B-Q4_K_M.gguf",
        "https://huggingface.co/ggml-org/Qwen3-1.7B-GGUF/resolve/main/Qwen3-1.7B-Q4_K_M.gguf",
        1_200_000_000L, "Баланс размера и возможностей."
    ),
    ScriptyModel(
        "qwen3-4b-q4", "Qwen3 4B Q4_K_M", "≈ 2,5 ГБ",
        "Qwen3-4B-Q4_K_M.gguf",
        "https://huggingface.co/ggml-org/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf",
        2_350_000_000L, "Более сильная модель, которой нужно больше памяти и места."
    )
)

private fun scriptyModelFile(context: Context, model: ScriptyModel): File {
    val directory = File(context.getExternalFilesDir(null) ?: context.filesDir, "scripty/models")
    if (!directory.exists()) directory.mkdirs()
    return File(directory, model.fileName)
}

@Composable
fun ScriptyEntryScreen() {
    val context = LocalContext.current
    val prefs = remember {
        context.getSharedPreferences("scripty_settings", Context.MODE_PRIVATE)
    }
    var selected by remember {
        mutableStateOf(prefs.getString("preferred_local_model", null))
    }
    var enteredChat by remember { mutableStateOf(false) }
    val model = scriptyModels.firstOrNull { it.id == selected }
    val modelFile = model?.let { scriptyModelFile(context, it) }

    if (enteredChat || (modelFile?.exists() == true)) {
        ScriptyScreen(onChangeModel = {
            enteredChat = false
            selected = null
        })
    } else if (model == null) {
        ScriptyModelChoiceScreen(
            onContinue = { modelId ->
                prefs.edit().putString("preferred_local_model", modelId).apply()
                selected = modelId
            }
        )
    } else {
        ScriptyModelDownloadScreen(
            model = model,
            onChangeModel = { selected = null },
            onDownloaded = { enteredChat = true }
        )
    }
}

@Composable
private fun ScriptyModelChoiceScreen(onContinue: (String) -> Unit) {
    var choice by remember { mutableStateOf(scriptyModels.first().id) }

    Scaffold(containerColor = MaterialTheme.colorScheme.background) { padding ->
        Column(
            Modifier.fillMaxSize().padding(padding).padding(horizontal = 20.dp, vertical = 18.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Text("Настройка Scripty", style = MaterialTheme.typography.headlineMedium)
            Text(
                "Выбери размер локальной модели. Она скачается отдельно от APK; перед загрузкой проверь свободное место и подключение к Wi‑Fi.",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
            scriptyModels.forEach { model ->
                val active = choice == model.id
                Card(
                    modifier = Modifier.fillMaxWidth().clickable { choice = model.id },
                    shape = RoundedCornerShape(16.dp),
                    colors = CardDefaults.cardColors(
                        containerColor = if (active) MaterialTheme.colorScheme.secondaryContainer
                        else MaterialTheme.colorScheme.surface
                    )
                ) {
                    Row(
                        Modifier.fillMaxWidth().padding(14.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        RadioButton(selected = active, onClick = { choice = model.id })
                        Column(Modifier.weight(1f).padding(start = 8.dp)) {
                            Text(model.name, style = MaterialTheme.typography.titleMedium)
                            Text(model.size, style = MaterialTheme.typography.labelMedium,
                                color = MaterialTheme.colorScheme.primary)
                            Text(model.description, style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                    }
                }
            }
            Spacer(Modifier.weight(1f))
            Button(onClick = { onContinue(choice) }, modifier = Modifier.fillMaxWidth()) {
                Text("Продолжить")
            }
        }
    }
}

@Composable
private fun ScriptyModelDownloadScreen(
    model: ScriptyModel,
    onChangeModel: () -> Unit,
    onDownloaded: () -> Unit
) {
    val context = LocalContext.current
    val manager = remember {
        context.getSystemService(Context.DOWNLOAD_SERVICE) as DownloadManager
    }
    val prefs = remember {
        context.getSharedPreferences("scripty_settings", Context.MODE_PRIVATE)
    }
    val finalFile = remember(model.id) { scriptyModelFile(context, model) }
    val partialFile = remember(model.id) { File(finalFile.parentFile, model.fileName + ".part") }

    var downloadId by remember(model.id) {
        mutableStateOf(prefs.getLong("download_" + model.id, -1L))
    }
    var progress by remember(model.id) { mutableStateOf(-1) }
    var status by remember(model.id) { mutableStateOf("Модель ещё не загружена") }
    var error by remember(model.id) { mutableStateOf<String?>(null) }
    var complete by remember(model.id) { mutableStateOf(finalFile.exists()) }

    LaunchedEffect(downloadId, model.id) {
        if (downloadId < 0L || complete) return@LaunchedEffect
        while (true) {
            var state = DownloadManager.STATUS_FAILED
            var downloaded = 0L
            var total = -1L
            var reason = 0
            manager.query(DownloadManager.Query().setFilterById(downloadId))?.use { cursor ->
                if (cursor.moveToFirst()) {
                    state = cursor.getInt(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS))
                    downloaded = cursor.getLong(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_BYTES_DOWNLOADED_SO_FAR))
                    total = cursor.getLong(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_TOTAL_SIZE_BYTES))
                    reason = cursor.getInt(cursor.getColumnIndexOrThrow(DownloadManager.COLUMN_REASON))
                }
            }
            if (total > 0L) progress = ((downloaded * 100L) / total).toInt().coerceIn(0, 100)

            when (state) {
                DownloadManager.STATUS_PENDING -> status = "Ожидание загрузки…"
                DownloadManager.STATUS_RUNNING -> status = "Загрузка модели…"
                DownloadManager.STATUS_PAUSED -> status = "Загрузка приостановлена. Проверь подключение."
                DownloadManager.STATUS_SUCCESSFUL -> {
                    val valid = partialFile.exists() &&
                        partialFile.length() >= model.minimumBytes &&
                        try {
                            RandomAccessFile(partialFile, "r").use { file ->
                                val magic = ByteArray(4)
                                file.readFully(magic)
                                String(magic, Charsets.US_ASCII) == "GGUF"
                            }
                        } catch (_: Exception) { false }

                    if (valid) {
                        if (finalFile.exists()) finalFile.delete()
                        if (partialFile.renameTo(finalFile)) {
                            complete = true
                            status = "Файл модели загружен и прошёл базовую проверку."
                            prefs.edit().remove("download_" + model.id).apply()
                        } else {
                            error = "Не удалось сохранить модель. Проверь свободное место."
                        }
                    } else {
                        partialFile.delete()
                        error = "Файл неполный или не прошёл проверку формата. Повтори загрузку."
                    }
                    break
                }
                DownloadManager.STATUS_FAILED -> {
                    error = "Загрузка не удалась (код $reason). Проверь интернет и свободное место."
                    break
                }
            }
            delay(900)
        }
    }

    Scaffold(containerColor = MaterialTheme.colorScheme.background) { padding ->
        Column(
            Modifier.fillMaxSize().padding(padding).padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Text("Загрузка модели", style = MaterialTheme.typography.headlineMedium)
            Text(model.name, style = MaterialTheme.typography.titleLarge)
            Text(
                "Размер: " + model.size + ". Файл сохранится в хранилище ScriptRunner. Для загрузки такого объёма лучше использовать Wi‑Fi.",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
            if (complete) {
                Text(status, color = MaterialTheme.colorScheme.primary)
                Text(
                    "Модель скачана, но локальный движок ещё не подключён. Пока чат продолжает использовать настроенный облачный Worker.",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
                Button(onClick = onDownloaded, modifier = Modifier.fillMaxWidth()) {
                    Text("Открыть Scripty")
                }
                Button(onClick = onChangeModel, modifier = Modifier.fillMaxWidth()) {
                    Text("Выбрать другую модель")
                }
            } else {
                if (downloadId >= 0L && error == null) {
                    CircularProgressIndicator()
                    Text(status)
                    if (progress >= 0) Text("$progress%")
                } else {
                    Text(error ?: status,
                        color = if (error != null) MaterialTheme.colorScheme.error
                        else MaterialTheme.colorScheme.onSurface)
                    Button(
                        onClick = {
                            error = null
                            partialFile.delete()
                            partialFile.parentFile?.mkdirs()
                            val request = DownloadManager.Request(Uri.parse(model.url))
                                .setTitle("Scripty — " + model.name)
                                .setDescription("Загрузка локальной модели")
                                .setMimeType("application/octet-stream")
                                .setAllowedOverRoaming(false)
                                .setNotificationVisibility(
                                    DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED
                                )
                                .setDestinationInExternalFilesDir(
                                    context, null, "scripty/models/" + model.fileName + ".part"
                                )
                            val newId = manager.enqueue(request)
                            prefs.edit().putLong("download_" + model.id, newId).apply()
                            downloadId = newId
                            status = "Загрузка поставлена в очередь…"
                        },
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Text(if (error == null) "Загрузить модель" else "Повторить загрузку")
                    }
                }
                Button(onClick = onChangeModel, modifier = Modifier.fillMaxWidth()) {
                    Text("Выбрать другую модель")
                }
            }
        }
    }
}
'''
(root / "ScriptyModelChoice.kt").write_text(source, encoding="utf-8")

# Allow the model to be changed later from the Scripty header.
scripty = root / "ScriptyScreen.kt"
if scripty.exists():
    content = scripty.read_text(encoding="utf-8")
    content = content.replace("fun ScriptyScreen() {", "fun ScriptyScreen(onChangeModel: () -> Unit = {}) {", 1)
    anchor = '''            TextButton(onClick = {
                endpointDraft = endpoint
                showSettings = true
            }) { Text("Настройки") }'''
    if 'Text("Модель")' not in content and anchor in content:
        content = content.replace(anchor, anchor + '''
            TextButton(onClick = onChangeModel) { Text("Модель") }''', 1)
    scripty.write_text(content, encoding="utf-8")

main = root / "MainActivity.kt"
text = main.read_text(encoding="utf-8")
if "else -> ScriptyScreen()" in text:
    text = text.replace("else -> ScriptyScreen()", "else -> ScriptyEntryScreen()", 1)
elif "else -> ScriptyEntryScreen()" not in text:
    raise RuntimeError("Could not find Scripty screen entry point in MainActivity.kt")

main.write_text(text, encoding="utf-8")
print("Added Scripty model selection, resumable DownloadManager flow, GGUF header/size validation and model switching.")
