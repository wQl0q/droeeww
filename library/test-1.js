var SHOW_EXTRA = true; // false = скрыть внеурочку

var S = {
  1: [['Разговоры о важном','08:00','08:40'],['Ин. язык','08:50','09:30'],['Биология','09:50','10:30'],
      ['Физика','10:50','11:30'],['История','11:50','12:30'],['Литература','12:40','13:20'],
      ['Религии России','13:30','14:10'],['Алгебра','14:20','15:00']],
  2: [['Классный час','08:00','08:30'],['Русский язык','08:40','09:20'],['Физкультура','09:40','10:20'],
      ['Химия','10:40','11:20'],['Химия','11:40','12:20'],['Вероятность и стат.','12:30','13:10'],
      ['Геометрия','13:20','14:00']],
  3: [['Алгебра','08:00','08:40'],['Геометрия','08:50','09:30'],['Русский язык','09:50','10:30'],
      ['Русский язык','10:50','11:30'],['Ин. язык','11:50','12:30'],['Литература','12:40','13:20'],
      ['Ин. язык','13:30','14:10']],
  4: [['История','08:00','08:40'],['География','08:50','09:30'],['Труд (технология)','09:50','10:30'],
      ['Обществознание','10:50','11:30'],['Литература','11:50','12:30'],['Информатика','12:40','13:20'],
      ['Физика','13:30','14:10'],['Россия – мои горизонты','14:20','15:00']],
  5: [['Физкультура','08:00','08:40'],['География','08:50','09:30'],['Биология','09:50','10:30'],
      ['Алгебра','10:50','11:30'],['Физика','11:50','12:30'],['ОБиЗР','12:40','13:20']]
};
var X = {
  1: [['За страницами учебника','15:10','15:50'],['За страницами учебника','16:00','16:40'],['Юный журналист','16:00','16:40']],
  2: [['За страницами учебника','14:10','14:50']],
  3: [['За страницами учебника','14:20','15:00'],['За страницами учебника','15:10','15:50']],
  4: [['Юный журналист','15:10','16:40']],
  5: [['Конституция РФ','13:30','14:10']]
};
var SHORT = ['Вс','Пн','Вт','Ср','Чт','Пт','Сб'];
var MON = ['янв','фев','мар','апр','мая','июн','июл','авг','сен','окт','ноя','дек'];

function mins(t) { var p = t.split(':'); return parseInt(p[0], 10) * 60 + parseInt(p[1], 10); }
function lastEnd(d) { var L = S[d]; return L ? mins(L[L.length - 1][2]) : 0; }

var now = new Date();
var cur = now.getHours() * 60 + now.getMinutes();
var day = now.getDay();
var offset = 0;
if (!S[day] || cur > lastEnd(day)) {
  do { offset++; day = (day + 1) % 7; } while (!S[day]);
}
var isToday = offset === 0;
var date = new Date(now.getTime() + offset * 86400000);
var lessons = S[day];

var curIdx = -1, nextIdx = -1;
if (isToday) {
  for (var i = 0; i < lessons.length; i++) {
    if (cur >= mins(lessons[i][1]) && cur < mins(lessons[i][2])) { curIdx = i; break; }
    if (cur < mins(lessons[i][1]) && nextIdx < 0) nextIdx = i;
  }
}
var status;
if (!isToday) status = 'Первый урок в ' + lessons[0][1];
else if (curIdx >= 0) status = 'Идёт урок ' + (curIdx + 1) + ' · ещё ' + (mins(lessons[curIdx][2]) - cur) + ' мин';
else if (nextIdx === 0) status = 'Первый урок в ' + lessons[0][1];
else status = 'Перемена · урок ' + (nextIdx + 1) + ' в ' + lessons[nextIdx][1];

var w = new ListWidget();
w.backgroundGradient = { colors: ['#141e30', '#243b55'], angle: 90 };
w.padding = 10;
w.spacing = 3;

var head = w.addStack();
head.layoutHorizontally();
var h1 = head.addText(SHORT[day] + ', ' + date.getDate() + ' ' + MON[date.getMonth()]);
h1.textSize = 15; h1.bold = true;
var h2 = head.addText(isToday ? 'сегодня' : (offset === 1 ? 'завтра' : 'ближайший'));
h2.textSize = 11; h2.align = 'right'; h2.textColor = '#9fb3c8';

var st = w.addText(status);
st.textSize = 11; st.textColor = '#ffd60a';
w.addSpacer(2);

function row(num, name, start, color, bold, size) {
  var r = w.addStack();
  r.layoutHorizontally();
  r.spacing = 4;
  var n = r.addText(num); n.width = 14; n.textSize = size; n.textColor = color;
  var t = r.addText(name); t.textSize = size; t.textColor = color; t.lineLimit = 1; t.bold = bold;
  var tm = r.addText(start); tm.width = 36; tm.align = 'right'; tm.textSize = size - 1; tm.textColor = color;
}

for (var j = 0; j < lessons.length; j++) {
  var color = '#ffffff', bold = false;
  if (isToday && cur >= mins(lessons[j][2])) color = '#7d8590';
  if (j === curIdx) { color = '#ffd60a'; bold = true; }
  row(String(j + 1), lessons[j][0], lessons[j][1], color, bold, 12);
}

if (SHOW_EXTRA && X[day]) {
  for (var k = 0; k < X[day].length; k++) {
    var e = X[day][k];
    var c = (isToday && cur >= mins(e[2])) ? '#5d6b7a' : '#8ab4f8';
    row('+', e[0], e[1], c, false, 11);
  }
}

console.log(SHORT[day] + ': ' + lessons.length + ' уроков · ' + status);
Script.setWidget(w);
