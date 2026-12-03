package com.example.scriptrunner

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.os.*
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.*
import org.mozilla.javascript.BaseFunction
import org.mozilla.javascript.Scriptable
import org.mozilla.javascript.ScriptableObject
import org.mozilla.javascript.Undefined
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import org.mozilla.javascript.Context as Js

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { MaterialTheme(colorScheme = darkColorScheme()) { Surface(Modifier.fillMaxSize()) { App() } } }
    }
}

/* ---------- JS-движок (Rhino) ---------- */

class Native(private val ctx: Context, private val out: (String) -> Unit) {
    private val h = Handler(Looper.getMainLooper())
    var widgetJson: String? = null
    var widgetMode = false
    fun setWidget(s: String) { widgetJson = s }
    fun inWidget(): Boolean = widgetMode
    fun log(s: String) = out(s)
    fun toast(s: String) { h.post { Toast.makeText(ctx, s, Toast.LENGTH_LONG).show() } }
    fun http(method: String, url: String, body: String?): String {
        val c = URL(url).openConnection() as HttpURLConnection
        c.requestMethod = method; c.connectTimeout = 15000; c.readTimeout = 15000
        if (body != null) {
            c.doOutput = true
            c.setRequestProperty("Content-Type", "application/json")
            c.outputStream.use { it.write(body.toByteArray()) }
        }
        val s = if (c.responseCode < 400) c.inputStream else c.errorStream
        return s?.bufferedReader()?.readText() ?: ""
    }
    fun clipGet(): String {
        val cm = ctx.getSystemService(ClipboardManager::class.java)
        return cm.primaryClip?.getItemAt(0)?.text?.toString() ?: ""
    }
    fun clipSet(s: String) {
        h.post { ctx.getSystemService(ClipboardManager::class.java).setPrimaryClip(ClipData.newPlainText("s", s)) }
    }
    fun vibrate(ms: Int) {
        ctx.getSystemService(Vibrator::class.java)
            .vibrate(VibrationEffect.createOneShot(ms.toLong(), VibrationEffect.DEFAULT_AMPLITUDE))
    }
    fun device(): String = "${Build.MANUFACTURER} ${Build.MODEL}|Android ${Build.VERSION.RELEASE}"

    private fun arg(a: Array<Any?>, i: Int): String? =
        if (i < a.size && a[i] != null && a[i] !is Undefined) Js.toString(a[i]) else null

    /** Кладёт объект __native в scope БЕЗ рефлексии Rhino (JavaMembers на Android падает) */
    fun install(scope: Scriptable) {
        val o = Js.getCurrentContext().newObject(scope)
        fun def(name: String, f: (Array<Any?>) -> Any?) {
            ScriptableObject.putProperty(o, name, object : BaseFunction() {
                override fun call(cx: Js, sc: Scriptable, thisObj: Scriptable?, args: Array<Any?>): Any? =
                    f(args) ?: Undefined.instance
            })
        }
        def("log") { log(arg(it, 0) ?: ""); null }
        def("toast") { toast(arg(it, 0) ?: ""); null }
        def("http") { http(arg(it, 0) ?: "GET", arg(it, 1) ?: "", arg(it, 2)) }
        def("clipGet") { clipGet() }
        def("clipSet") { clipSet(arg(it, 0) ?: ""); null }
        def("vibrate") { vibrate(arg(it, 0)?.toDoubleOrNull()?.toInt() ?: 200); null }
        def("device") { device() }
        def("setWidget") { widgetJson = arg(it, 0); null }
        def("inWidget") { widgetMode }
        ScriptableObject.putProperty(scope, "__native", o)
    }
}

// API в стиле Scriptable
const val PRELUDE = """
var console = { log: function () {
  var a = []; for (var i = 0; i < arguments.length; i++) {
    var x = arguments[i]; a.push(x !== null && typeof x === 'object' ? JSON.stringify(x) : String(x)); }
  __native.log(a.join(' ')); } };
console.warn = console.error = console.log;
function toast(s) { __native.toast(String(s)); }
function vibrate(ms) { __native.vibrate(ms || 200); }
var Clipboard = { paste: function () { return String(__native.clipGet()); },
                  copy: function (s) { __native.clipSet(String(s)); } };
var Device = { model: function () { return String(__native.device().split('|')[0]); },
               systemVersion: function () { return String(__native.device().split('|')[1]); } };
function fetchText(url, opt) { opt = opt || {};
  return String(__native.http(opt.method || 'GET', String(url), opt.body ? String(opt.body) : null)); }
function fetchJSON(url, opt) { return JSON.parse(fetchText(url, opt)); }
function Stack() { this.type = 'stack'; this.items = []; this.horizontal = false; }
Stack.prototype.layoutHorizontally = function () { this.horizontal = true; };
Stack.prototype.layoutVertically = function () { this.horizontal = false; };
Stack.prototype.addText = function (t) {
  var o = { type: 'text', text: String(t), textSize: 14, textColor: '#ffffff' }; this.items.push(o); return o; };
Stack.prototype.addSpacer = function (n) {
  var s = n === undefined ? 8 : n; var o = { type: 'spacer', size: s, width: s }; this.items.push(o); return o; };
Stack.prototype.addImage = function (src) { var o = { type: 'image', src: String(src) }; this.items.push(o); return o; };
Stack.prototype.addChart = function (values, opt) {
  var o = { type: 'chart', values: values, chartType: 'line', fill: true };
  for (var k in (opt || {})) o[k] = opt[k]; this.items.push(o); return o; };
Stack.prototype.addStack = function () { var s = new Stack(); this.items.push(s); return s; };
function ListWidget() { Stack.call(this); this.padding = 12; this.backgroundColor = '#1c1c1e'; }
ListWidget.prototype = Object.create(Stack.prototype);
var Script = { setWidget: function (w) { __native.setWidget(JSON.stringify(w)); }, complete: function () {} };
var config = { runsInWidget: !!__native.inWidget() };
"""

