"""Accessible HTML timeline, derived only from the active schedule."""
import html
import re
from datetime import date, timedelta

MONTHS_RU = 'января февраля марта апреля мая июня июля августа сентября октября ноября декабря'.split()
MONTHS_EN = 'January February March April May June July August September October November December'.split()

def forecast_dates(schedule, weekly_hours, extra_percent, vacation):
    """Apply the selected forecast scenario to cumulative effort."""
    day = date.fromisoformat(schedule['start'])
    excluded = {date.fromisoformat(value) for value in schedule['excluded_dates']}
    if vacation:
        # Two illustrative weeks starting on the second Monday in July 2027.
        july = date(day.year, 7, 1)
        monday = july + timedelta(days=(-july.weekday()) % 7 + 7)
        excluded.update(monday + timedelta(days=offset) for offset in range(14))
    available = required = 0
    dates = {}
    for item in schedule['items']:
        required += item['minutes'] * (100 + extra_percent)
        while available < required:
            while day.weekday() == 6 or day in excluded:
                day += timedelta(days=1)
            available += weekly_hours * 1000
            finish = day.isoformat()
            day += timedelta(days=1)
        dates[item['id']] = finish
    return dates


def render_controls(tracks, items, bi):
    out = ['<div class="roadmap-controls" data-roadmap-controls hidden>',
           '<div class="roadmap-filters" role="group" aria-labelledby="track-filter-label">',
           '<span id="track-filter-label" class="visually-hidden">' + bi('Фильтр направлений', 'Filter tracks') + '</span>']
    for key, ru, en in [('all', 'Все этапы', 'All stages'), *tracks]:
        out.append(f'<button type="button" class="roadmap-{key}" data-track-filter="{key}" '
                   f'aria-pressed="{str(key == "all").lower()}">{bi(ru, en)}</button>')
    out.append('</div>')
    for lang, label in [('ru', 'Перейти к этапу'), ('en', 'Jump to a stage')]:
        out.append(f'<label class="roadmap-picker" lang="{lang}">{label}'
                   f'<select data-stage-picker aria-controls="roadmap-stage-details">')
        for item in items:
            key = item['id']
            title = html.escape(item['title'][lang])
            out.append(f'<option value="{key}" data-track="{item["track"]}">{key} · {title}</option>')
        out.append('</select></label>')
    out.append('</div>')
    return ''.join(out)


def render_stage_details(items, bi, duration):
    out = ['<div class="roadmap-stage-details" id="roadmap-stage-details" aria-live="polite">']
    for item in items:
        key = item['id']
        out.append(f'<article data-stage-detail="{key}" class="roadmap-stage-card roadmap-{item["track"]}" hidden>'
                   f'<div class="roadmap-stage-heading"><div><span class="roadmap-stage-code">{key}</span>'
                   f'<h3>{bi(item["title"])}</h3></div><div class="roadmap-stage-total">'
                   f'{duration(item["minutes"])}</div></div>')
        dates = ' — '.join(date.fromisoformat(item[field]).strftime('%d.%m.%Y') for field in ('start', 'end'))
        out.append(f'<p class="roadmap-stage-date">{dates} · '
                   + bi('номинальный календарь', 'nominal calendar') + '</p>')
        if item['track'] != 'capacity':
            out.append('<div class="roadmap-effort"><dl>')
            for field, ru, en in [('learn', 'Изучение', 'Study'), ('build', 'Реализация', 'Build'),
                                  ('verify', 'Проверка', 'Verify')]:
                minutes = sum(round(task[field] * 60) for task in item['tasks'])
                out.append(f'<div><dt>{bi(ru, en)}</dt><dd>{duration(minutes)}</dd></div>')
            out.append('</dl></div>')
        out.append('<ol class="roadmap-tasks">')
        for task in item['tasks']:
            out.append(f'<li><span>{bi(task["title"])}</span><small>{duration(round(task["hours"] * 60))}</small></li>')
        out.append(f'</ol><a class="roadmap-detail-link" href="curriculum.html#{key}">'
                   + bi('Полная программа этапа →', 'Full stage syllabus →') + '</a></article>')
    return ''.join([*out, '</div>'])


def render_infographic(schedule, bi, duration):
    start = date.fromisoformat(schedule.get('orientation',{}).get('date',schedule['start']))
    deadline = date.fromisoformat(schedule['deadline'])
    days = (deadline - start).days + 1
    items = {item['id']: item for item in schedule['items']}
    tracks = [
        ('core', 'Инженерная база', 'Foundations'),
        ('hexapod', 'Гексапод', 'Hexapod'),
        ('arm', 'Манипулятор', 'Robotic arm'),
        ('tail', 'Хвост', 'Tail'),
        ('d1', 'Дуэт D1', 'D1 duo'),
        ('gate', 'Приёмки', 'Acceptance'),
        ('capacity', 'Запас', 'Buffer'),
    ]
    active_tracks = {item['track'] for item in items.values()}
    tracks = [track for track in tracks if track[0] in active_tracks]

    def position(day):
        return (day - start).days / days * 100

    def short_date(value):
        return date.fromisoformat(value).strftime('%d.%m.%Y')

    month_labels_ru = 'Янв Фев Мар Апр Май Июн Июл Авг Сен Окт Ноя Дек'.split()
    month_labels_en = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
    month_cells, grid = [], []
    for month in schedule['months']:
        first = date(month['year'], month['month'], 1)
        next_month = (first.replace(day=28) + timedelta(days=4)).replace(day=1)
        left = position(max(first, start))
        width = (min(next_month, deadline + timedelta(days=1)) - max(first, start)).days / days * 100
        styles = f'left:{left:.5f}%;width:{width:.5f}%'
        year = f'<small>{first.year}</small>' if first == start or first.month == 1 else ''
        month_cells.append(f'<a class="roadmap-month" href="{month["page"]}" style="{styles}">{year}'
                           + bi(month_labels_ru[first.month-1], month_labels_en[first.month-1]) + '</a>')
        grid.append(f'<i class="roadmap-gridline" style="left:{left:.5f}%" aria-hidden="true"></i>')

    out = ['<!-- timeline-infographic -->', '<section class="roadmap" id="timeline" aria-labelledby="timeline-title">',
           '<div class="roadmap-heading"><div><h2 id="timeline-title">' + bi('От базы к четырём роботам', 'From foundations to four robots')
           + '</h2></div><a class="roadmap-method" href="method.html">'
           + bi('Расчёт часов ↗', 'Hours & method ↗') + '</a></div>',
           '<div class="roadmap-stats">']
    for value, ru, en in [
        (short_date(schedule['start']), 'Старт учёбы', 'Study starts'),
        (short_date(schedule['work_finish']), 'Номинальный финиш', 'Nominal finish'),
    ]:
        out.append('<div><span class="roadmap-stat-label">' + bi(ru, en)
                   + '</span> <strong>' + value + '</strong></div>')
    out += ['</div>', render_controls(tracks, items.values(), bi),
            '<div class="roadmap-scroll" tabindex="0" role="region" aria-labelledby="timeline-title">',
            '<div class="roadmap-chart"><div class="roadmap-axis"><div>'
            + bi('Направление / часы', 'Track / hours') + '</div><div class="roadmap-months">'
            + ''.join(month_cells) + '</div></div>']
    for track, ru, en in tracks:
        members = [item for item in schedule['items'] if item['track'] == track]
        minutes = sum(round(item['hours'] * 60) for item in members)
        out.append(f'<div class="roadmap-row roadmap-{track}" data-roadmap-track="{track}"><div class="roadmap-label"><span>'
                   + bi(ru, en) + '</span><small>' + duration(minutes)
                   + '</small></div><div class="roadmap-lane">' + ''.join(grid))
        for item in members:
            first, last = item['segments'][0], item['segments'][-1]
            left = position(date.fromisoformat(first['date'])) + first['day_offset_minutes'] / schedule['daily_minutes'] / days * 100
            right = position(date.fromisoformat(last['date'])) + (last['day_offset_minutes'] + last['minutes']) / schedule['daily_minutes'] / days * 100
            width = right - left
            # Gate dates use completion; ordinary bars span their real calendar interval.
            if track == 'gate':
                left = right
            styles = f'left:{left:.5f}%;width:{width:.5f}%'
            classes = 'roadmap-bar' + (' roadmap-gate-marker' if track == 'gate' else '')
            visible = item['id'] if width >= 3.5 and track not in {'gate', 'capacity'} else ''
            for lang in ('ru', 'en'):
                title = (f'{item["id"]} · {item["title"][lang]} · '
                         f'{short_date(item["start"])} — {short_date(item["end"])}')
                out.append(f'<a lang="{lang}" class="{classes}" href="curriculum.html#{item["id"]}" '
                           f'style="{styles}" data-timeline-stage="{item["id"]}" '
                           f'title="{html.escape(title)}" aria-label="{html.escape(title)}">{visible}</a>')
        out.append('</div></div>')
    out += ['</div></div>', '<p class="roadmap-caption">'
            + bi('Номинальный календарь. Выберите полосу или этап, чтобы увидеть задания и часы.',
                 'Nominal calendar. Select a bar or stage to see tasks and hours.') + '</p>',
            '<p class="small"><a href="months/'+schedule['orientation']['date'][:7]+'.html#orientation">'
            + bi(short_date(schedule['orientation']['date'])+' — ознакомление с планом; учебные часы с понедельника.',
                 short_date(schedule['orientation']['date'])+' — programme orientation; study hours begin Monday.')+'</a></p>',
            render_stage_details(items.values(), bi, duration)]
    checkpoints = [
        ('G1', 'hexapod', 'Первая нога', 'First leg'),
        ('G2', 'hexapod', 'Четыре ноги', 'Four legs'),
        ('M23', 'hexapod', 'Гексапод', 'Hexapod'),
        ('G3', 'arm', 'Манипулятор + ИИ', 'Arm + AI'),
        ('T3', 'tail', 'Хвост', 'Tail'),
        ('D1P', 'd1', 'Дуэт D1', 'D1 duo'),
        ('G4', 'gate', 'Общая приёмка', 'Final acceptance'),
    ]
    scenarios = [
        ('Номинал · 40 ч/нед.', 'Nominal · 40 h/week', None),
        ('40 ч · +10%', '40 h · +10%', (40, 10, False)),
        ('40 ч · +15%', '40 h · +15%', (40, 15, False)),
        ('40 ч · +15% · без отпусков', '40 h · +15% · no vacation', (40, 15, False)),
    ]
    out.append('<div class="roadmap-forecast"><div class="roadmap-forecast-heading"><h3>'
               + bi('Когда будут готовы проекты', 'When the projects are ready')
               + '</h3></div><fieldset class="roadmap-scenarios"><legend>'
               + bi('Сравните сроки приёмок · отдых = две недели', 'Compare acceptance dates · time off = two weeks')
               + '</legend>')
    for index, (ru, en, _) in enumerate(scenarios):
        checked = ' checked' if index == 3 else ''
        out.append(f'<input class="visually-hidden" type="radio" name="roadmap-scenario" '
                   f'id="roadmap-scenario-{index}"{checked}><label for="roadmap-scenario-{index}">{bi(ru, en)}</label>')
    for index, (_, _, params) in enumerate(scenarios):
        dates = (forecast_dates(schedule, *params) if params else
                 {key: item['end'] for key, item in items.items()})
        out.append(f'<div class="roadmap-milestones" data-roadmap-scenario="{index}">')
        for key, track, ru, en in checkpoints:
            finish = dates[key]
            out.append(f'<a class="roadmap-checkpoint roadmap-{track}" href="curriculum.html#{key}">'
                       f'<span class="roadmap-step">{key}</span><span><time datetime="{finish}">'
                       + short_date(finish) + '</time><strong>' + bi(ru, en) + '</strong></span></a>')
        out.append('</div>')
    out += ['</fieldset></div><div class="roadmap-footer"><span>'
            + bi('40 ч/нед · Пн–Сб · 6 ч 40 мин/день · без отпусков', '40 h/week · Mon–Sat · 6 h 40 min/day · no vacation')
            + '</span><span>' + bi(f'Воскресенье — выходной; {deadline:%d.%m.%y} — рабочий день',
                                  f'Sunday off; {deadline:%d.%m.%y} is a workday')
            + '</span></div></section><!-- /timeline-infographic -->']
    return '\n'.join(out)


