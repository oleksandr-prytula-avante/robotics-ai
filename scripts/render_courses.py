"""Render the curated Udemy catalogue and its links. Run: python3 scripts/render_courses.py."""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / 'courses.json').read_text())
COURSES = {c['id']: c for c in DATA['courses']}
DEVELOPMENT_CODES = {track['id']: track['code']
                     for track in json.loads((ROOT / 'development-map.json').read_text())['tracks']}
LEARNING_HOURS = json.loads((ROOT / 'literature.json').read_text())['learning_hours_total']

def esc(value):
    return html.escape(str(value), quote=True)

def bi(ru, en=None):
    if isinstance(ru, dict):
        ru, en = ru['ru'], ru['en']
    return f'<span lang="ru">{esc(ru)}</span><span lang="en">{esc(en)}</span>'

def link(cid, detail=False):
    c = COURSES[cid]
    return f'<a href="{esc("#course-" + cid if detail else c["url"])}">{esc(c["title"])}</a>'

STATUS = {
    'strong': ('Хорошее совпадение', 'Strong match'),
    'partial': ('Частичное покрытие', 'Partial coverage'),
    'gap': ('Прямого курса не найдено', 'No direct match found'),
    'no_purchase': ('Без новой покупки', 'No new purchase'),
}

def route_table(routes, group, back, display_codes=None):
    rows = []
    for rid, route in routes.items():
        refs = '<br>'.join(link(c, True) for c in route['courses']) or bi('Новая покупка не нужна', 'No new purchase')
        code = (display_codes or {}).get(rid, rid)
        return_link = f'<a href="{back}#{rid}">{esc(code)}</a>' if group != 'legacy' else esc(rid)
        rows.append(f'<tr id="route-{rid}"><td><b>{return_link}</b><br>{bi(route["title"])}</td><td>{refs}</td><td><span class="tag">{bi(*STATUS[route["status"]])}</span><p>{bi(route["note"])}</p></td></tr>')
    return '<div class="table-wrap"><table><thead><tr><th>'+bi('Секция', 'Section')+'</th><th>'+bi('Курс → карточка и покупка', 'Course → details and purchase')+'</th><th>'+bi('Как использовать', 'How to use')+'</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>'

source = (ROOT / 'library.html').read_text()
prefix = source.split('<main class="main">')[0] + '<main class="main">'
prefix = prefix.replace('Литература и исходники · Robotics &amp; AI', 'Курсы Udemy · Robotics &amp; AI').replace('Reading and originals · Robotics &amp; AI', 'Udemy courses · Robotics &amp; AI').replace('class="active" href="library.html"', 'class="" href="library.html"')
parts = [prefix]
parts.append('<div class="hero"><span class="eyebrow">UDEMY · 15.10.2026</span><h1>'+bi('Видеокурсы к каждой секции', 'Video courses for every section')+'</h1><p class="lead">'+bi('23 курса с проверенной отдельной покупкой. Маршрут для 39 секций основной программы, исходных M01–M24 и 22 направлений развития.', '23 courses with verified individual-purchase offers. Routes for 39 core sections, original M01–M24 and 22 development tracks.')+'</p></div>')
parts.append('<div class="note"><p>'+bi('Проверены страницы Udemy, содержание, требования, даты обновления и возможность отдельной покупки. Платные уроки не просмотрены: это подборка по открытой программе, а не рецензия на полный курс. Все выбранные курсы на английском; наличие и качество русских субтитров не подтверждены.', 'Udemy pages, syllabi, requirements, update dates and individual-purchase offers were checked. Paid lessons were not watched: this is a public-syllabus selection, not a review of complete courses. All selected courses are in English; Russian subtitle availability and quality are unverified.')+'</p><p>'+bi('Цены — снимок предложения в USD от 15.10.2026, зависят от аккаунта, региона и акции. Итог проверять на Udemy. Курсы покупать по мере прохождения: повторное упоминание означает ту же покупку.', 'Prices are USD offer snapshots from 15 October 2026 and depend on account, region and promotion. Check the final price on Udemy. Buy as you progress: repeated mentions refer to the same purchase.')+'</p></div>')
parts.append('<section class="module" id="start"><h2>'+bi('С чего начать', 'Where to start')+'</h2><ol>')
for cid in DATA['starter']:
    c = COURSES[cid]
    parts.append(f'<li>{link(cid, True)} · ${c["price_usd_snapshot"]:.2f}</li>')