object Runner {
    /** Возвращает JSON виджета, если скрипт вызвал Script.setWidget(), иначе null */
    fun run(ctx: Context, code: String, inWidget: Boolean = false, out: (String) -> Unit): String? {
        val rc = Js.enter()
        val nat = Native(ctx, out).also { it.widgetMode = inWidget }
        try {
            rc.optimizationLevel = -1 // обязательно для Android
            val scope = rc.initStandardObjects()
            nat.install(scope)
            rc.evaluateString(scope, PRELUDE, "prelude", 1, null)
            val r = rc.evaluateString(scope, code, "script", 1, null)
            if (!inWidget && r != null && r != Js.getUndefinedValue()) out("→ " + Js.toString(r))
        } catch (e: Throwable) {
            out("Ошибка: ${e.javaClass.simpleName}: ${e.message}")
        } finally { Js.exit() }
        return nat.widgetJson
    }
}

/* ---------- UI ---------- */

const val SAMPLE = """console.log('Привет из ScriptRunner!');
var w = new ListWidget();
w.backgroundGradient = { colors: ['#1d2671', '#c33764'], angle: 60 };
var t = w.addText('Привет, виджет!'); t.textSize = 18; t.bold = true;
var row = w.addStack(); row.layoutHorizontally(); row.spacing = 8;
var a = row.addText(Device.model()); a.textSize = 12;
var b = row.addText('12:00'); b.textSize = 12; b.align = 'right';
w.addSpacer(6);
w.addChart([3, 5, 2, 8, 6, 9, 4], { color: '#ffffff', height: 50 });
Script.setWidget(w);
"""

@Composable
fun App() {
    val ctx = LocalContext.current
    val dir = remember { File(ctx.filesDir, "scripts").apply { mkdirs() } }
    fun list() = dir.listFiles()?.sortedBy { it.name } ?: emptyList()
    var files by remember { mutableStateOf(list()) }
    var open by remember { mutableStateOf<File?>(null) }
    var tab by remember { mutableIntStateOf(0) }
    var editId by remember { mutableStateOf<Int?>(null) }
    val f = open
    val eid = editId
    if (eid != null) WidgetEditor(eid) { editId = null }
    else if (f != null) Editor(f) { open = null; files = list() }
    else Scaffold(
        floatingActionButton = {
            if (tab == 0) FloatingActionButton(onClick = {
                File(dir, "script_${System.currentTimeMillis() / 1000}.js").writeText(SAMPLE)
                files = list()
            }) { Text("+", fontSize = 24.sp) }
        }
    ) { p ->
        Column(Modifier.padding(p).statusBarsPadding()) {
            TabRow(selectedTabIndex = tab) {
                Tab(tab == 0, { tab = 0 }) { Text("Скрипты", Modifier.padding(14.dp)) }
                Tab(tab == 1, { tab = 1 }) { Text("Виджеты", Modifier.padding(14.dp)) }
            }
            if (tab == 0) LazyColumn(Modifier.padding(16.dp)) {
                items(files) { file ->
                    Card(Modifier.fillMaxWidth().padding(vertical = 4.dp).clickable { open = file }) {
                        Text(file.name, Modifier.padding(16.dp))
                    }
                }
            } else WidgetList { editId = it }
        }
    }
}

@Composable
fun Editor(file: File, onBack: () -> Unit) {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    var code by remember { mutableStateOf(file.readText()) }
    var out by remember { mutableStateOf("") }
    var confirmDelete by remember { mutableStateOf(false) }
    fun save() = file.writeText(code)
    BackHandler { save(); onBack() }
    Column(Modifier.fillMaxSize().systemBarsPadding().imePadding().padding(8.dp)) {
        Row(Modifier.fillMaxWidth()) {
            TextButton(onClick = { save(); onBack() }) { Text("‹ Назад") }
            Spacer(Modifier.weight(1f))
            TextButton(onClick = { confirmDelete = true }) { Text("Удалить") }
            Button(onClick = {
                save(); out = ""
                scope.launch(Dispatchers.IO) {
                    val w = Runner.run(ctx, code) { line -> scope.launch(Dispatchers.Main) { out += line + "\n" } }
                    if (w != null) withContext(Dispatchers.Main) { out += "Виджет собран ✔ (добавьте его на главный экран)\n" }
                }
            }) { Text("▶ Run") }
        }
        OutlinedTextField(
            code, { code = it }, Modifier.weight(1f).fillMaxWidth(),
            textStyle = TextStyle(fontFamily = FontFamily.Monospace, fontSize = 13.sp)
        )
        Text("Консоль", Modifier.padding(top = 8.dp), style = MaterialTheme.typography.labelMedium)
        Text(
            out, Modifier.weight(0.7f).fillMaxWidth().verticalScroll(rememberScrollState()),
            fontFamily = FontFamily.Monospace, fontSize = 13.sp
        )
    }
    if (confirmDelete) AlertDialog(
        onDismissRequest = { confirmDelete = false },
        confirmButton = { TextButton(onClick = { file.delete(); onBack() }) { Text("Удалить") } },
        dismissButton = { TextButton(onClick = { confirmDelete = false }) { Text("Отмена") } },
        title = { Text("Удалить ${file.name}?") }
    )
}
