from pathlib import Path

root = Path("ScriptRunner/app/src/main/java/com/example/scriptrunner")
root.mkdir(parents=True, exist_ok=True)

source = r'''package com.example.scriptrunner

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.RadioButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp

private data class ScriptyModelOption(
    val id: String,
    val title: String,
    val tier: String,
    val size: String,
    val description: String
)

private val scriptyModelOptions = listOf(
    ScriptyModelOption(
        "qwen3-0.6b-q4",
        "Qwen3 0.6B",
        "Lite",
        "Компактная",
        "Для простых вопросов и устройств с ограниченными ресурсами."
    ),
    ScriptyModelOption(
        "qwen3-1.7b-q4",
        "Qwen3 1.7B",
        "Balance",
        "Средняя",
        "Компромисс для повседневных вопросов и небольших скриптов."
    ),
    ScriptyModelOption(
        "qwen3-4b-q4",
        "Qwen3 4B",
        "Advanced",
        "Крупная",
        "Для более сложного анализа и генерации JavaScript. Требует больше памяти."
    )
)

@Composable
fun ScriptyEntryScreen() {
    val context = LocalContext.current
    val prefs = remember {
        context.getSharedPreferences("scripty_settings", android.content.Context.MODE_PRIVATE)
    }
    var selected by remember {
        mutableStateOf(prefs.getString("preferred_local_model", null))
    }

    if (selected == null) {
        ScriptyModelChoiceScreen(
            selected = scriptyModelOptions.first().id,
            onContinue = { modelId ->
                prefs.edit().putString("preferred_local_model", modelId).apply()
                selected = modelId
            }
        )
    } else {
        ScriptyScreen()
    }
}

@Composable
private fun ScriptyModelChoiceScreen(
    selected: String,
    onContinue: (String) -> Unit
) {
    var choice by remember { mutableStateOf(selected) }

    Scaffold(containerColor = MaterialTheme.colorScheme.background) { padding ->
        Column(
            Modifier.fillMaxSize().padding(padding).padding(horizontal = 20.dp, vertical = 18.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Text("Настройка Scripty", style = MaterialTheme.typography.headlineMedium)
            Text(
                "Выбери предпочитаемый размер локальной модели. Для твоего устройства с 12 ГБ RAM разумно начать с Qwen3 4B, но можно выбрать более компактную версию.",
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )

            scriptyModelOptions.forEach { option ->
                val active = choice == option.id
                Card(
                    modifier = Modifier.fillMaxWidth().clickable { choice = option.id },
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
                        RadioButton(selected = active, onClick = { choice = option.id })
                        Column(Modifier.weight(1f).padding(start = 8.dp)) {
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                Text(option.title, style = MaterialTheme.typography.titleMedium)
                                Spacer(Modifier.weight(1f))
                                Text(option.tier, style = MaterialTheme.typography.labelMedium,
                                    color = MaterialTheme.colorScheme.primary)
                            }
                            Text(option.size, style = MaterialTheme.typography.labelSmall,
                                color = MaterialTheme.colorScheme.secondary)
                            Spacer(Modifier.height(3.dp))
                            Text(option.description, style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                    }
                }
            }

            Spacer(Modifier.weight(1f))
            Text(
                "Это сохранит твой выбор модели. Загрузка весов и локальный движок будут подключены следующим этапом; сейчас чат Scripty продолжает использовать настроенный облачный Worker.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
            Button(
                onClick = { onContinue(choice) },
                modifier = Modifier.fillMaxWidth()
            ) {
                Text("Продолжить")
            }
        }
    }
}
'''
(root / "ScriptyModelChoice.kt").write_text(source, encoding="utf-8")

main = root / "MainActivity.kt"
text = main.read_text(encoding="utf-8")
old = "else -> ScriptyScreen()"
if old in text:
    text = text.replace(old, "else -> ScriptyEntryScreen()", 1)
elif "else -> ScriptyEntryScreen()" not in text:
    raise RuntimeError("Could not find Scripty screen entry point in MainActivity.kt")
main.write_text(text, encoding="utf-8")
print("Added first-run Scripty model preference screen and routed navigation through it.")
