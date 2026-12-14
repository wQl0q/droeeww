from pathlib import Path

base = Path("ScriptRunner/app/src/main/java/com/example/scriptrunner")
main = base / "MainActivity.kt"
src = main.read_text(encoding="utf-8")

replacements = [
    ('val names = listOf("Проекты", "Scripty", "Виджеты", "Примеры", "Сообщество", "Галерея")',
     'val names = listOf("Проекты", "Scripty", "Виджеты", "Примеры", "Сообщество", "Галерея", "Обучение")'),
    ('val codes = listOf("01", "AI", "02", "03", "04", "05")',
     'val codes = listOf("01", "AI", "02", "03", "04", "05", "LEARN")'),
    ('                            else -> "Галерея и плагины"\n                        }, style = MaterialTheme.typography.headlineMedium',
     '                            5 -> "Галерея и плагины"\n                            else -> "Обучение"\n                        }, style = MaterialTheme.typography.headlineMedium'),
    ('                    else -> ScriptRunnerExtensionsScreen()\n                }',
     '                    5 -> ScriptRunnerExtensionsScreen()\n                    else -> LearningHubScreen(onOpenEditor = { file -> open = file; refresh++ }, onOpenMentor = { tab = 1 })\n                }')
]
for old, new in replacements:
    if old in src:
        src = src.replace(old, new)
if "LearningHubScreen(" not in src:
    raise RuntimeError("Learning hub navigation patch failed: expected navigation anchors not found")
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

private data class CourseLesson(
    val id: String, val module: Int, val title: String, val concept: String,
    val task: String, val starter: String, val hint: String, val expected: String,
    val project: String = ""
)

private val courseModules = listOf(
    "01 · Основы JavaScript",
    "02 · Логика и управление",
    "03 · Функции и структуры данных",
    "04 · Объекты и современный JS",
    "05 · Работа с веб-страницами",
    "06 · Асинхронный JavaScript",
    "07 · Хранение данных и отладка",
    "08 · Итоговый проект",
    "09 · Продвинутые функции и массивы",
    "10 · Классы и организация кода",
    "11 · Инструменты разработчика",
    "12 · Алгоритмы и браузерные API",
    "13 · Текст и данные",
    "14 · Асинхронность и API",
    "15 · Архитектура приложений",
    "16 · Выпускной проект"
)