starter_total = sum(round(COURSES[cid]['price_usd_snapshot'] * 100) for cid in DATA['starter']) / 100
parts.append('</ol><p>'+bi(f'Эти три курса стоили ${starter_total:.2f} на момент проверки. C++ брать, если диагностика M01 выявила пробелы; ROS и математику проходить параллельно с заданиями. Следующая очередь: электроника → один CAD → ESP-IDF.', f'These three courses totalled ${starter_total:.2f} at verification. Buy C++ if the M01 diagnostic finds gaps; study ROS and mathematics alongside the tasks. Next: electronics → one CAD tool → ESP-IDF.')+'</p><p>'+bi(f'{LEARNING_HOURS} ч — общий объём изучения программы. Рекомендованные фрагменты видео не привязаны к длительности уроков и помесячным заданиям, поэтому календарь не гарантирует покрытие каждого видео. Если смотреть курс, учитывать фактическое время внутри учебных часов и записывать его; полная длительность курса не добавляется автоматически. Дополнительное обучение сверх этих часов требует пересчёта.', f'The programme allocates {LEARNING_HOURS} h to learning in total. Recommended video sections are not mapped to lesson durations or monthly tasks, so the calendar does not guarantee coverage of every video. If watched, count and log actual viewing within learning time; full course durations are not automatically added. Extra study beyond these hours requires a reforecast.')+'</p></section>')
public_recheck = DATA.get('public_pages_rechecked_on')
if public_recheck:
    date_ru = '.'.join(reversed(public_recheck.split('-')))
    parts.append('<p class="note">'+bi(
        f'Открытые страницы всех 23 курсов перепроверены {date_ru}. Цены остаются снимком от 15.10.2026.',
        f'All 23 public course pages were rechecked on {public_recheck}. Prices are the 15 October 2026 snapshot.')
        +' <a href="theory-audit.md">'+bi('Темы и самостоятельные проверки', 'Topics and mastery checks')+'</a></p>')
parts.append('<p><a href="library.html#foundation-path">'+bi('Связная база и часы изучения →', 'Connected foundations and learning hours →')+'</a> · <a href="learning-guides.md">'+bi('Пояснения к лабораторным', 'Lab study notes')+'</a></p>')
parts.append('<p class="course-jumps">'+ ' · '.join(f'<a href="#{id}">{bi(ru,en)}</a>' for id,ru,en in [('academic','Подготовка уровня бакалавриата','Undergraduate preparation'),('core','Все секции','All sections'),('catalog','23 курса','23 courses'),('legacy','Исходные модули','Original modules'),('growth','Развитие','Development')])+'</p>')
parts.append('<section id="academic"><h2>'+bi('Подготовка уровня бакалавриата', 'Undergraduate preparation')+'</h2><p>'+bi(
    'Порядок ниже ориентирован на содержание инженерных программ по робототехнике. Ссылки на этапы показывают, где применить материал. Полные курсы и дополнительные лабораторные требуют отдельного времени: действующий календарь ядра заполнен. Для зачёта предметов сверяй требования выбранного университета.',
    'The sequence follows undergraduate robotics engineering curricula. Stage links show where to apply each topic. Complete courses and extra labs require separate time because the current core calendar is full. Check credit requirements with the intended university.')+'</p>')