def update_homepage(source, schedule, bi, duration, policy):
    """Refresh the chart after the hero without accumulating generated blocks."""
    source = re.sub(r'<!-- timeline-infographic -->.*?<!-- /timeline-infographic -->', '', source, flags=re.S)
    source = re.sub(r'<section class="roadmap roadmap-foundation".*?</section>', '', source, flags=re.S)
    source = re.sub(r'<div class="timeline-tabs".*?</div>', '', source, flags=re.S)
    source = re.sub(r'<!-- timeline-summary -->.*?<!-- /timeline-summary -->', '', source, flags=re.S)
    # The old homepage repeated the same calendar assumptions in three places.
    source = source.replace('<div class="note">' + policy + '</div>', '')
    source = source.replace('<p>' + policy + '</p>', '')
    deadline = date.fromisoformat(schedule['deadline'])
    for before, after in {
        'Основная программа до конца 2027': f'Основная программа до {deadline:%d.%m.%Y}',
        'Core programme through 2027': f'Core programme through {deadline.day} {MONTHS_EN[deadline.month-1]} {deadline.year}',
        'до конца 2027 года': f'до {deadline.day} {MONTHS_RU[deadline.month-1]} {deadline.year} года',
        'through the end of 2027': f'through {deadline.day} {MONTHS_EN[deadline.month-1]} {deadline.year}',
        'до конца 2027': f'до {deadline:%d.%m.%Y}',
        'before the end of 2027': f'before {deadline.day} {MONTHS_EN[deadline.month-1]} {deadline.year}',
    }.items():
        source = source.replace(before, after)
    source = source.replace('30.09.2028', deadline.strftime('%d.%m.%Y'))
    source = source.replace('30 September 2028', f'{deadline.day} {MONTHS_EN[deadline.month-1]} {deadline.year}')
    source = source.replace('30 сентября 2028 года', f'{deadline.day} {MONTHS_RU[deadline.month-1]} {deadline.year} года')
    source = source.replace('в 2027 году', f'до {schedule["work_finish"][8:10]}.{schedule["work_finish"][5:7]}.{schedule["work_finish"][:4]}')
    source = source.replace('in 2027', f'through {schedule["work_finish"][8:10]}.{schedule["work_finish"][5:7]}.{schedule["work_finish"][:4]}')
    source = re.sub(r'<strong>50</strong>(<span lang="ru">часов в полной неделе</span><span lang="en">hours per full week</span>)',
                     r'<strong>40</strong>\1', source)
    project_count = len(re.findall(r'<article class="project-card\b', source))
    if any(item['id'] == 'D1P' for item in schedule['items']):
        project_count += 1
    allocated = schedule['allocated_minutes']
    facts = (
        '<div class="facts">'
        f'<div class="fact"><strong>{allocated // 60}:{allocated % 60:02}</strong><span lang="ru">часов обязательной работы</span><span lang="en">hours of required work</span></div>'
        '<div class="fact"><strong>40</strong><span lang="ru">часов в полной неделе</span><span lang="en">hours per full week</span></div>'
        f'<div class="fact"><strong>{len(schedule["months"])}</strong><span lang="ru">календарных месяцев</span><span lang="en">calendar months</span></div>'
        f'<div class="fact"><strong>{project_count}</strong><span lang="ru">физических устройств</span><span lang="en">physical devices</span></div>'
        '</div>'
    )
    source = re.sub(r'<div class="facts">.*?</div>(?=<div class="project-grid">)',
                    facts, source, count=1, flags=re.S)
    chart = render_infographic(schedule, bi, duration)
    foundation = render_foundation_infographic_v2(bi, schedule)
    chart = '<div class="timeline-tabs" role="tablist"><button type="button" class="button" id="timeline-tab-projects" role="tab" aria-selected="true" aria-controls="timeline">'+bi(f'Четыре проекта · {schedule["work_finish"][5:7]}/{schedule["work_finish"][:4]}',f'Four projects · {schedule["work_finish"][5:7]}/{schedule["work_finish"][:4]}')+'</button><button type="button" class="button secondary" id="timeline-tab-foundation" role="tab" aria-selected="false" aria-controls="foundation-timeline">'+bi('Сводная таблица · ядро + расширение','Summary table · core + extension')+'</button></div>'+chart+foundation
    _wf = schedule['work_finish']
    source = re.sub(r'<div class="note audit-forecast">.*?</div>', '<div class="note audit-forecast"><p>'+bi(f'Базовая программа (40 ч/нед) завершается {_wf[8:10]}.{_wf[5:7]}.{_wf[:4]}. Любые дополнительные темы и специализированные ветки требуют отдельного выбора и пересчёта после фактической приёмки G4.', f'The baseline programme (40 h/week) finishes {_wf[8:10]}.{_wf[5:7]}.{_wf[:4]}. Any additional topics and specialist branches require a separate selection and reforecast after actual G4 acceptance.')+'</p></div>', source, count=1, flags=re.S)
    assumptions = ('<!-- timeline-summary --><details class="roadmap-assumptions" id="timeline-summary"><summary>'
                   + bi('Условия календаря и запас времени', 'Calendar assumptions and buffer')
                   + '</summary><div><p>' + policy + '</p></div></details><!-- /timeline-summary -->')
    return re.sub(r'(<section class="hero">.*?</section>)',
                  lambda match: match[0] + chart + assumptions, source, count=1, flags=re.S)


