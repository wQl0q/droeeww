from pathlib import Path
import re

project = Path("ScriptRunner")
app = project / "app"
java = app / "src/main/java/com/example/scriptrunner"
java.mkdir(parents=True, exist_ok=True)

# Wire the official llama.cpp Android library as a local Gradle module.
settings = project / "settings.gradle.kts"
settings_text = settings.read_text(encoding="utf-8")
if 'include(":llama")' not in settings_text:
    settings_text += '\ninclude(":llama")\nproject(":llama").projectDir = file("llama.cpp/examples/llama.android/lib")\n'
settings.write_text(settings_text, encoding="utf-8")

app_gradle = app / "build.gradle.kts"
app_text = app_gradle.read_text(encoding="utf-8")
if 'implementation(project(":llama"))' not in app_text:
    app_text = app_text.replace('dependencies {', 'dependencies {\n    implementation(project(":llama"))', 1)
if 'abiFilters' not in app_text:
    app_text = app_text.replace('defaultConfig {', 'defaultConfig {\n        ndk { abiFilters += listOf("arm64-v8a") }', 1)
app_gradle.write_text(app_text, encoding="utf-8")

lib_gradle = project / "llama.cpp/examples/llama.android/lib/build.gradle.kts"
if not lib_gradle.exists():
    raise RuntimeError("Upstream llama.cpp Android library was not checked out")
lib_gradle.write_text(r'''plugins {
    id("com.android.library")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.arm.aichat"
    compileSdk = 34
    ndkVersion = "29.0.13113456"

    defaultConfig {
        minSdk = 26
        ndk { abiFilters += listOf("arm64-v8a") }
        externalNativeBuild {
            cmake {
                arguments += "-DCMAKE_BUILD_TYPE=Release"
                arguments += "-DBUILD_SHARED_LIBS=ON"
                arguments += "-DLLAMA_BUILD_APP=OFF"
                arguments += "-DLLAMA_BUILD_COMMON=ON"
                arguments += "-DLLAMA_OPENSSL=OFF"
                arguments += "-DGGML_NATIVE=OFF"
                arguments += "-DGGML_BACKEND_DL=OFF"
                arguments += "-DGGML_CPU_ALL_VARIANTS=OFF"
                arguments += "-DGGML_LLAMAFILE=OFF"
            }
        }
    }

    externalNativeBuild {
        cmake {
            path("src/main/cpp/CMakeLists.txt")
            version = "3.31.6"
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    packaging {
        jniLibs { useLegacyPackaging = false }
        resources { excludes += "/META-INF/{AL2.0,LGPL2.1}" }
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.datastore:datastore-preferences:1.1.1")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.8.1")
}
''', encoding="utf-8")

# llama.cpp's Android sample calls __android_log_is_loggable(), which is only
# available from API 30. Keep app minSdk unchanged by using a priority threshold
# on older Android versions.
logging_header = project / "llama.cpp/examples/llama.android/lib/src/main/cpp/logging.h"
logging_text = logging_header.read_text(encoding="utf-8")
old = """static inline int ai_should_log(int prio) {
    return __android_log_is_loggable(prio, LOG_TAG, LOG_MIN_LEVEL);
}"""
new = """static inline int ai_should_log(int prio) {
#if defined(__ANDROID_API__) && __ANDROID_API__ >= 30
    return __android_log_is_loggable(prio, LOG_TAG, LOG_MIN_LEVEL);
#else
    return prio >= LOG_MIN_LEVEL;
#endif
}"""
if old in logging_text:
    logging_text = logging_text.replace(old, new, 1)
elif new not in logging_text:
    raise RuntimeError("Unexpected llama.cpp logging.h; compatibility patch not applied")
logging_header.write_text(logging_text, encoding="utf-8")

# Capture the actual llama.cpp load diagnostics. The upstream wrapper currently
# maps every native load failure to UnsupportedArchitectureException, including
# corrupt/incomplete files and metadata errors, which hides the real cause.
cpp_file = project / "llama.cpp/examples/llama.android/lib/src/main/cpp/ai_chat.cpp"
cpp_text = cpp_file.read_text(encoding="utf-8")
if "aichat_capture_log_callback" not in cpp_text:
    cpp_text = cpp_text.replace(
        "#include <unistd.h>",
        "#include <unistd.h>\n#include <mutex>",
        1
    )
    cpp_text = cpp_text.replace(
        "template<class T>",
        r"""
static std::mutex g_last_error_mutex;
static std::string g_last_error;

static void aichat_capture_log_callback(enum ggml_log_level level,
                                        const char * text,
                                        void * user) {
    aichat_android_log_callback(level, text, user);
    if (level == GGML_LOG_LEVEL_ERROR || level == GGML_LOG_LEVEL_WARN) {
        std::lock_guard<std::mutex> lock(g_last_error_mutex);
        if (g_last_error.size() < 6000) {
            g_last_error.append(text ? text : "");
        }
    }
}

template<class T>""",
        1
    )
    cpp_text = cpp_text.replace(
        "llama_log_set(aichat_android_log_callback, nullptr);",
        "llama_log_set(aichat_capture_log_callback, nullptr);",
        1
    )
    load_anchor = 'extern "C"\nJNIEXPORT jint JNICALL\nJava_com_arm_aichat_internal_InferenceEngineImpl_load'
    last_error_jni = r'''extern "C"
JNIEXPORT jstring JNICALL
Java_com_arm_aichat_internal_InferenceEngineImpl_lastError(JNIEnv *env, jobject) {
    std::lock_guard<std::mutex> lock(g_last_error_mutex);
    return env->NewStringUTF(g_last_error.c_str());
}

'''
    if load_anchor not in cpp_text:
        raise RuntimeError("Could not locate native model-load JNI method")
    cpp_text = cpp_text.replace(load_anchor, last_error_jni + load_anchor, 1)
    cpp_text = cpp_text.replace(
        '    llama_model_params model_params = llama_model_default_params();',
        '    { std::lock_guard<std::mutex> lock(g_last_error_mutex); g_last_error.clear(); }\n    llama_model_params model_params = llama_model_default_params();',
        1
    )
    cpp_file.write_text(cpp_text, encoding="utf-8")