private val courseLessons = listOf(
    CourseLesson("variables",0,"Переменные и значения","const объявляет значение, которое нельзя переназначить; let — переменную, которую можно менять. Строки пишутся в кавычках, числа — без них.",
        "Создай переменную userName со значением «Алекс» и выведи приветствие «Привет, Алекс».",
        "const userName = \"Алекс\";\nconsole.log(\"Привет, \" + userName);","Соедини строку и переменную оператором +.","Привет, Алекс","Мини-проект модуля: калькулятор двух чисел."),
    CourseLesson("types",0,"Типы и операторы","JavaScript работает со строками, числами и boolean. Операторы +, -, *, / выполняют вычисления.",
        "Вычисли сумму 12 и 8 и выведи число 20.",
        "const a = 12;\nconst b = 8;\nconsole.log(a + b);","Сложи a и b через +.","20","Добавь в калькулятор вычитание, умножение и деление."),
    CourseLesson("conditions",1,"Условия if / else","if выполняет блок, когда условие истинно; else — когда оно ложно. Для сравнения используй ===, >, < и >=.",
        "Если score больше или равен 50, выведи «Сдано».",
        "const score = 72;\nif (score >= 50) {\n console.log(\"Сдано\");\n} else {\n console.log(\"Повтори попытку\");\n}",
        "Условие должно быть score >= 50.","Сдано","Мини-проект: текстовая игра с несколькими исходами."),
    CourseLesson("loops",1,"Циклы for и while","Цикл повторяет инструкции. В for указываются старт, условие и шаг; while работает, пока условие истинно.",
        "Выведи числа 1, 2 и 3 с новой строки.",
        "for (let i = 1; i <= 3; i++) {\n console.log(i);\n}","Поставь i = 1, условие i <= 3 и шаг i++.","1\n2\n3","Добавь в игру несколько раундов и счётчик попыток."),
    CourseLesson("functions",2,"Функции и return","Функция — повторно используемый блок кода. Параметры принимают данные, return возвращает результат.",
        "Напиши функцию double(n), возвращающую n * 2. Проверь на числе 6.",
        "function double(n) {\n return n * 2;\n}\nconsole.log(double(6));","Верни результат через return, затем вызови функцию.","12","Мини-проект: набор функций для менеджера задач."),
    CourseLesson("arrays",2,"Массивы и методы","Массив хранит упорядоченный список. push добавляет элемент, length показывает количество, map создаёт новый массив.",
        "Создай массив из трёх фруктов и выведи его длину.",
        "const fruits = [\"яблоко\", \"груша\", \"слива\"];\nconsole.log(fruits.length);","У массива есть свойство length.","3","Сделай список задач: добавление, удаление и вывод."),
    CourseLesson("objects",3,"Объекты и свойства","Объект хранит данные в парах ключ-значение. Свойства читаются через точку или квадратные скобки.",
        "Создай объект user с name «Ира» и выведи имя.",
        "const user = { name: \"Ира\", level: 1 };\nconsole.log(user.name);","Обратись к свойству через user.name.","Ира","Мини-проект: каталог объектов с названием и характеристиками."),
    CourseLesson("modern",3,"Современный синтаксис","Стрелочные функции сокращают запись функций. Шаблонные строки используют обратные кавычки и вставки \${...}.",
        "Создай стрелочную функцию greet(name), возвращающую «Привет, Ли».",
        "const greet = (name) => `Привет, \${name}`;\nconsole.log(greet(\"Ли\"));","Верни шаблонную строку с \${name}.","Привет, Ли","Раздели каталог на функции и модули."),
    CourseLesson("dom",4,"DOM и элементы страницы","DOM — объектное представление HTML. JavaScript может находить элементы и менять их текст и классы.",
        "Выполни пример с объектом-данными: выведи текст кнопки, который будет использоваться в интерфейсе.",
        "const button = { textContent: \"Нажми меня\" };\nconsole.log(button.textContent);","Прочитай свойство textContent.","Нажми меня","Проект: интерактивная страница с кнопками и формой. В текущем Android-раннере DOM недоступен; тему изучай на примерах модели DOM."),
    CourseLesson("events",4,"События и формы","В браузере события сообщают о действиях пользователя. Обработчик события запускает функцию. Этот API относится к браузерной среде.",
        "Смоделируй обработчик: вызови функцию handleClick и выведи сообщение.",
        "function handleClick() {\n console.log(\"Кнопка нажата\");\n}\nhandleClick();","Вызови функцию после её объявления.","Кнопка нажата","Добавь обработчики кнопок и проверку формы на веб-странице."),
    CourseLesson("json",5,"JSON и обмен данными","JSON — текстовый формат обмена данными. JSON.stringify превращает объект в строку, JSON.parse — строку в объект.",
        "Преобразуй объект {level: 2} в JSON и выведи строку.",
        "const data = { level: 2 };\nconsole.log(JSON.stringify(data));","Используй JSON.stringify(data).","{\"level\":2}","Проект: приложение, которое читает и отображает данные."),
    CourseLesson("async",5,"Асинхронность и Promise","Promise представляет результат операции, который может появиться позже. async/await помогает писать асинхронный код. Сетевой fetch доступен не во всех средах.",
        "Создай Promise, который успешно возвращает слово «Готово», и обработай его через then.",
        "Promise.resolve(\"Готово\").then(value => console.log(value));","Начни с Promise.resolve(...).","Готово","Собери приложение с запросом к API в браузере. Встроенный раннер может иметь ограничения сети."),
    CourseLesson("storage",6,"Сохранение данных","В браузере localStorage хранит строки между запусками. В Android-раннере вместо него используй доступные файловые API приложения.",
        "Смоделируй сериализацию настроек в JSON и выведи результат.",
        "const settings = { theme: \"dark\" };\nconst saved = JSON.stringify(settings);\nconsole.log(saved);","Преобразуй объект через JSON.stringify.","{\"theme\":\"dark\"}","Проект: приложение заметок с сохранением и загрузкой данных."),
    CourseLesson("debug",6,"Отладка и обработка ошибок","Отладка — поиск причины неправильного поведения. try/catch позволяет обработать исключение и показать понятное сообщение.",
        "Обработай ошибку JSON.parse для некорректной строки и выведи «Ошибка данных».",
        "try {\n JSON.parse(\"не JSON\");\n} catch (error) {\n console.log(\"Ошибка данных\");\n}","Помести JSON.parse внутрь try, а вывод — в catch.","Ошибка данных","Проверь приложение заметок на пустые и некорректные данные."),
    CourseLesson("scope",8,"Область видимости и замыкания","Область видимости определяет доступность переменных. Замыкание сохраняет доступ к переменным внешней функции.",
        "Создай счётчик: два вызова должны вывести 1 и 2.",
        "function makeCounter() {\n let count = 0;\n return function() { count++; return count; };\n}\nconst counter = makeCounter();\nconsole.log(counter());\nconsole.log(counter());",
        "Переменная count должна находиться внутри makeCounter.","1\n2","Проект: несколько независимых счётчиков."),
    CourseLesson("arraymethods",8,"Методы массивов: map, filter, find","map преобразует элементы, filter отбирает элементы по условию, find возвращает первое совпадение.",
        "Оставь в массиве только числа больше 3.",
        "const numbers = [1, 4, 2, 7];\nconsole.log(numbers.filter(n => n > 3).join(\",\"));",
        "В filter верни условие n > 3.","4,7","Проект: фильтр каталога."),
    CourseLesson("reduce",8,"Метод reduce","reduce сводит массив к одному значению, например сумме.",
        "Посчитай сумму [2, 3, 5].",
        "const numbers = [2, 3, 5];\nconsole.log(numbers.reduce((sum, n) => sum + n, 0));",
        "Начальное значение аккумулятора — 0.","10","Проект: корзина покупок с подсчётом стоимости."),
    CourseLesson("destructuring",8,"Деструктуризация и spread","Деструктуризация извлекает значения. Spread (...) копирует и раскрывает элементы, rest собирает оставшиеся аргументы.",
        "Извлеки имя и добавь элемент в копию массива.",
        "const user = { name: \"Мира\" };\nconst { name } = user;\nconst copy = [...[1, 2], 3];\nconsole.log(name);\nconsole.log(copy.join(\",\"));",
        "Используй const { name } и [...array, 3].","Мира\n1,2,3","Проект: безопасное обновление профиля."),
    CourseLesson("classes",9,"Классы и экземпляры","Класс описывает структуру объектов. constructor задаёт начальные свойства, методы — поведение.",
        "Создай класс Animal с именем и методом speak.",
        "class Animal {\n constructor(name) { this.name = name; }\n speak() { return this.name; }\n}\nconsole.log(new Animal(\"Рекс\").speak());",
        "Метод speak возвращает this.name.","Рекс","Проект: каталог персонажей."),
    CourseLesson("inheritance",9,"Наследование и композиция","extends создаёт дочерний класс, super вызывает конструктор родителя. Композиция объединяет отдельные части поведения.",
        "Создай Dog, наследующий Animal, и выведи имя.",
        "class Animal { constructor(name) { this.name = name; } }\nclass Dog extends Animal {}\nconsole.log(new Dog(\"Бим\").name);",
        "Dog наследует constructor родителя.","Бим","Проект: типы задач или пользователей."),
    CourseLesson("modules",9,"Модули import и export","Модули делят код на файлы. export открывает значения, import подключает их. Синтаксис зависит от среды запуска.",
        "Смоделируй функцию, которую можно было бы экспортировать.",
        "const add = (a, b) => a + b;\nconsole.log(add(4, 6));",
        "В раннере выполни функцию напрямую; import/export изучай для ES Modules.","10","Проект: разнеси приложение по модулям."),
    CourseLesson("regex",10,"Регулярные выражения","Регулярные выражения задают шаблоны поиска в строках. test проверяет совпадение.",
        "Проверь, есть ли цифра в строке.",
        "console.log(/\\d/.test(\"room 42\"));",
        "Шаблон \\d означает цифру.","true","Проект: проверка введённых данных."),
    CourseLesson("dates",10,"Даты и Math","Date работает с датами и временем, Math содержит математические функции.",
        "Округли 4.7 вверх.",
        "console.log(Math.ceil(4.7));","Используй Math.ceil.","5","Проект: таймер или калькулятор дат."),
    CourseLesson("errors",10,"Собственные ошибки и throw","throw создаёт исключение. try/catch позволяет обработать его и показать понятное сообщение.",
        "Обработай ошибку деления на ноль.",
        "function divide(a, b) { if (b === 0) throw new Error(\"zero\"); return a / b; }\ntry { divide(5, 0); } catch (e) { console.log(\"Ошибка обработана\"); }",
        "Проверь b === 0 до деления.","Ошибка обработана","Проект: калькулятор с проверкой входных данных."),
    CourseLesson("testing",10,"Основы тестирования","Тест сравнивает фактический результат с ожидаемым и помогает замечать ошибки после изменений.",
        "Проверь, что multiply(3, 4) равно 12.",
        "function multiply(a, b) { return a * b; }\nconsole.log(multiply(3, 4) === 12);",
        "Сравни результат с 12 через ===.","true","Проект: тесты для менеджера задач."),
    CourseLesson("algorithms",11,"Алгоритмы и сложность","Алгоритм — последовательность шагов. Сложность оценивает рост числа операций, например O(n).",
        "Найди максимум в массиве циклом.",
        "const values = [3, 9, 2, 7];\nlet max = values[0];\nfor (const value of values) { if (value > max) max = value; }\nconsole.log(max);",
        "Начни с первого элемента и обновляй max.","9","Проект: набор алгоритмов поиска."),
    CourseLesson("sorting",11,"Поиск и сортировка","Линейный поиск проверяет элементы по очереди. Для сортировки чисел передавай sort функцию сравнения.",
        "Отсортируй числа 10, 2, 5.",
        "const values = [10, 2, 5];\nvalues.sort((a, b) => a - b);\nconsole.log(values.join(\",\"));",
        "Для чисел используй a - b.","2,5,10","Проект: сортировка задач по приоритету."),
    CourseLesson("browserapi",11,"Браузерные API и события","Браузер предоставляет API таймеров, событий и хранения. Android-раннер не является браузером, поэтому часть API здесь недоступна.",
        "Смоделируй вызов обработчика события.",
        "function onReady() { console.log(\"Приложение готово\"); }\nonReady();",
        "Вызови функцию-обработчик.","Приложение готово","Проект: веб-страница с событиями и таймером."),
    CourseLesson("security",11,"Безопасность и чистота кода","Проверяй пользовательский ввод, не вставляй непроверенный текст как HTML, используй понятные имена и небольшие функции.",
        "Проверь, что значение является конечным числом.",
        "const value = 42;\nif (typeof value === \"number\" && Number.isFinite(value)) console.log(\"OK\");",
        "Используй typeof и Number.isFinite.","OK","Проект: валидатор данных для менеджера задач."),
    CourseLesson("comments",0,"Комментарии и стиль","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "const result=2+3;\nconsole.log(result);","Изучи выражение в примере и попробуй изменить входные данные.","5"),
    CourseLesson("constlet",0,"Выбор const и let","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "let count=1;\ncount++;\nconsole.log(count);","Изучи выражение в примере и попробуй изменить входные данные.","2"),
    CourseLesson("strict",1,"Строгое сравнение","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "console.log(5 === \"5\");","Изучи выражение в примере и попробуй изменить входные данные.","false"),
    CourseLesson("coercion",1,"Преобразование типов","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "console.log(Number(\"42\")+8);","Изучи выражение в примере и попробуй изменить входные данные.","50"),
    CourseLesson("logic",2,"Логические операторы","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "const n=7;\nconsole.log(n>=1 && n<=10);","Изучи выражение в примере и попробуй изменить входные данные.","true"),
    CourseLesson("switch",2,"Конструкция switch","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "const color=\"red\";\nswitch(color){case \"red\":console.log(\"Красный\");break;default:console.log(\"Другой\");}","Изучи выражение в примере и попробуй изменить входные данные.","Красный"),
    CourseLesson("dowhile",3,"Цикл do...while","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "let i=1;\ndo{console.log(i);i++;}while(i<=1);","Изучи выражение в примере и попробуй изменить входные данные.","1"),
    CourseLesson("breakcontinue",3,"break и continue","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "for(let i=1;i<=3;i++){if(i===2)continue;console.log(i);}","Изучи выражение в примере и попробуй изменить входные данные.","1\n3"),
    CourseLesson("defaults",4,"Параметры по умолчанию","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "function greet(name=\"Гость\"){return \"Привет, \"+name;}\nconsole.log(greet());","Изучи выражение в примере и попробуй изменить входные данные.","Привет, Гость"),
    CourseLesson("recursion",4,"Рекурсия","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "function countdown(n){if(n===0)return 0;return n;}\nconsole.log(countdown(3));","Изучи выражение в примере и попробуй изменить входные данные.","3"),
    CourseLesson("indexing",5,"Индексы и slice","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "const items=[\"синий\",\"зелёный\",\"жёлтый\"];\nconsole.log(items[1]);","Изучи выражение в примере и попробуй изменить входные данные.","зелёный"),
    CourseLesson("includes",5,"Проверка элементов","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "console.log([2,5,7].includes(7));","Изучи выражение в примере и попробуй изменить входные данные.","true"),
    CourseLesson("foreach",6,"Метод forEach","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "[\"a\",\"b\"].forEach(x=>console.log(x));","Изучи выражение в примере и попробуй изменить входные данные.","a\nb"),
    CourseLesson("sortstrings",6,"Сортировка строк","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "const words=[\"груша\",\"арбуз\",\"банан\"];\nwords.sort();\nconsole.log(words.join(\",\"));","Изучи выражение в примере и попробуй изменить входные данные.","арбуз,банан,груша"),
    CourseLesson("optional",8,"Опциональная цепочка","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "const p={user:{name:\"Аня\"}};\nconsole.log(p.user?.name);","Изучи выражение в примере и попробуй изменить входные данные.","Аня"),
    CourseLesson("nullish",8,"Оператор ??","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "const name=null;\nconsole.log(name ?? \"Без имени\");","Изучи выражение в примере и попробуй изменить входные данные.","Без имени"),
    CourseLesson("static",9,"Статические методы","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "class Tools{static label(){return \"Готово\";}}\nconsole.log(Tools.label());","Изучи выражение в примере и попробуй изменить входные данные.","Готово"),
    CourseLesson("getters",9,"Геттеры","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "const p={first:\"Ира\",get full(){return this.first+\" Ким\";}};\nconsole.log(p.full);","Изучи выражение в примере и попробуй изменить входные данные.","Ира Ким"),
    CourseLesson("trim",10,"Обработка строк","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "console.log(\"  hello  \".trim());","Изучи выражение в примере и попробуй изменить входные данные.","hello"),
    CourseLesson("splitjoin",10,"split и join","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "console.log(\"a,b,c\".split(\",\").length);","Изучи выражение в примере и попробуй изменить входные данные.","3"),
    CourseLesson("linear",11,"Линейный поиск","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "console.log([4,8,2].indexOf(8));","Изучи выражение в примере и попробуй изменить входные данные.","1"),
    CourseLesson("set",11,"Set и уникальные значения","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "console.log([...new Set([1,1,2])].join(\",\"));","Изучи выражение в примере и попробуй изменить входные данные.","1,2"),
    CourseLesson("template",12,"Шаблонные строки","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "const name=\"Сэм\";\nconsole.log(`Привет, \${name}!`);","Изучи выражение в примере и попробуй изменить входные данные.","Привет, Сэм!"),
    CourseLesson("replace",12,"Замена текста","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "console.log(\"hello-world\".replace(\"-\",\" \"));","Изучи выражение в примере и попробуй изменить входные данные.","hello world"),
    CourseLesson("allsettled",13,"Promise.allSettled","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "Promise.allSettled([Promise.resolve(1),Promise.resolve(2)]).then(x=>console.log(x.length));","Изучи выражение в примере и попробуй изменить входные данные.","2"),
    CourseLesson("callback",13,"Функции обратного вызова","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "function run(callback){callback();}\nrun(()=>console.log(\"Готово\"));","Изучи выражение в примере и попробуй изменить входные данные.","Готово"),
    CourseLesson("separation",14,"Разделение ответственности","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "function clean(name){return name.trim();}\nconsole.log(clean(\"  Лена  \"));","Изучи выражение в примере и попробуй изменить входные данные.","Лена"),
    CourseLesson("validation",14,"Проверка данных","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "const n=5;\nconsole.log(Number.isFinite(n)&&n>0);","Изучи выражение в примере и попробуй изменить входные данные.","true"),
    CourseLesson("immutable",14,"Неизменяемые обновления","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "const user={level:1};\nconst updated={...user,level:2};\nconsole.log(updated.level);","Изучи выражение в примере и попробуй изменить входные данные.","2"),
    CourseLesson("todoadd",15,"Добавление задач","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "const tasks=[];\ntasks.push({title:\"Повторить JS\"});\nconsole.log(tasks[0].title);","Изучи выражение в примере и попробуй изменить входные данные.","Повторить JS"),
    CourseLesson("todofilter",15,"Фильтрация задач","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "const tasks=[{done:false},{done:true}];\nconsole.log(tasks.filter(t=>!t.done).length);","Изучи выражение в примере и попробуй изменить входные данные.","1"),
    CourseLesson("todocomplete",15,"Завершение задачи","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "const tasks=[{done:false}];\ntasks[0].done=true;\nconsole.log(tasks[0].done);","Изучи выражение в примере и попробуй изменить входные данные.","true"),
    CourseLesson("todosummary",15,"Сводка проекта","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "const tasks=[{done:true},{done:false}];\nconsole.log(tasks.length);\nconsole.log(tasks.filter(t=>t.done).length);","Изучи выражение в примере и попробуй изменить входные данные.","2\n1"),
    CourseLesson("todoedge",15,"Проверка пустого списка","Разбери пример, запусти код и измени его, чтобы проверить, как работает эта возможность JavaScript.",
        "Выполни пример и убедись, что результат соответствует ожидаемому.",
        "const tasks=[];\nconsole.log(tasks.length===0);","Изучи выражение в примере и попробуй изменить входные данные.","true"),
    CourseLesson("final",7,"Финальный проект: менеджер задач","Собери программу из функций и массива объектов. Она должна добавлять задачи, показывать список и считать их количество.",
        "Напиши работающий мини-менеджер: создай массив задач, добавь задачу и выведи название и количество.",
        "const tasks = [{ title: \"Изучить JS\" }];\ntasks.push({ title: \"Сделать проект\" });\nconsole.log(tasks[0].title);\nconsole.log(tasks.length);",
        "Используй массив объектов, push, обращение к полю title и length.","Изучить JS\n2","Финальная работа: менеджер задач с добавлением, завершением, фильтрацией и сохранением.")
)

@Composable
fun LearningHubScreen(onOpenEditor: (File) -> Unit, onOpenMentor: () -> Unit) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val prefs = remember { context.getSharedPreferences("learning_progress_v2", Context.MODE_PRIVATE) }
    var done by remember { mutableStateOf(prefs.getStringSet("done", emptySet())?.toSet() ?: emptySet()) }
    var module by remember { mutableIntStateOf(0) }
    var selected by remember { mutableStateOf(courseLessons.first().id) }
    val lesson = courseLessons.first { it.id == selected }
    var code by remember(selected) { mutableStateOf(lesson.starter) }
    var hint by remember(selected) { mutableStateOf(false) }
    var output by remember { mutableStateOf("") }
    var running by remember { mutableStateOf(false) }
    var passed by remember { mutableStateOf(false) }
    val moduleLessons = courseLessons.filter { it.module == module }
    val completedModules = courseModules.indices.count { m -> courseLessons.filter { it.module == m }.all { done.contains(it.id) } }

    Column(Modifier.fillMaxSize().padding(16.dp)) {
        Text("КУРС · JAVASCRIPT", color = MaterialTheme.colorScheme.primary,
            style = MaterialTheme.typography.labelSmall, fontFamily = FontFamily.Monospace)
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
            Text("От новичка к проектам", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.SemiBold)
            Text("${done.size}/${courseLessons.size}", fontFamily = FontFamily.Monospace)
        }
        LinearProgressIndicator(progress = { done.size.toFloat() / courseLessons.size }, modifier = Modifier.fillMaxWidth())
        Text("Модулей завершено: $completedModules из ${courseModules.size}", style = MaterialTheme.typography.labelSmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant)
        LazyColumn(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            item { Text("ПРОГРАММА", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary) }
            items(courseModules.size) { index ->
                val count = courseLessons.count { it.module == index && done.contains(it.id) }
                val total = courseLessons.count { it.module == index }
                Card(Modifier.fillMaxWidth().clickable { module = index; selected = courseLessons.first { it.module == index }.id; output = ""; passed = false },
                    colors = CardDefaults.cardColors(containerColor = if (module == index) MaterialTheme.colorScheme.secondaryContainer else MaterialTheme.colorScheme.surface)) {
                    Row(Modifier.fillMaxWidth().padding(12.dp), horizontalArrangement = Arrangement.SpaceBetween) {
                        Column(Modifier.weight(1f)) {
                            Text(courseModules[index], fontWeight = FontWeight.SemiBold)
                            Text("$count / $total уроков", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                        Text(if (count == total) "ГОТОВО" else "→", color = MaterialTheme.colorScheme.primary)
                    }
                }
            }
            item {
                HorizontalDivider(Modifier.padding(vertical = 4.dp))
                Text("УРОКИ МОДУЛЯ", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary)
            }
            items(moduleLessons) { item ->
                Row(Modifier.fillMaxWidth().clickable { selected = item.id; output = ""; passed = false }.padding(vertical = 8.dp),
                    horizontalArrangement = Arrangement.SpaceBetween) {
                    Text(item.title, modifier = Modifier.weight(1f), fontWeight = if (item.id == selected) FontWeight.Bold else FontWeight.Normal)
                    Text(if (done.contains(item.id)) "✓" else "Открыть", color = MaterialTheme.colorScheme.primary)
                }
                HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
            }
            item {
                Spacer(Modifier.height(8.dp))
                Text(lesson.title, style = MaterialTheme.typography.titleLarge)
                Text(lesson.concept, style = MaterialTheme.typography.bodyMedium)
                Spacer(Modifier.height(8.dp))
                Text("ПРАКТИКА", color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.labelSmall)
                Text(lesson.task)
                OutlinedTextField(code, { code = it; passed = false }, Modifier.fillMaxWidth().heightIn(min = 130.dp),
                    textStyle = MaterialTheme.typography.bodySmall.copy(fontFamily = FontFamily.Monospace),
                    label = { Text("Редактор JavaScript") }, enabled = !running)
                TextButton(onClick = { hint = !hint }) { Text(if (hint) "Скрыть подсказку" else "Показать подсказку") }
                if (hint) Text(lesson.hint, color = MaterialTheme.colorScheme.onSurfaceVariant)
                Button(onClick = {
                    running = true
                    scope.launch {
                        val lines = mutableListOf<String>()
                        withContext(Dispatchers.IO) {
                            Runner.run(context, code, out = { line -> synchronized(lines) { lines.add(line) } })
                        }
                        output = synchronized(lines) { lines.joinToString("\n") }
                        passed = output.contains(lesson.expected)
                        if (passed) {
                            done = done + lesson.id
                            prefs.edit().putStringSet("done", done).apply()
                        }
                        running = false
                    }
                }, enabled = !running && code.isNotBlank(), modifier = Modifier.fillMaxWidth()) {
                    Text(if (running) "Выполняется…" else "Запустить и проверить")
                }
                if (output.isNotBlank()) {
                    Text(if (passed) "Задание принято" else "Вывод консоли", color = if (passed) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant)
                    Text(output, fontFamily = FontFamily.Monospace, style = MaterialTheme.typography.bodySmall)
                }
                if (passed) Text("Прогресс сохранён.", color = MaterialTheme.colorScheme.primary)
                if (lesson.project.isNotBlank()) {
                    Text("ПРОЕКТ МОДУЛЯ", color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.labelSmall)
                    Text(lesson.project, style = MaterialTheme.typography.bodySmall)
                }
                OutlinedButton(onClick = {
                    val file = ScriptFs.unique(ScriptFs.root(context), "course_" + lesson.id + ".js")
                    file.writeText(code + "\n")
                    onOpenEditor(file)
                }, modifier = Modifier.fillMaxWidth()) { Text("Открыть в основном редакторе") }
                OutlinedButton(onClick = {
                    val clipboard = context.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                    val prompt = "Ты наставник по JavaScript. Объясни тему: " + lesson.title + ". Дай сначала наводящую подсказку, не раскрывай решение сразу. Задание: " + lesson.task + "\nМой код:\n" + code
                    clipboard.setPrimaryClip(ClipData.newPlainText("Scripty", prompt))
                    Toast.makeText(context, "Задание скопировано. Вставь его в Scripty.", Toast.LENGTH_SHORT).show()
                    onOpenMentor()
                }, modifier = Modifier.fillMaxWidth()) { Text("Обсудить с Scripty") }
                Spacer(Modifier.height(24.dp))
            }
        }
    }
}
'''
(base / "LearningHub.kt").write_text(learning, encoding="utf-8")
print("Installed the 16-module JavaScript course with 64 practical lessons.")