def render_foundation_infographic_v2(bi, schedule):
    """Render an integrated 40 h/week route, not a disconnected topic dump.

    The original core stays visible in the first tab.  This mode inserts only the
    Further development blocks that materially strengthen the four physical devices at
    their dependency points; the research-heavy branches remain after G4.
    """
    daily_minutes = 400
    cursor = date.fromisoformat(schedule['start'])
    used_today = 0
    excluded_days = {date.fromisoformat(day) for day in schedule.get('excluded_dates', [])}

    def allocate(minutes):
        nonlocal cursor, used_today
        start = end = cursor
        stage_started = False
        if minutes == 0:
            return start, end
        remaining = int(minutes)
        while remaining:
            if cursor.weekday() == 6 or cursor in excluded_days:
                cursor += timedelta(days=1)
                used_today = 0
                continue
            if not stage_started:
                start = cursor
                stage_started = True
            amount = min(remaining, daily_minutes - used_today)
            remaining -= amount
            used_today += amount
            end = cursor
            if used_today == daily_minutes:
                cursor += timedelta(days=1)
                used_today = 0
        return start, end

    def fmt_hours(minutes):
        hours, remainder = divmod(int(round(minutes)), 60)
        return f'{hours} ч' if not remainder else f'{hours} ч {remainder:02d} мин'

    def pair(ru, en=None):
        return {'ru': ru, 'en': en or ru}

    def extra(code, title, hours, study, outcome, href, placement, reason, en_title=None):
        return {
            'code': code, 'title': pair(title, en_title), 'minutes': hours * 60,
            'study': pair(study), 'outcome': pair(outcome), 'href': href,
            'placement': pair(placement[0], placement[1]), 'reason': pair(reason[0], reason[1]),
        }

    # These blocks are deliberately inserted where they improve a real project:
    # embedded depth before the HIL work, timing/ROS before integration, state
    # estimation before the four-leg expansion, and evidence before G4.
    enabling = {
        'M06': [
            extra('RTOS-1', 'Embedded C++ и владение ресурсами', 20,
                  'RAII, linker/map, аллокации, тестируемость', 'Прошивка с unit-тестами',
                  'https://www.freertos.org/Documentation/02-Kernel/01-About-the-FreeRTOS-kernel',
                  ('Перед M07', 'Before M07'), ('Нужен для предсказуемой прошивки приводов', 'Needed for predictable actuator firmware'),
                  'Embedded C++ ownership and resource use'),
            extra('RTOS-2', 'RTOS primitives', 25,
                  'Tasks, queues, priorities, timers, watchdog', 'Измеренные latency/jitter',
                  'https://www.freertos.org/Documentation/02-Kernel/04-RTOS-design/01-Tasks-and-co-routines',
                  ('Перед M07', 'Before M07'), ('Даёт измеримую realtime-базу для всех устройств', 'Provides a measurable real-time base for every device'),
                  'RTOS primitives'),
            extra('RTOS-3', 'Interrupts и DMA', 20,
                  'ISR, DMA, ring buffers, race conditions', 'Fault-injection протокол',
                  'https://docs.zephyrproject.org/latest/kernel/services/threads/index.html',
                  ('Перед M07', 'Before M07'), ('Снижает риск потери измерений и гонок', 'Reduces data-loss and race-condition risk'),
                  'Interrupts and DMA'),
            extra('MCU-1/2', 'Два MCU и JTAG/SWD', 40,
                  'Два семейства MCU, boot/recovery, profiling, debug', 'Одинаковый тест-протокол на двух платах',
                  'https://docs.platformio.org/en/latest/plus/debugging.html',
                  ('Перед M07', 'Before M07'), ('Закрывает переносимость и отладку, а не только один контроллер', 'Covers portability and debugging beyond one controller'),
                  'Two MCUs and JTAG/SWD'),
        ],
        'M07': [extra('D-H07', 'Параметрическая идентификация привода', 15,
                       'Chirp, friction/inertia/delay, independent validation', 'Модель привода с границами экстраполяции',
                       'growth.html#D-H07-IDENTIFICATION', ('Перед M08', 'Before M08'),
                       ('Уточняет модель до кинематики и управления', 'Refines the actuator model before kinematics and control'),
                       'Parametric actuator identification')],
        'S2': [extra('ROS-PERF', 'ROS middleware и производительность', 20,
                      'QoS, executors, TF, latency, logging', 'Профиль latency/jitter на реальном интерфейсе',
                      'growth.html#G-ROS-PERFORMANCE', ('Перед D2', 'Before D2'),
                      ('Делает ROS-обмен измеримым на всех платформах', 'Makes ROS exchange measurable across all platforms'),
                      'ROS middleware and performance')],
        'M10': [extra('D-FREQ', 'Частотный анализ и настройка', 20,
                      'Bode, margins, ZOH/Tustin, gain scheduling', 'Измеренная частотная модель и настройка',
                      'growth.html#D_FREQ', ('Перед M13', 'Before M13'),
                      ('Улучшает настройку приводов до HIL', 'Improves actuator tuning before HIL'),
                      'Frequency analysis and tuning')],
        'M13': [extra('SIM-FID', 'Валидация цифрового двойника', 15,
                      'Sensor timing, sim-vs-log, model error, replay', 'Отчёт sim-vs-log с измеренными ошибками',
                      'growth.html#G-SIM-FIDELITY', ('Перед M19', 'Before M19'),
                      ('Снижает риск, что походка работает только в симуляции', 'Reduces the risk of a gait working only in simulation'),
                      'Digital-twin validation')],
        'M19': [extra('D-STATE', 'KF/EKF, LQR и контактное оценивание', 40,
                      'State space, observability, KF/EKF, LQR, stance/slip', 'Сравнение фильтров и closed-loop оценивания',
                      'growth.html#D_STATE', ('Перед M22', 'Before M22'),
                      ('Нужно для устойчивого расширения гексапода', 'Needed for robust hexapod expansion'),
                      'KF/EKF, LQR and contact-aided estimation')],
        'M17': [extra('SEC-HRI', 'Безопасность, HRI и ROS-интеграция', 25,
                      'Threat model, SROS2, HRI, PLC handshake', 'Один проверенный safety/HRI сценарий',
                      'growth.html#G-SECURITY-HRI', ('Перед M14/G3', 'Before M14/G3'),
                      ('Закрывает операторский и safety-контур перед приёмкой', 'Closes the operator and safety loop before acceptance'),
                      'Security, HRI and ROS integration')],
        'M24': [extra('EVIDENCE', 'Расширенная верификация и evidence', 15,
                      'Traceability, independent review, release evidence', 'Независимый evidence-пакет перед G4',
                      'growth.html#G-ENGINEERING-EVIDENCE', ('Перед G4', 'Before G4'),
                      ('Делает выпуск устройств убедительнее', 'Makes the device release more credible'),
                      'Extended verification and engineering evidence')],
    }

    # Research-heavy topics stay after G4: they are valuable, but are not
    # hidden prerequisites for releasing the three bounded machines.
    post = [
        extra('D-NUM', 'Численные методы', 30, 'Euler, semi-implicit Euler, RK4, convergence', 'Сравнительный Jupyter-блокнот', 'growth.html#D_NUM', ('После G4', 'After G4'), ('Углубление моделей, не блокирующее выпуск', 'Model-depth work that does not block release'), 'Numerical methods'),
        extra('D-STATS', 'Статистика и идентификация', 40, 'Monte Carlo, bootstrap, covariance, SVD', 'Независимая серия с оценкой неопределённости', 'growth.html#D_STATS', ('После G4', 'After G4'), ('Расширяет доказательность экспериментов', 'Extends experimental evidence'), 'Statistics and identification'),
        extra('D-KIN', 'Углублённая кинематика', 10, 'Workspace, стресс-тесты IK и вырожденные конфигурации сверх M08-G/H/I', 'Углублённые IK-границы на обеих реализациях', 'growth.html#D_KIN', ('После G4', 'After G4'), ('Альтернативная проверка уже работающей кинематики', 'Independent check of working kinematics'), 'Deeper kinematics'),
        extra('D-DYN', 'Вывод многозвенной динамики', 40, 'Newton–Euler/Lagrange, M/h/g, energy', 'Модель 2R против библиотечного эталона', 'growth.html#D_DYN', ('После G4', 'After G4'), ('Углубляет теорию динамики', 'Deepens dynamics theory'), 'Deriving multibody dynamics'),
        extra('D-FORCE', 'Force/impedance control и QP', 70, 'Wrench, impedance, friction cones, QP fallback', 'Контактный сценарий с соблюдением ограничений', 'growth.html#D_FORCE', ('После G4', 'After G4'), ('Полезно для следующей версии, но не для базовой приёмки', 'Useful for the next version, not required for baseline acceptance'), 'Force/impedance control and QP'),
        extra('D-MPC', 'MPC и ограничения', 20, 'Cost, constraints, timeout, safe fallback', 'Воспроизводимый ограниченный MPC', 'growth.html#D_MPC', ('После D-FORCE', 'After D-FORCE'), ('Следует за формулировкой contact-force QP', 'Follows the contact-force QP formulation'), 'MPC and constraints'),
        extra('ADV-VISION', 'Advanced vision', 12, 'Calibration, depth/3D, uncertainty, geometry', 'Калибровка и 3D-метрики', 'growth.html#G-ADV-VISION', ('После G4', 'After G4'), ('Расширяет классический vision baseline манипулятора', 'Extends the arm’s classical vision baseline'), 'Advanced vision'),
        extra('CONTACT-ML', 'Contact ML', 30, 'Contact features, episode split, reject/unknown', 'Независимая contact-классификация', 'growth.html#G-CONTACT-ML', ('После ADV-VISION', 'After ADV-VISION'), ('Обучаемый контакт — отдельный риск', 'Learned contact is a separate risk'), 'Contact ML'),
        extra('IL', 'Imitation learning: BC, DAgger, ACT', 45, 'Demonstrations, BC, DAgger, ACT, interventions', 'Сравнение baseline/BC/ACT на новых эпизодах', 'growth.html#D_IL', ('После CONTACT-ML', 'After CONTACT-ML'), ('Не требуется для единственного core ML-эксперимента', 'Not required for the single bounded core ML experiment'), 'Imitation learning: BC, DAgger and ACT'),
        extra('SLAM', 'SLAM и локализация', 35, 'TF, odometry, loop closure, map quality, drift', 'Карта и измеренный drift', 'growth.html#G-SLAM', ('После IL', 'After IL'), ('Нужно для автономной мобильной версии, не для базовой походки', 'Needed for an autonomous mobile version, not baseline gait'), 'SLAM and localization'),
        extra('NAV2', 'Nav2 и автономная навигация', 25, 'Costmaps, planners, controllers, recovery', 'Воспроизводимый маршрут и recovery', 'growth.html#G-NAVIGATION', ('После SLAM', 'After SLAM'), ('Зависит от локализации и карты', 'Depends on localization and mapping'), 'Nav2 and autonomous navigation'),
        extra('RL', 'PPO/RL и перенос', 30, 'MDP, reward, seeds, OOD, safety shield', 'Learning curves, OOD PASS and safe stop', 'https://spinningup.openai.com/en/latest/', ('После NAV2', 'After NAV2'), ('Исследовательская ветка после классического baseline', 'Research branch after a classical baseline'), 'PPO/RL and transfer'),
        extra('RUST', 'Rust и сравнение реализаций', 20, 'Ownership and implementation comparison', 'Один небольшой benchmark', 'growth.html#G-MULTILANGUAGE', ('После G4', 'After G4'), ('Полезно для общего engineering-профиля, не для роботов напрямую', 'Useful for general engineering breadth, not a robot prerequisite'), 'Rust and implementation comparisons'),
        extra('SPECTRUM', 'Расширенный спектральный анализ', 10, 'Windowing, PSD, Welch, notch', 'Полная частотная лаборатория', 'growth.html#D-H04-SPECTRUM', ('После G4', 'After G4'), ('Детализация уже пройденного M04', 'Detail for the already-covered M04'), 'Extended spectrum analysis'),
        extra('FEA', 'FEA и сходимость сетки', 15, 'Beam FEA, boundary cases, three meshes', 'Три сетки и границы FDM-модели', 'growth.html#D-H05-FEA', ('После G4', 'After G4'), ('Углубление механической верификации', 'Deeper mechanical verification'), 'FEA and mesh convergence'),
    ]

    core_rows = []
    integrated = []
    core_finish = None
    project_extra_minutes = 0
    for item in schedule['items']:
        if item.get('track') in {'capacity', 'reserve'}:
            continue
        start_day, end_day = allocate(round(item['hours'] * 60))
        first_task = item.get('tasks', [{}])[0]
        visual_track = item.get('track') if item.get('track') in {'core', 'hexapod', 'arm', 'tail', 'gate'} else 'core'
        core_row = dict(kind='core', visual_track=visual_track, phase=pair('Основной маршрут', 'Core path'), code=item['id'],
                        title=item['title'], minutes=round(item['hours'] * 60),
                        study=first_task.get('title', pair('Задания этапа', 'Stage tasks')),
                        outcome=first_task.get('result', pair('PASS этапа и сохранённые доказательства', 'Stage PASS and retained evidence')),
                        href=f'curriculum.html#{item["id"]}', start=start_day, end=end_day,
                        reason=pair('Обязательный этап устройств ядра', 'Required stage for the core devices'))
        integrated.append(core_row)
        if item['id'] == 'G4':
            core_finish = end_day
        for block in enabling.get(item['id'], []):
            block['start'], block['end'] = allocate(block['minutes'])
            block['kind'] = 'enabling'
            block['visual_track'] = 'enabling'
            block['phase'] = block['placement']
            integrated.append(block)
            project_extra_minutes += block['minutes']

    out = ['<section class="roadmap roadmap-foundation" id="foundation-timeline" aria-labelledby="foundation-timeline-title" hidden>',
           '<div class="roadmap-heading"><div><h2 id="foundation-timeline-title">'+bi('Основной маршрут + полезное расширение · 40 ч/неделю','Core route + project-enabling extension · 40 h/week')+'</h2></div><a class="roadmap-method" href="growth.html">'+bi('Все направления Further development ↗','All Further development tracks ↗')+'</a></div>',
           '<p>'+bi('Вторая вкладка — последовательный сценарный план поверх ядра. Ядро (редакция 4.9) уже содержит минимумы SLAM/Nav2 (M15), EKF/LQR/MPC/QP (M20) и IL/RL (M21); вкладка показывает углубление этих тем и остальные специализированные ветки после G4, а также проектно-полезные вставки до G4. Часы веток — чистые дополнительные оценки углубления: пересечения с ядерными минимумами M15/M20/M21 и DL-блоком M14 уже вычтены из цифр веток.',
        'This second tab is a sequential scenario plan layered over the core. The core (revision 4.9) already contains minimum SLAM/Nav2 (M15), EKF/LQR/MPC/QP (M20) and IL/RL (M21); this tab shows deepening of those topics and the remaining specialist branches after G4, plus project-enabling insertions before G4. Branch hours are net additional deepening estimates: overlaps with the M15/M20/M21 core minimums and the M14 DL block are already deducted from branch figures.')+'</p>']

    # Add the post-G4 branch and a single explicit contingency reserve.
    added_nominal = project_extra_minutes + sum(block['minutes'] for block in post)
    for block in post:
        block['start'], block['end'] = allocate(block['minutes'])
        block['kind'] = 'post'
        block['visual_track'] = 'post'
        block['phase'] = block['placement']
        integrated.append(block)
    reserve_minutes = round(added_nominal * 0.15)
    reserve_start, reserve_end = allocate(reserve_minutes)
    full_minutes = sum(row['minutes'] for row in integrated) + reserve_minutes
    integrated.append(dict(kind='reserve', visual_track='reserve', phase=pair('Резерв', 'Contingency'), code='BUF',
                           title=pair('Резерв на отладку и интеграцию', 'Debug and integration reserve'),
                           minutes=reserve_minutes, study=pair('Повторные измерения, rework, интеграция и перенос между платами', 'Repeat measurements, rework, integration and cross-board transfer'),
                           outcome=pair('Фактический журнал отклонений и закрытый release checklist', 'Deviation log and closed release checklist'),
                           href='method.html', placement=pair('После всех выбранных тем', 'After all selected topics'),
                           reason=pair('15% только на добавленные темы', '15% on added topics only'), start=reserve_start, end=reserve_end))
    full_finish = reserve_end

    # The second tab uses the same calendar-scaled visual language as the
    # homepage timeline.  Unlike the first tab, its bars are grouped by role
    # so the dependency order remains visible in the table below.
    chart_start = date.fromisoformat(schedule['start'])
    chart_days = (full_finish - chart_start).days + 1
    available_months = {(month['year'], month['month']): month for month in schedule['months']}

    def chart_position(day):
        return (day - chart_start).days / chart_days * 100

    def foundation_stage_id(code):
        return 'foundation-stage-' + re.sub(r'[^a-zA-Z0-9_-]+', '-', code).strip('-').lower()

    def foundation_title(row, lang):
        return f'{row["code"]} · {row["title"][lang]} · {row["start"]:%d.%m.%Y} — {row["end"]:%d.%m.%Y}'

    month_labels = 'Янв Фев Мар Апр Май Июн Июл Авг Сен Окт Ноя Дек'.split()
    month_labels_en = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
    month_cells, grid = [], []
    month_cursor = chart_start.replace(day=1)
    while month_cursor <= full_finish:
        next_month = (month_cursor.replace(day=28) + timedelta(days=4)).replace(day=1)
        left = chart_position(max(month_cursor, chart_start))
        width = (min(next_month, full_finish + timedelta(days=1)) - max(month_cursor, chart_start)).days / chart_days * 100
        styles = f'left:{left:.5f}%;width:{width:.5f}%'
        year = f'<small>{month_cursor.year}</small>' if month_cursor == chart_start or month_cursor.month == 1 else ''
        month = available_months.get((month_cursor.year, month_cursor.month))
        label = bi(month_labels[month_cursor.month - 1], month_labels_en[month_cursor.month - 1])
        if month:
            month_cells.append(f'<a class="roadmap-month" href="{month["page"]}" style="{styles}">{year}{label}</a>')
        else:
            month_cells.append(f'<span class="roadmap-month" style="{styles}">{year}{label}</span>')
        grid.append(f'<i class="roadmap-gridline" style="left:{left:.5f}%" aria-hidden="true"></i>')
        month_cursor = next_month

    track_labels = [
        ('core', 'Общая инженерная база', 'Core engineering base', 'core'),
        ('hexapod', 'Гексапод', 'Hexapod', 'core'),
        ('arm', 'Манипулятор', 'Robotic arm', 'core'),
        ('tail', 'Хвост', 'Tail', 'core'),
        ('gate', 'Приёмки и выпуск', 'Acceptance and release', 'core'),
        ('enabling', 'Проектно-полезное расширение', 'Project-enabling extension', 'enabling'),
        ('post', 'Специализация после G4', 'Specialist work after G4', 'post'),
        ('reserve', 'Резерв', 'Contingency reserve', 'reserve'),
    ]
    controls = ['<div class="roadmap-controls foundation-controls" data-foundation-controls hidden>',
                '<div class="roadmap-filters" role="group" aria-labelledby="foundation-filter-label">',
                '<span id="foundation-filter-label" class="visually-hidden">' + bi('Фильтр треков', 'Filter tracks') + '</span>']
    filter_tracks = [('core', 'Ядро программы', 'Programme core'),
                     ('enabling', 'Проектно-полезное расширение', 'Project-enabling extension'),
                     ('post', 'Специализация после G4', 'Specialist work after G4'),
                     ('reserve', 'Резерв', 'Contingency reserve')]
    for key, ru, en in [('all', 'Все треки', 'All tracks'), *filter_tracks]:
        controls.append(f'<button type="button" class="roadmap-{key}" data-foundation-filter="{key}" '
                        f'aria-pressed="{str(key == "all").lower()}">{bi(ru, en)}</button>')
    controls.append('</div><label class="roadmap-picker" lang="ru">Перейти к этапу'
                    '<select data-foundation-picker aria-controls="foundation-schedule-table">')
    controls.append('<option value="">Выберите этап</option>')
    for row in integrated:
        controls.append(f'<option value="{foundation_stage_id(row["code"])}" data-foundation-track="{row["kind"]}">'
                        f'{html.escape(row["code"])} · {html.escape(row["title"]["ru"])}</option>')
    controls.append('</select></label><label class="roadmap-picker" lang="en">Jump to a stage'
                    '<select data-foundation-picker aria-controls="foundation-schedule-table">')
    controls.append('<option value="">Choose a stage</option>')
    for row in integrated:
        controls.append(f'<option value="{foundation_stage_id(row["code"])}" data-foundation-track="{row["kind"]}">'
                        f'{html.escape(row["code"])} · {html.escape(row["title"]["en"])}</option>')
    controls.append('</select></label></div>')

    chart = ['<div class="roadmap-scroll foundation-chart" tabindex="0" role="region" aria-labelledby="foundation-timeline-title">',
             '<div class="roadmap-chart"><div class="roadmap-axis"><div>' + bi('Трек / календарь', 'Track / calendar')
             + '</div><div class="roadmap-months">' + ''.join(month_cells) + '</div></div>']
    for key, ru, en, family in track_labels:
        members = [row for row in integrated if row['visual_track'] == key]
        minutes = sum(row['minutes'] for row in members)
        chart.append(f'<div class="roadmap-row roadmap-{key}" data-foundation-track-row="{key}" data-foundation-family="{family}"><div class="roadmap-label"><span>'
                     + bi(ru, en) + '</span><small>' + fmt_hours(minutes) + '</small></div><div class="roadmap-lane">'
                     + ''.join(grid))
        for row in members:
            left = chart_position(row['start'])
            right = chart_position(row['end'] + timedelta(days=1))
            width = max(right - left, 0.35)
            title_ru = html.escape(foundation_title(row, 'ru'))
            title_en = html.escape(foundation_title(row, 'en'))
            stage_key = foundation_stage_id(row['code'])
            visible = row['code'] if width >= 4 else ''
            for lang, title in [('ru', title_ru), ('en', title_en)]:
                chart.append(f'<a lang="{lang}" class="roadmap-bar foundation-bar" href="#{stage_key}" '
                             f'style="left:{left:.5f}%;width:{width:.5f}%" data-foundation-stage="{stage_key}" '
                             f'title="{title}" aria-label="{title}">{visible}</a>')
        chart.append('</div></div>')
    chart += ['</div></div>', '<p class="roadmap-caption">' + bi(
        'Календарный масштаб: серые полосы — ядро, зелёные — вставки, синие — специализация после G4, золотая — резерв. Нажмите полосу или выберите этап.',
        'Calendar scale: grey is the core, green is project-enabling work, blue is specialist work after G4, and gold is reserve. Click a bar or choose a stage.') + '</p>']

    def row_html(row):
        period = f'{row["start"]:%d.%m.%Y}–{row["end"]:%d.%m.%Y}'
        return ('<tr id="'+foundation_stage_id(row['code'])+'" data-foundation-stage-row="'+foundation_stage_id(row['code'])+'" class="foundation-'+row['kind']+'"><td>'+period+'</td><td>'+bi(row['phase'])+'</td><td><strong>'+row['code']+'</strong></td>'
                '<td>'+bi(row['title'])+'</td><td class="num">'+fmt_hours(row['minutes'])+'</td><td>'+bi(row['study'])+'</td><td>'+bi(row['outcome'])+'</td>'
                '<td><a href="'+row['href']+'">'+bi('Открыть','Open')+'</a></td></tr>')

    out += ['<div class="roadmap-stats"><div><span class="roadmap-stat-label">'+bi('Старт','Start')+'</span> <strong>'+date.fromisoformat(schedule['start']).strftime('%d.%m.%Y')+'</strong></div>',
            '<div><span class="roadmap-stat-label">'+bi('G4 с полезным расширением','G4 with enabling extension')+'</span> <strong>'+core_finish.strftime('%d.%m.%Y')+'</strong></div>',
            '<div><span class="roadmap-stat-label">'+bi('Полный выбранный маршрут','Full selected route')+'</span> <strong>'+full_finish.strftime('%d.%m.%Y')+'</strong></div>',
            '<div><span class="roadmap-stat-label">'+bi('Всего с расширением','Total with extension')+'</span> <strong>'+fmt_hours(full_minutes)+'</strong></div>',
            '<div><span class="roadmap-stat-label">'+bi('Добавлено + резерв','Added + reserve')+'</span> <strong>'+fmt_hours(added_nominal)+' + '+fmt_hours(reserve_minutes)+'</strong></div></div>',
            ''.join(controls), ''.join(chart),
            '<div class="table-wrap foundation-schedule"><table id="foundation-schedule-table"><caption>'+bi('Сводная таблица: ядро и Further development в правильном порядке','Summary table: core and Further development in dependency order')+'</caption><thead><tr>'
            '<th>'+bi('Период','Period')+'</th><th>'+bi('Роль','Role')+'</th><th>'+bi('Код','Code')+'</th><th>'+bi('Блок','Block')+'</th><th>'+bi('Часы','Hours')+'</th><th>'+bi('Что изучать','Study')+'</th><th>'+bi('Результат / PASS','Outcome / PASS')+'</th><th>'+bi('Материал','Material')+'</th></tr></thead><tbody>']
    post_divider_added = False
    for row in integrated:
        if row['kind'] == 'post' and not post_divider_added:
            out.append('<tr class="foundation-divider"><th colspan="8">'+bi('Специализированное развитие после G4','Specialist development after G4')+'</th></tr>')
            post_divider_added = True
        out.append(row_html(row))
    out.append('</tbody></table></div>')
    out += ['<div class="foundation-details"><details open><summary>'+bi('Как читать перестроенный порядок','How to read the rebuilt order')+'</summary><p>'+bi('Встроенная ветка до G4 (чистые дополнительные часы сверх ядра) — RTOS/два MCU (105 ч), идентификация (15 ч), ROS performance (20 ч), частотная настройка (20 ч), digital-twin validation (15 ч), KF/EKF/LQR и контактное оценивание (40 ч), безопасность/HRI (25 ч) и evidence (15 ч). Это 255 ч проектно-полезного расширения.','The pre-G4 enabling branch (net additional hours beyond the core) is RTOS/two MCUs (105 h), identification (15 h), ROS performance (20 h), frequency tuning (20 h), digital-twin validation (15 h), KF/EKF/LQR and contact-aided estimation (40 h), security/HRI (25 h), and evidence (15 h). That is 255 h of project-enabling extension.')+'</p><p>'+bi('Как углубление сверх ядерных минимумов M15/M20/M21 после G4 остаются специализированные темы: численные методы, статистика, кинематика, динамика, полные force/QP/MPC, advanced vision, contact ML, imitation learning, SLAM/Nav2, RL, Rust, spectrum и FEA. На все добавленные темы заложен сценарный резерв 15%: '+fmt_hours(reserve_minutes)+'.','As deepening beyond the M15/M20/M21 core minimums, the specialist topics after G4 remain: numerical methods, statistics, kinematics, dynamics, full force/QP/MPC, advanced vision, contact ML, imitation learning, SLAM/Nav2, RL, Rust, spectrum and FEA. A scenario reserve of 15% is applied to all added topics (elective branches only; the core contingency is the separate CAP buffer through the deadline and the two reserves are not summed): '+fmt_hours(reserve_minutes)+'.')+'</p><p>'+bi('Расчёт: 40 ч/неделю = 400 мин в день с понедельника по субботу; воскресенья, отпуска и праздники из календаря в этом сценарии тоже пропускаются. Первая вкладка — утверждённое ядро; эта вкладка показывает сценарный маршрут сверх него, поэтому её G4 наступает позже базовой даты ядра.','Calculation: 40 h/week = 400 minutes per day Monday–Saturday; Sundays, vacations and holidays from the calendar are skipped in this scenario too. The first tab is the approved core; this tab shows a scenario route layered on top of it, so its G4 lands later than the core G4 date.')+'</p></details><details><summary>'+bi('Почему остальные темы после G4','Why the remaining topics stay after G4')+'</summary><p>'+bi('Они полезны для следующей версии роботов и для углублённого Robotics & AI профиля, но не являются зависимостями базовой приёмки: force/QP меняет постановку контакта, SLAM/Nav2 добавляет автономную мобильность, IL/RL добавляют исследовательский риск, а advanced vision/contact ML расширяют один bounded ML-проект.','They are valuable for the next robot versions and a deeper Robotics & AI profile, but are not dependencies of baseline acceptance: force/QP changes the contact formulation, SLAM/Nav2 adds autonomous mobility, IL/RL add research risk, and advanced vision/contact ML expand one bounded ML project.')+'</p></details></div><p class="roadmap-caption">'+bi('Порядок: core → встроенная проектная ветка → G4 → специализированное Further development → 15% резерв.','Order: core → project-enabling insertions → G4 → specialist Further development → 15% reserve.')+'</p></section>']
    return ''.join(out)