impl_file = project / "llama.cpp/examples/llama.android/lib/src/main/java/com/arm/aichat/internal/InferenceEngineImpl.kt"
impl_text = impl_file.read_text(encoding="utf-8")
if "private external fun lastError(): String" not in impl_text:
    impl_text = impl_text.replace(
        "    @FastNative\n    private external fun load(modelPath: String): Int",
        "    @FastNative\n    private external fun load(modelPath: String): Int\n\n    @FastNative\n    private external fun lastError(): String",
        1
    )
    impl_text = impl_text.replace(
        'if (it != 0) throw UnsupportedArchitectureException()',
        'if (it != 0) throw UnsupportedArchitectureException(lastError().trim().ifBlank { "llama.cpp не смог прочитать GGUF. Проверь файл модели и его совместимость." })',
        1
    )
    impl_file.write_text(impl_text, encoding="utf-8")

api_file = project / "llama.cpp/examples/llama.android/lib/src/main/java/com/arm/aichat/InferenceEngine.kt"
api_text = api_file.read_text(encoding="utf-8")
api_text = api_text.replace(
    "class UnsupportedArchitectureException : Exception()",
    "class UnsupportedArchitectureException(message: String? = null) : Exception(message)",
    1
)
api_file.write_text(api_text, encoding="utf-8")

# Expose the chosen model file to the chat screen.
choice_file = java / "ScriptyModelChoice.kt"
choice_text = choice_file.read_text(encoding="utf-8")
if "internal fun scriptySelectedModelFile" not in choice_text:
    choice_text += r'''

internal fun scriptySelectedModelFile(context: Context): File? {
    val id = context.getSharedPreferences("scripty_settings", Context.MODE_PRIVATE)
        .getString("preferred_local_model", null) ?: return null
    val model = scriptyModels.firstOrNull { it.id == id } ?: return null
    return scriptyModelFile(context, model)
}
'''
choice_file.write_text(choice_text, encoding="utf-8")

# Local-first inference using the upstream Android JNI implementation.
local_source = r'''package com.example.scriptrunner

import android.content.Context
import com.arm.aichat.AiChat
import com.arm.aichat.InferenceEngine
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.toList
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withTimeout

internal object ScriptyLocalAI {
    private val mutex = Mutex()
    private var loadedPath: String? = null

    suspend fun generate(
        context: Context,
        modelPath: String,
        history: List<Pair<String, String>>
    ): String = mutex.withLock {
        val engine = AiChat.getInferenceEngine(context.applicationContext)
        withTimeout(180_000L) {
            engine.state.first {
                it is InferenceEngine.State.Initialized ||
                    it is InferenceEngine.State.ModelReady ||
                    it is InferenceEngine.State.Error
            }
        }
        if (engine.state.value is InferenceEngine.State.Error) {
            throw IllegalStateException("Локальный движок не смог запуститься.")
        }

        val needsLoad = loadedPath != modelPath ||
            engine.state.value is InferenceEngine.State.Initialized
        if (needsLoad) {
            if (engine.state.value is InferenceEngine.State.ModelReady) {
                engine.cleanUp()
            }
            engine.loadModel(modelPath)
            engine.setSystemPrompt(
                "Ты Scripty — локальный помощник по JavaScript и Android-приложению ScriptRunner. " +
                    "Отвечай по-русски, объясняй понятно, предлагай безопасные решения. " +
                    "Не запускай код и не утверждай, что проверил его, если это не так."
            )
            loadedPath = modelPath

            val previous = history.dropLast(1).takeLast(6)
            if (previous.isNotEmpty()) {
                val replay = previous.joinToString("\n") { item ->
                    (if (item.first == "assistant") "Scripty: " else "Пользователь: ") + item.second
                }
                engine.sendUserPrompt("Продолжение предыдущего диалога:\n" + replay, 384).toList()
            }
        }

        val latest = history.lastOrNull()?.second
            ?: throw IllegalArgumentException("Пустое сообщение")
        val answer = engine.sendUserPrompt(latest, 768).toList().joinToString("")
        answer.trim().ifBlank { throw IllegalStateException("Локальная модель вернула пустой ответ.") }
    }
}
'''
(java / "ScriptyLocalAI.kt").write_text(local_source, encoding="utf-8")

