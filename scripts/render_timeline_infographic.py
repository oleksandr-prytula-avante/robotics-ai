"""Accessible HTML timeline, derived only from the active schedule."""
import html
import re
from datetime import date, timedelta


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
           '<div class="roadmap-heading"><div><h2 id="timeline-title">' + bi('От базы к трём роботам', 'From foundations to three robots')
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
    chart = render_infographic(schedule, bi, duration)
    foundation = render_foundation_infographic(bi, schedule)
    chart = '<div class="timeline-tabs" role="tablist"><button type="button" class="button" id="timeline-tab-projects" role="tab" aria-selected="true" aria-controls="timeline">'+bi('Три проекта · 03/2028','Three projects · Mar 2028')+'</button><button type="button" class="button secondary" id="timeline-tab-foundation" role="tab" aria-selected="false" aria-controls="foundation-timeline">'+bi('Полная последовательность · 11/2028','Full sequence · Nov 2028')+'</button></div>'+chart+foundation
    source = re.sub(r'<div class="note audit-forecast">.*?</div>', '<div class="note audit-forecast"><p>'+bi('Два режима: три проекта — 31.03.2028; последовательный фундаментальный слой со всеми добавленными темами и резервом 15% — до 30.11.2028. Более глубокие системные темы остаются дальнейшим развитием.', 'Two modes: three projects — 31 March 2028; the sequential foundation layer with all added topics and 15% contingency — through 30 November 2028. Deeper systems topics remain further development.')+'</p></div>', source, count=1, flags=re.S)
    assumptions = ('<!-- timeline-summary --><details class="roadmap-assumptions" id="timeline-summary"><summary>'
                   + bi('Условия календаря и запас времени', 'Calendar assumptions and buffer')
                   + '</summary><div><p>' + policy + '</p></div></details><!-- /timeline-summary -->')
    return re.sub(r'(<section class="hero">.*?</section>)',
                  lambda match: match[0] + chart + assumptions, source, count=1, flags=re.S)


def render_foundation_infographic(bi, schedule):
    """Render the second mode with the same visual timeline grammar as the core chart."""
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
         '<p>'+bi('После основного ядра темы идут строго по порядку. На графике — короткие названия; подробная разбивка находится сразу ниже.','After the core, topics run strictly in sequence. The chart uses short labels; the detailed breakdown is immediately below.')+'</p>',
         '<div class="roadmap-stats"><div><span class="roadmap-stat-label">'+bi('Старт','Start')+'</span> <strong>04.01.2027</strong></div><div><span class="roadmap-stat-label">'+bi('Целевой финиш','Target finish')+'</span> <strong>30.11.2028</strong></div><div><span class="roadmap-stat-label">'+bi('Новые темы + резерв','New topics + buffer')+'</span> <strong>≈1 196 ч</strong></div></div>',
         '<div class="roadmap-scroll" tabindex="0" role="region" aria-labelledby="foundation-timeline-title"><div class="roadmap-chart"><div class="roadmap-axis"><div>'+bi('Направление / период','Track / period')+'</div><div class="roadmap-months">']
    for month,left,width in months: out.append(f'<div class="roadmap-month" style="left:{left:.5f}%;width:{width:.5f}%"><small>{month.year}</small>'+bi('Янв Фев Мар Апр Май Июн Июл Авг Сен Окт Ноя Дек'.split()[month.month-1],'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[month.month-1])+'</div>')
    out.append('</div></div>')
    for key,label,start_d,end_d,ru,en in blocks:
        left=pos(start_d); width=pos(end_d+__import__('datetime').timedelta(days=1))-left
        out.append(f'<div class="roadmap-row roadmap-{key}"><div class="roadmap-label"><span>{bi(ru,en)}</span><small>{label}</small></div><div class="roadmap-lane">'+''.join(f'<i class="roadmap-gridline" style="left:{x[1]:.5f}%"></i>' for x in months)+f'<a class="roadmap-bar" href="growth.html" style="left:{left:.5f}%;width:{width:.5f}%" aria-label="{ru}">{label}</a></div></div>')
    out.append('</div></div>')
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