for unit in DATA['academic_route']:
    stage_links = []
    for stage in unit['stages']:
        target = 'projects.html#tail-pcb' if stage == 'TAIL_PCB' else f'curriculum.html#{stage}'
        stage_links.append(f'<a href="{esc(target)}">{esc(stage)}</a>')
    parts.append('<article class="module"><h3>'+bi(unit['title'])+'</h3><p>'+', '.join(stage_links)+'</p>')
    for key, label in [('watch', ('Что смотреть', 'What to watch')), ('read', ('Что читать', 'What to read'))]:
        parts.append('<h4>'+bi(*label)+'</h4><ul>')
        for resource in unit[key]:
            parts.append(f'<li><a href="{esc(resource["url"])}">{esc(resource["title"])}</a><p>{bi(resource["selection"])}</p></li>')
        parts.append('</ul>')
    parts.append('<p><strong>'+bi('Проверка освоения', 'Mastery check')+'</strong></p><p>'+bi(unit['check'])+'</p></article>')
parts.append('</section>')
parts.append('<section id="core"><h2>'+bi('Основная программа: секция → курс', 'Core programme: section → course')+'</h2>'+route_table(DATA['core_routes'],'core','curriculum.html')+'</section>')
parts.append('<section id="catalog"><h2>'+bi('Карточки курсов и прямые ссылки', 'Course details and direct links')+'</h2>')
for c in DATA['courses']:
    uses = [rid for rid,r in DATA['core_routes'].items() if c['id'] in r['courses']]
    badge = {'selected':('Выборочно по программе','Selected course sections'),'optional':('Необязательное дополнение','Optional supplement'),'alternative':('Альтернативное оборудование','Alternative hardware')}[c['tier']]
    parts.append(f'<article class="module anchor" id="course-{c["id"]}"><span class="tag">{bi(*badge)}</span><h3>{esc(c["title"])}</h3><p>{esc(c["instructor"])} · English · {esc(c["duration"])}</p><p class="small">'+bi(f'Обновлён: {c["updated"]} · {c["rating"]}/5 · {c["ratings"]:,} оценок', f'Updated: {c["updated"]} · {c["rating"]}/5 · {c["ratings"]:,} ratings')+'</p><p><b>'+bi('Что смотреть: ', 'Watch: ')+'</b>'+bi(c['watch'])+'</p><p><b>'+bi('Ограничения: ', 'Limitations: ')+'</b>'+bi(c['limitations'])+'</p>')
    if uses:
        parts.append('<p>'+bi('Секции: ', 'Sections: ')+', '.join(f'<a href="#route-{rid}">{rid}</a>' for rid in uses)+'</p>')
    parts.append(f'<a class="button secondary" href="{esc(c["url"])}">'+bi('Открыть курс на Udemy', 'Open course on Udemy')+'</a><p class="small">'+bi(f'Отдельная покупка доступна при проверке · ${c["price_usd_snapshot"]:.2f} · 15.10.2026', f'Individual purchase available when checked · ${c["price_usd_snapshot"]:.2f} · 15 Oct 2026')+'</p></article>')
parts.append('</section><section id="legacy"><h2>'+bi('Исходные M01–M24: перенесённые и отложенные темы', 'Original M01–M24: moved and deferred topics')+'</h2><p>'+bi('Остальные M-модули представлены в основной таблице. Здесь пять исходных модулей, которые перенесены или вынесены из ядра программы.', 'The other M modules appear in the core table. These five original modules were moved or deferred outside the core.')+'</p>'+route_table(DATA['legacy_routes'],'legacy','full-syllabus.html')+'</section>')
parts.append('<section id="growth"><h2>'+bi('Направления развития', 'Development tracks')+'</h2><p>'+bi('Не входят в обязательные покупки и часы основной программы. Пустая строка курсов означает, что надёжное прямое соответствие не выбрано.', 'Outside mandatory purchases and core programme hours. An empty course selection means no reliable direct match was selected.')+'</p>'+route_table(DATA['growth_routes'],'growth','growth.html',DEVELOPMENT_CODES)+'</section>')
parts.append('<footer>'+bi('Проверка: 15.10.2026 · Маршруты дополнены 11.11.2026 для программы 4.8.', 'Verified: 15 October 2026 · Routes updated 11 November 2026 for programme 4.8.')+' <a href="courses.json">'+bi('Данные подборки', 'Selection data')+'</a></footer></main></div></body></html>')
(ROOT / 'courses.html').write_text('\n'.join(parts)+'\n')