# Change the chat send action to use local inference by default. Cloud use is a separate,
# explicit opt-in so conversation text is never silently uploaded after a local failure.
screen = java / "ScriptyScreen.kt"
content = screen.read_text(encoding="utf-8")

# Make the legacy Worker warning conditional on cloud mode. Local mode must not
# display a connection prompt just because no Worker URL has been configured.
content = content.replace(
    'if (endpoint.isBlank()) {',
    'if (cloudEnabled && endpoint.isBlank()) {',
    1
)
# Turn the Worker settings into a wide, page-like panel and explain that local
# inference does not depend on a Worker.
if 'import androidx.compose.ui.window.DialogProperties' not in content:
    content = content.replace(
        'import androidx.compose.runtime.Composable',
        'import androidx.compose.ui.window.DialogProperties\nimport androidx.compose.runtime.Composable',
        1
    )
content = content.replace(
    'if (showSettings) {\n        AlertDialog(',
    'if (showSettings) {\n        AlertDialog(\n            properties = DialogProperties(usePlatformDefaultWidth = false),',
    1
)
content = content.replace(
    'title = { Text("Подключение Scripty") },',
    'title = { Text("Настройки Scripty") },',
    1
)
content = content.replace(
    'Text("Вставь HTTPS-адрес опубликованного Cloudflare Worker. Например: https://имя.аккаунт.workers.dev",',
    'Text("Локальная модель работает без Worker. Облачный режим необязателен: адрес нужен только если ты сам включишь облако.",\n                        style = MaterialTheme.typography.bodyMedium)\n                    Text("Адрес Cloudflare Worker (только для облачного режима):",',
    1
)

for _i, _line in enumerate(content.splitlines()):
    if any(_key in _line for _key in ("showSettings", "AlertDialog", "endpointDraft", "TextButton(onClick")):
        print("SCRIPTY_SCREEN_LINE", _i + 1, "\\n".join(content.splitlines()[max(0, _i-3):min(len(content.splitlines()), _i+12)]))
if "var cloudEnabled by remember" not in content:
    content = content.replace(
        'var showSettings by remember { mutableStateOf(endpoint.isBlank()) }',
        'var showSettings by remember { mutableStateOf(false) }\n    var cloudEnabled by remember { mutableStateOf(false) }\n    var showCloudConsent by remember { mutableStateOf(false) }',
        1
    )
header_anchor = 'TextButton(onClick = onChangeModel) { Text("Модель") }'
if 'Text("Облако")' not in content and header_anchor in content:
    content = content.replace(
        header_anchor,
        header_anchor + '\n            TextButton(onClick = { showCloudConsent = true }) { Text(if (cloudEnabled) "Облако: вкл." else "Облако") }',
        1
    )
content = content.replace(
    'enabled = !busy && draft.isNotBlank() && endpoint.startsWith("https://"),',
    'enabled = !busy && draft.isNotBlank() && (if (cloudEnabled) endpoint.startsWith("https://") else scriptySelectedModelFile(context)?.exists() == true),',
    1
)
content = content.replace(
    'val answer = ScriptyApi.send(endpoint, messages.toList())',
    'val answer = if (cloudEnabled) ScriptyApi.send(endpoint, messages.toList()) else {\n                                val modelFile = scriptySelectedModelFile(context)\n                                    ?: throw IllegalStateException("Сначала выбери локальную модель.")\n                                ScriptyLocalAI.generate(context, modelFile.absolutePath, messages.map { it.role to it.content })\n                            }',
    1
)
consent_anchor = '    if (showSettings) {'
consent_dialog = r'''    if (showCloudConsent) {
        AlertDialog(
            onDismissRequest = { showCloudConsent = false },
            title = { Text("Облачный режим Scripty") },
            text = {
                Text(
                    "В облачный сервис будут отправляться сообщения этого диалога. " +
                        "Локальный режим ничего не отправляет. Включай облако только если согласен передавать текст Worker-сервису."
                )
            },
            confirmButton = {
                TextButton(onClick = {
                    cloudEnabled = true
                    showCloudConsent = false
                }, enabled = endpoint.startsWith("https://")) { Text("Разрешить облако") }
            },
            dismissButton = {
                TextButton(onClick = {
                    cloudEnabled = false
                    showCloudConsent = false
                }) { Text(if (cloudEnabled) "Отключить облако" else "Оставить локально") }
            }
        )
    }

'''
if 'if (showCloudConsent)' not in content and consent_anchor in content:
    content = content.replace(consent_anchor, consent_dialog + consent_anchor, 1)
screen.write_text(content, encoding="utf-8")

print("Configured llama.cpp Android module and connected Scripty to local-first GGUF inference with explicit cloud opt-in.")