def render_foundation_infographic(bi, schedule):
    """Backward-compatible alias for the rebuilt second mode.

    Kept temporarily for callers importing the old helper; homepage rendering
    uses :func:`render_foundation_infographic_v2` directly.
    """
    return render_foundation_infographic_v2(bi, schedule)
    start = date(2027, 1, 4)
    finish = date(2028, 11, 30)
    blocks = [
        ('core', '2027–03/2028', date(2027,1,4), date(2028,3,31), 'Ядро · 2 592 ч', 'Core · 2,592 h'),
        ('embedded', '03–07.04', date(2028,4,3), date(2028,4,7), 'D_NUM · 30 ч', 'D_NUM · 30 h'),
        ('embedded', '08–14.04', date(2028,4,8), date(2028,4,14), 'D_STATS · 40 ч', 'D_STATS · 40 h'),
        ('embedded', '15–18.04', date(2028,4,15), date(2028,4,18), 'D_KIN · 25 ч', 'D_KIN · 25 h'),
        ('embedded', '19–25.04', date(2028,4,19), date(2028,4,25), 'D_DYN · 40 ч', 'D_DYN · 40 h'),
        ('embedded', '26–30.04', date(2028,4,26), date(2028,4,30), 'D_FREQ · 30 ч', 'D_FREQ · 30 h'),
        ('embedded', '01–14.05', date(2028,5,1), date(2028,5,14), 'D_STATE · 80 ч', 'D_STATE · 80 h'),
        ('embedded', '15–18.05', date(2028,5,15), date(2028,5,18), 'D_MPC · 25 ч', 'D_MPC · 25 h'),
        ('embedded', '19–25.05', date(2028,5,19), date(2028,5,25), 'ROS/Sim · 55 ч', 'ROS/Sim · 55 h'),
        ('embedded', '26–31.05', date(2028,5,26), date(2028,5,31), 'Safety · 55 ч', 'Safety · 55 h'),
        ('control', '01–06.06', date(2028,6,1), date(2028,6,6), 'RTOS-1 · 25 ч', 'RTOS-1 · 25 h'),
        ('control', '07–13.06', date(2028,6,7), date(2028,6,13), 'RTOS-2 · 35 ч', 'RTOS-2 · 35 h'),
        ('control', '14–18.06', date(2028,6,14), date(2028,6,18), 'RTOS-3 · 25 ч', 'RTOS-3 · 25 h'),
        ('control', '19–31.07', date(2028,6,19), date(2028,7,31), 'MCU-1/2 · 65 ч', 'MCU-1/2 · 65 h'),
        ('autonomy', '01–14.08', date(2028,8,1), date(2028,8,14), 'FORCE-1 · 40 ч', 'FORCE-1 · 40 h'),
        ('autonomy', '15–28.08', date(2028,8,15), date(2028,8,28), 'FORCE-2 · 40 ч', 'FORCE-2 · 40 h'),
        ('autonomy', '29.08–09.09', date(2028,8,29), date(2028,9,9), 'FORCE-3 · 25 ч', 'FORCE-3 · 25 h'),
        ('vision', '10–18.10', date(2028,10,10), date(2028,10,18), 'VISION-1 · 50 ч', 'VISION-1 · 50 h'),
        ('vision', '19–24.10', date(2028,10,19), date(2028,10,24), 'VISION-2 · 35 ч', 'VISION-2 · 35 h'),
        ('vision', '25–31.10', date(2028,10,25), date(2028,10,31), 'VISION-3 · 65 ч', 'VISION-3 · 65 h'),
        ('systems', '01–17.11', date(2028,11,1), date(2028,11,17), 'SLAM-1 · 80 ч', 'SLAM-1 · 80 h'),
        ('systems', '18–20.11', date(2028,11,18), date(2028,11,20), 'SLAM-2 · 50 ч', 'SLAM-2 · 50 h'),
        ('rl', '21–30.11', date(2028,11,21), date(2028,11,30), 'RL · 60 ч + резерв', 'RL · 60 h + buffer'),
    ]
    total_days = (finish-start).days+1
    def pos(day): return (day-start).days/total_days*100
    months=[]; m=start.replace(day=1)
    while m<=finish:
        n=(m.replace(day=28)+__import__('datetime').timedelta(days=4)).replace(day=1)
        months.append((m,pos(max(m,start)),(min(n,finish+__import__('datetime').timedelta(days=1))-max(m,start)).days/total_days*100)); m=n
    out=['<section class="roadmap roadmap-foundation" id="foundation-timeline" aria-labelledby="foundation-timeline-title" hidden>',
         '<div class="roadmap-heading"><div><h2 id="foundation-timeline-title">'+bi('Основной маршрут + последовательный фундамент · до 30.11.2028','Core path + sequential foundation · through 30 November 2028')+'</h2></div><a class="roadmap-method" href="growth.html">'+bi('Further development ↗','Further development ↗')+'</a></div>',
         '<p>'+bi('Сводная последовательная таблица: сначала все этапы основного маршрута, затем расширение после G4.','Unified sequential table: all core stages first, then the extension after G4.')+'</p>',
         '<div class="roadmap-stats"><div><span class="roadmap-stat-label">'+bi('Старт','Start')+'</span> <strong>04.01.2027</strong></div><div><span class="roadmap-stat-label">'+bi('Целевой финиш','Target finish')+'</span> <strong>30.11.2028</strong></div><div><span class="roadmap-stat-label">'+bi('Новые темы + резерв','New topics + buffer')+'</span> <strong>≈1 196 ч</strong></div></div>']
    rows = [
        ('04/2028', 'D_NUM', 'Численные методы', '30', 'Эйлер, semi-implicit Euler, RK4; сходимость и энергия', 'Jupyter-сравнение методов', 'growth.html#D_NUM'),
        ('04/2028', 'D_STATS', 'Статистика и идентификация', '40', 'Оценивание, неопределённость, нелинейная модель', 'Независимая серия и отчёт', 'growth.html#D_STATS'),
        ('04/2028', 'D_KIN', 'Углублённая кинематика', '25', 'Представления, FK/IK, сингулярности и пределы', 'Две согласованные реализации', 'growth.html#D_KIN'),
        ('04/2028', 'D_DYN', 'Динамика многозвенной системы', '40', 'Вывод 2R, силы, энергия, сверка с библиотекой', 'Модель и контрольный набор', 'growth.html#D_DYN'),
        ('04/2028', 'D_FREQ', 'Частотный анализ', '30', 'Bode, задержки, resonance, настройка регулятора', 'Измеренная частотная модель', 'growth.html#D_FREQ'),
        ('04–05/2028', 'D_STATE', 'KF/EKF и state estimation', '80', 'Модели шума, KF/EKF, LQR, контактное оценивание', 'Сравнение фильтров и closed-loop', 'growth.html#D_STATE'),
        ('05/2028', 'D_MPC', 'MPC', '25', 'Ограничения, стоимость, время расчёта, fallback', 'Один воспроизводимый MPC', 'growth.html#D_MPC'),
        ('05/2028', 'ROS/Sim', 'ROS performance и fidelity симуляции', '55', 'QoS, latency, TF, sensor timing, валидация цифрового двойника', 'Профиль задержек и sim-vs-log отчёт', 'growth.html#G-ROS-PERFORMANCE'),
        ('05/2028', 'Safety', 'Безопасность и инженерные доказательства', '55', 'Threat model, FMEA, acceptance evidence, release traceability', 'Safety/evidence пакет', 'growth.html#G-SECURITY-HRI'),
        ('06/2028', 'RTOS-1', 'Embedded C++ и владение ресурсами', '25', 'RAII, linker/map, аллокации, тестируемость', 'Прошивка с unit-тестами', 'https://www.freertos.org/Documentation/02-Kernel/01-About-the-FreeRTOS-kernel'),
        ('06/2028', 'RTOS-2', 'RTOS primitives', '35', 'Tasks, queues, priorities, timers, watchdog', 'Измеренные latency/jitter', 'https://www.freertos.org/Documentation/02-Kernel/04-RTOS-design/01-Tasks-and-co-routines'),
        ('06/2028', 'RTOS-3', 'Interrupts и DMA', '25', 'ISR, DMA, ring buffers, race conditions', 'Fault-injection протокол', 'https://docs.zephyrproject.org/latest/kernel/services/threads/index.html'),
        ('07/2028', 'MCU-1/2', 'Два MCU и JTAG/SWD', '65', 'Два семейства MCU, boot/recovery, profiling, debug', 'Одинаковый тест-протокол на двух платах', 'https://docs.platformio.org/en/latest/plus/debugging.html'),
        ('08/2028', 'FORCE-1', 'Force/impedance control', '40', 'Jacobian-transpose, wrench, impedance/admittance', 'Симуляция контактного сценария', 'https://modernrobotics.northwestern.edu/nu-gm-book-resource/11-5-force-control/'),
        ('08/2028', 'FORCE-2', 'QP и ограничения', '40', 'Friction cones, constraints, timeout, safe fallback', 'QP баланс сил и моментов', 'growth.html#D_FORCE'),
        ('09/2028', 'FORCE-3', 'MPC-интеграция', '25', 'MPC поверх модели, лимиты и сравнение с baseline', 'Время расчёта и ошибка', 'growth.html#D_MPC'),
        ('10/2028', 'VISION-1', 'Advanced vision', '50', 'Калибровка, depth/3D, uncertainty, geometry', 'Калибровка и 3D-метрики', 'https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html'),
        ('10/2028', 'VISION-2', 'Contact ML', '35', 'Контактные признаки, episode split, baseline/reject', 'Независимая contact-классификация', 'growth.html#G-CONTACT-ML'),
        ('10/2028', 'VISION-3', 'Imitation learning', '65', 'BC, DAgger, ACT, unseen episodes, interventions', 'Сравнение baseline/BC/ACT', 'growth.html#D_IL'),
        ('11/2028', 'SLAM-1', 'SLAM и локализация', '80', 'TF, odometry, loop closure, map quality, drift', 'Карта и измеренный drift', 'growth.html#G-SLAM'),
        ('11/2028', 'SLAM-2', 'Nav2', '50', 'Costmaps, planners, controllers, recovery behaviors', 'Воспроизводимый маршрут', 'https://docs.nav2.org/'),
        ('21–30.11/2028', 'RL', 'PPO и перенос', '60', 'MDP, reward, seeds, OOD, safety shield, sim-to-real', 'Learning curves и OOD PASS', 'https://spinningup.openai.com/en/latest/'),
        ('весь период', 'BUF', 'Резерв на отладку', '156', '15% от 1 040 ч новых тем; повторные измерения и интеграция', 'Фактический журнал отклонений', 'growth.html'),
    ]
    out.append('<div class="table-wrap foundation-schedule"><table><caption>'+bi('Единое расписание: основное ядро + расширение','Unified schedule: core path + extension')+'</caption><thead><tr><th>'+bi('Период','Period')+'</th><th>'+bi('Код','Code')+'</th><th>'+bi('Блок','Block')+'</th><th>'+bi('Часы','Hours')+'</th><th>'+bi('Что изучать','Study')+'</th><th>'+bi('Результат / PASS','Outcome / PASS')+'</th><th>'+bi('Материал','Material')+'</th></tr></thead><tbody>')
    for item in schedule['items']:
        if item.get('track') in {'capacity', 'reserve'}:
            continue
        period = f'{date.fromisoformat(item["start"]):%d.%m.%Y}–{date.fromisoformat(item["end"]):%d.%m.%Y}'
        first_task = item.get('tasks', [{}])[0]
        study = first_task.get('title', {'ru': 'Задания этапа', 'en': 'Stage tasks'})
        outcome = first_task.get('result', {'ru': 'Закрыть критерии этапа и сохранить доказательства', 'en': 'Close stage criteria and retain evidence'})
        out.append('<tr><td>'+period+'</td><td><strong>'+item['id']+'</strong></td><td>'+bi(item['title'])+'</td><td class="num">'+str(item['hours'])+'</td><td>'+bi(study)+'</td><td>'+bi(outcome)+'</td><td><a href="curriculum.html#'+item['id']+'">'+bi('Открыть','Open')+'</a></td></tr>')
    out.append('<tr class="foundation-divider"><th colspan="7">'+bi('Расширение после G4','Extension after G4')+'</th></tr>')
    for period,code,title,hours,study,outcome,href in rows:
        out.append('<tr><td>'+period+'</td><td><strong>'+code+'</strong></td><td>'+bi(title,title)+'</td><td class="num">'+hours+'</td><td>'+bi(study,study)+'</td><td>'+bi(outcome,outcome)+'</td><td><a href="'+href+'">'+bi('Открыть','Open')+'</a></td></tr>')
    out.append('</tbody></table></div>')
    out += ['<div class="foundation-details"><details open><summary>'+bi('1. База моделей и управления · 445 ч','1. Model and control foundations · 445 h')+'</summary><p>'+bi('D_NUM 30–55 ч, D_STATS 40–70 ч, D_KIN 25–45 ч, D_DYN 40–70 ч, D_FREQ 30–55 ч, D_STATE 80–135 ч, D_MPC 25–45 ч, D-H04/D-H05/D-H07 45 ч, ROS performance/simulation/security/evidence 130–245 ч.','D_NUM 30–55 h, D_STATS 40–70 h, D_KIN 25–45 h, D_DYN 40–70 h, D_FREQ 30–55 h, D_STATE 80–135 h, D_MPC 25–45 h, D-H04/D-H05/D-H07 45 h, plus ROS performance/simulation/security/evidence 130–245 h.')+'</p><p>'+bi('Учить: численные методы → идентификация → state-space/KF/EKF → LQR/MPC. Практика: два Jupyter-блокнота, одна модель привода, один сравнительный closed-loop отчёт. PASS: независимые данные, графики ошибок и воспроизводимый запуск.','Study: numerical methods → identification → state-space/KF/EKF → LQR/MPC. Practice: two notebooks, one actuator model and one comparative closed-loop report. PASS: independent data, error plots and a reproducible run.')+'</p></details><details><summary>'+bi('2. Embedded C++/RTOS и несколько MCU · 150 ч + 23 ч резерв','2. Embedded C++/RTOS and multiple MCUs · 150 h + 23 h buffer')+'</summary><p>'+bi('RAII и владение ресурсами, шаблоны без скрытых аллокаций, linker/map, interrupts, DMA, timers, queues, priorities, watchdog, race conditions, JTAG/SWD и fault injection на двух MCU.','RAII and ownership, templates without hidden allocations, linker/map files, interrupts, DMA, timers, queues, priorities, watchdogs, race conditions, JTAG/SWD and fault injection on two MCUs.')+'</p><p>'+bi('Учить по FreeRTOS и документации выбранных MCU; сделать одинаковый test protocol для двух плат, измерить latency/jitter/CPU/RAM и оформить recovery после сбоя. PASS: лог, тесты, профилирование и повторяемая прошивка.','Use FreeRTOS and the selected MCU documentation; apply one test protocol to two boards, measure latency/jitter/CPU/RAM and document fault recovery. PASS: logs, tests, profiling and a reproducible firmware build.')+'</p></details><details><summary>'+bi('3. Force control, QP и MPC · 105 ч + 16 ч резерв','3. Force control, QP and MPC · 105 h + 16 h buffer')+'</summary><p>'+bi('Статика и Jacobian-transpose, impedance/admittance, wrench feedback, friction/contact constraints, QP objective/constraints, timeout и fallback, затем одномерный MPC с лимитами.','Statics and Jacobian-transpose, impedance/admittance, wrench feedback, friction/contact constraints, QP objectives/constraints, timeout and fallback, then bounded 1-D MPC.')+'</p><p>'+bi('Сначала симуляция; затем один стендовый контактный сценарий без обещания промышленной force-сертификации. PASS: баланс сил/моментов, соблюдение ограничений, безопасный fallback и измеренная ошибка.','Start in simulation, then one bench contact scenario without claiming industrial force certification. PASS: force/moment balance, constraint compliance, safe fallback and measured error.')+'</p></details><details><summary>'+bi('4. Advanced vision, contact ML и imitation learning · 150 ч + 23 ч резерв','4. Advanced vision, contact ML and imitation learning · 150 h + 23 h buffer')+'</summary><p>'+bi('Калибровка камеры, depth/3D geometry, uncertainty, dataset split по эпизодам, контактные признаки, baseline, BC, DAgger и ACT.','Camera calibration, depth/3D geometry, uncertainty, episode-level dataset splits, contact features, baseline, BC, DAgger and ACT.')+'</p><p>'+bi('Учить OpenCV calibration и материалы ACT; собрать независимый train/validation/test, сравнить baseline/BC/ACT и добавить reject/unknown. Физический перенос считать отдельным риском. PASS: новые эпизоды, success/attempt, вмешательства, latency и отказоустойчивость.','Study OpenCV calibration and ACT materials; build independent train/validation/test splits, compare baseline/BC/ACT and add reject/unknown. Treat physical transfer as a separate risk. PASS: unseen episodes, success/attempt, interventions, latency and failure handling.')+'</p></details><details><summary>'+bi('5. SLAM и Nav2 · 130 ч + 20 ч резерв','5. SLAM and Nav2 · 130 h + 20 h buffer')+'</summary><p>'+bi('Frames/TF, lidar/vision odometry, map quality, loop closure, localization, costmaps, planners, recovery behaviors и измерение drift/goal error.','Frames/TF, lidar/vision odometry, map quality, loop closure, localization, costmaps, planners, recovery behaviors and drift/goal-error measurement.')+'</p><p>'+bi('Проходить документацию Nav2 на одной симуляционной карте, затем сравнить два planner/controller и один recovery сценарий. PASS: сохранённая карта, воспроизводимый маршрут, измеренные drift, clearance и время.','Use Nav2 documentation on one simulated map, then compare two planner/controller choices and one recovery scenario. PASS: saved map, reproducible route, measured drift, clearance and time.')+'</p></details><details><summary>'+bi('6. PPO/RL и перенос · 60 ч + 9 ч резерв','6. PPO/RL and transfer · 60 h + 9 h buffer')+'</summary><p>'+bi('Ограниченная среда, observation/action design, reward, PPO, seed management, evaluation вне обучающего распределения и safety shield.','Bounded environment, observation/action design, reward, PPO, seed management, out-of-distribution evaluation and a safety shield.')+'</p><p>'+bi('Начать со Spinning Up/Hugging Face, ограничить пространство действий и сравнить RL с классическим baseline. PASS: фиксированные seeds, learning curves, OOD-тест и безопасное прекращение.','Start with Spinning Up/Hugging Face, constrain the action space and compare RL with a classical baseline. PASS: fixed seeds, learning curves, OOD test and safe termination.')+'</p></details></div><p class="roadmap-caption">'+bi('Порядок: база → RTOS/несколько MCU → force control → advanced vision/contact ML/IL → SLAM/Nav2 → RL. Следующие пробелы после этого слоя: EMC/сертификация, DFM/DFA, производство и полноценная промышленная safety case.','Order: foundations → RTOS/multiple MCUs → force control → advanced vision/contact ML/IL → SLAM/Nav2 → RL. Remaining gaps after this layer: EMC/certification, DFM/DFA, manufacturing and a full industrial safety case.')+'</p><p class="small"><a href="https://www.freertos.org/Documentation/02-Kernel/01-About-the-FreeRTOS-kernel">FreeRTOS: kernel</a> · <a href="https://docs.ros.org/en/jazzy/">ROS 2 Jazzy</a> · <a href="https://docs.nav2.org/">Nav2</a> · <a href="https://modernrobotics.northwestern.edu/nu-gm-book-resource/11-5-force-control/">Modern Robotics: force control</a> · <a href="https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html">OpenCV calibration/3D vision</a> · <a href="https://spinningup.openai.com/en/latest/">Spinning Up: RL</a> · <a href="https://huggingface.co/learn/deep-rl-course/unit0/introduction">Hugging Face Deep RL</a></p></section>']
    return ''.join(out)
