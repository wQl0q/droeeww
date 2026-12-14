from pathlib import Path
import re

base = Path("ScriptRunner/app/src/main/java/com/example/scriptrunner")
main = base / "MainActivity.kt"
src = main.read_text(encoding="utf-8")

def add_import(name):
    global src
    if name not in src:
        src = re.sub(r"(?m)^import ", name + "\\nimport ", src, count=1)

for imp in [
    "import androidx.compose.animation.animateContentSize",
    "import androidx.compose.material3.ModalNavigationDrawer",
    "import androidx.compose.material3.ModalDrawerSheet",
    "import androidx.compose.material3.rememberDrawerState",
    "import androidx.compose.material3.DrawerValue",
]:
    add_import(imp)

# The strict-minimal pass runs earlier in CI; restore a dark graphite palette with green accents.
src = src.replace("primary = Color(0xFFF2F2F2)", "primary = Color(0xFF9BE15D)")
src = src.replace("onPrimary = Color(0xFF080808)", "onPrimary = Color(0xFF10140B)")
src = src.replace("secondary = Color(0xFFBDBDBD)", "secondary = Color(0xFFB8D995)")
src = src.replace("onSecondary = Color(0xFF080808)", "onSecondary = Color(0xFF10140B)")
src = src.replace("background = Color(0xFF080808)", "background = Color(0xFF10130F)")
src = src.replace("onBackground = Color(0xFFF2F2F2)", "onBackground = Color(0xFFEAF2E3)")
src = src.replace("surface = Color(0xFF101010)", "surface = Color(0xFF191E17)")
src = src.replace("onSurface = Color(0xFFF2F2F2)", "onSurface = Color(0xFFEAF2E3)")
src = src.replace("surfaceVariant = Color(0xFF181818)", "surfaceVariant = Color(0xFF242C20)")
src = src.replace("onSurfaceVariant = Color(0xFF9A9A9A)", "onSurfaceVariant = Color(0xFFADB9A3)")
src = src.replace("outline = Color(0xFF343434)", "outline = Color(0xFF3B4933)")
src = src.replace("error = Color(0xFFE0E0E0)", "error = Color(0xFFFF8A80)")
src = src.replace("RoundedCornerShape(2.dp)", "RoundedCornerShape(14.dp)")

# Apply rounded, animated surfaces to the main workspace.
src = src.replace(
    "Column(Modifier.fillMaxSize().padding(padding)) {",
    "Column(Modifier.fillMaxSize().padding(padding).animateContentSize()) {",
    1
)

# Convert the primary navigation from a crowded bottom bar into a modal drawer.
if "val drawerState = rememberDrawerState" not in src:
    src = src.replace(
        "val scope = rememberCoroutineScope()",
        "val scope = rememberCoroutineScope()\n    val drawerState = rememberDrawerState(initialValue = DrawerValue.Closed)",
        1
    )

pattern = r"            bottomBar = \{\n                NavigationBar\(.*?\n            \}\n        \) \{ padding ->"
m = re.search(pattern, src, flags=re.S)
if m:
    drawer = """        ) { padding ->"""
    src = src[:m.start()] + drawer + src[m.end():]
elif "bottomBar = {" in src:
    raise RuntimeError("Could not safely replace the bottom navigation bar")

scaffold_anchor = "else -> Scaffold("
if scaffold_anchor in src and "else -> ModalNavigationDrawer(" not in src:
    drawer_prefix = """else -> ModalNavigationDrawer(
            drawerState = drawerState,
            drawerContent = {
                ModalDrawerSheet {
                    Column(Modifier.fillMaxWidth().padding(16.dp)) {
                        Text("SCRIPT RUNNER", style = MaterialTheme.typography.labelSmall,
                            color = MaterialTheme.colorScheme.primary,
                            fontFamily = androidx.compose.ui.text.font.FontFamily.Monospace,
                            letterSpacing = 2.sp)
                        Spacer(Modifier.height(18.dp))
                        listOf("Проекты", "Scripty", "Виджеты", "Примеры", "Сообщество", "Галерея", "Обучение", "App Builder").forEachIndexed { index, label ->
                            NavigationDrawerItem(
                                label = { Text(label) },
                                selected = tab == index,
                                onClick = {
                                    tab = index
                                    scope.launch { drawerState.close() }
                                },
                                modifier = Modifier.padding(vertical = 2.dp)
                            )
                        }
                    }
                }
            }
        ) { Scaffold("""
    src = src.replace(scaffold_anchor, drawer_prefix, 1)
    # Close the ModalNavigationDrawer after the Scaffold content.
    close_anchor = "        }\n    }\n\n    if (showSettings)"
    if close_anchor not in src:
        raise RuntimeError("Could not locate App scaffold closing anchor")
    src = src.replace(close_anchor, "        }\n        }\n    }\n\n    if (showSettings)", 1)

# Add a menu affordance in the top app bar.
header = """                    Column(Modifier.weight(1f)) {
                        Text("SR / STUDIO""" 
if header in src:
    src = src.replace(header, """                    TextButton(onClick = { scope.launch { drawerState.open() } }) {
                        Text("☰", color = MaterialTheme.colorScheme.primary,
                            style = MaterialTheme.typography.titleLarge)
                    }
                    Column(Modifier.weight(1f)) {
                        Text("SR / STUDIO""", 1)

# Improve card shape consistency and editor readability across generated screens.
for file in base.rglob("*.kt"):
    text = file.read_text(encoding="utf-8")
    updated = text.replace("CardDefaults.cardElevation(defaultElevation = 0.dp)",
                           "CardDefaults.cardElevation(defaultElevation = 1.dp)")
    if updated != text:
        file.write_text(updated, encoding="utf-8")

main.write_text(src, encoding="utf-8")
print("Applied dark green theme, drawer navigation, animated transitions, and rounded surfaces.")
