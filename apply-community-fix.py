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