# Idempotent navigation links on active pages; archived originals stay intact.
for path in list(ROOT.glob('*.html')) + list((ROOT / 'months').glob('*.html')):
    text = path.read_text()
    text = re.sub(r'<a\b[^>]*data-course-nav[^>]*>.*?</a>', '', text, flags=re.S)
    relative = '../' if path.parent.name == 'months' else ''
    active = 'active' if path.name == 'courses.html' else ''
    nav = f'<a class="{active}" data-course-nav href="{relative}courses.html">'+bi('Курсы Udemy', 'Udemy courses')+'</a>'
    text, n = re.subn(r'(<a\b[^>]*href="(?:\.\./)?library.html"[^>]*>.*?</a>)', lambda m:m[0]+nav, text, count=1, flags=re.S)
    if n:
        path.write_text(text)

# Put a concise selection directly beside each core section and growth track.
for filename, key in [('curriculum.html','core_routes'),('growth.html','growth_routes')]:
    path = ROOT / filename
    text = re.sub(r'<!-- udemy-route:.*?<!-- /udemy-route -->','',path.read_text(), flags=re.S)
    if filename == 'growth.html':
        text = re.sub(r'<!-- development-code:.*?<!-- /development-code -->', '', text, flags=re.S)
    for rid, route in DATA[key].items():
        refs = ' · '.join(link(cid) for cid in route['courses']) or bi('Новая покупка не нужна.', 'No new purchase needed.')
        block = f'<!-- udemy-route:{rid} --><div class="note course-route"><b>Udemy</b><p>{refs}</p><p>{bi(route["note"])}</p><a href="courses.html#route-{rid}">'+bi('Что смотреть, цены и ограничения →', 'What to watch, prices and limitations →')+'</a></div><!-- /udemy-route -->'
        if filename == 'growth.html':
            code = DEVELOPMENT_CODES[rid]
            summary_pattern = rf'(<details\b[^>]*\bid="{re.escape(rid)}"[^>]*>\s*<summary>)'
            code_block = f'<!-- development-code:{rid} --><span class="growth-code">{esc(code)}</span><!-- /development-code -->'
            text, summary_count = re.subn(summary_pattern, lambda match: match[1] + code_block,
                                          text, count=1, flags=re.S)
            if summary_count != 1:
                raise ValueError(f'Missing development summary growth.html:{rid}')
            pattern = rf'(<details\b[^>]*\bid="{re.escape(rid)}"[^>]*>.*?</summary><div>)'
        else:
            pattern = rf'(<section\b[^>]*\bid="{re.escape(rid)}"[^>]*>.*?</h2>)'
        text, n = re.subn(pattern,lambda m:m[0]+block,text,count=1,flags=re.S)
        if n != 1:
            raise ValueError(f'Missing section {filename}:{rid}')
    path.write_text(text)
print(f'Rendered {len(COURSES)} courses and all route links')

library = ROOT / 'library.html'
text = re.sub(r'<!-- academic-route -->.*?<!-- /academic-route -->', '', library.read_text(), flags=re.S)
link_to_academic = '<!-- academic-route --><p><a href="courses.html#academic">'+bi(
    'Курсы и книги для подготовки уровня бакалавриата', 'Courses and reading for undergraduate preparation')+'</a></p><!-- /academic-route -->'
text = text.replace('<section id="foundation-path">', link_to_academic+'<section id="foundation-path">', 1)
library.write_text(text)
