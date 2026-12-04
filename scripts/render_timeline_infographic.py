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
    source = re.sub(r'<script>\(function\(\)\{var a=document.getElementById\("timeline-tab-projects"\).*?</script>', '', source, flags=re.S)
    source = re.sub(r'<!-- timeline-summary -->.*?<!-- /timeline-summary -->', '', source, flags=re.S)
    # The old homepage repeated the same calendar assumptions in three places.
    source = source.replace('<div class="note">' + policy + '</div>', '')
    source = source.replace('<p>' + policy + '</p>', '')
    chart = render_infographic(schedule, bi, duration)
    foundation = render_foundation_infographic(bi)
    chart = '<div class="timeline-tabs" role="tablist"><button type="button" class="button" id="timeline-tab-projects" role="tab" aria-selected="true" aria-controls="timeline">'+bi('Три проекта · 03/2028','Three projects · Mar 2028')+'</button><button type="button" class="button secondary" id="timeline-tab-foundation" role="tab" aria-selected="false" aria-controls="foundation-timeline">'+bi('Фундаментальный слой · 06/2028','Foundation layer · Jun 2028')+'</button></div>'+chart+foundation+'<script>(function(){var a=document.getElementById("timeline-tab-projects"),b=document.getElementById("timeline-tab-foundation"),p=document.getElementById("timeline"),f=document.getElementById("foundation-timeline");function s(x){var q=x==="p";p.hidden=!q;f.hidden=q;a.setAttribute("aria-selected",q);b.setAttribute("aria-selected",!q);a.classList.toggle("secondary",!q);b.classList.toggle("secondary",q)}if(a&&b){a.onclick=function(){s("p")};b.onclick=function(){s("f")}}})();</script>'
    source = re.sub(r'<div class="note audit-forecast">.*?</div>', '<div class="note audit-forecast"><p>'+bi('Два режима: три проекта — 31.03.2028; последовательный фундаментальный слой со всеми добавленными темами и резервом 15% — до 30.11.2028. Более глубокие системные темы остаются дальнейшим развитием.', 'Two modes: three projects — 31 March 2028; the sequential foundation layer with all added topics and 15% contingency — through 30 November 2028. Deeper systems topics remain further development.')+'</p></div>', source, count=1, flags=re.S)
    assumptions = ('<!-- timeline-summary --><details class="roadmap-assumptions" id="timeline-summary"><summary>'
                   + bi('Условия календаря и запас времени', 'Calendar assumptions and buffer')
                   + '</summary><div><p>' + policy + '</p></div></details><!-- /timeline-summary -->')
    return re.sub(r'(<section class="hero">.*?</section>)',
                  lambda match: match[0] + chart + assumptions, source, count=1, flags=re.S)


def render_foundation_infographic(bi):
    """Render the second mode with the same visual timeline grammar as the core chart."""
    start = date(2027, 1, 4)
    finish = date(2028, 11, 30)
    blocks = [
        ('core', '2027–03/2028', date(2027,1,4), date(2028,3,31), 'Основной маршрут · 2 591 ч 40 мин', 'Core path · 2,591 h 40 min'),
        ('embedded', '04–05/2028', date(2028,4,3), date(2028,5,31), 'Математика, модели, C++/ROS-инфраструктура · 445 ч + 67 ч резерв', 'Maths, models, C++/ROS infrastructure · 445 h + 67 h buffer'),
        ('control', '06–07/2028', date(2028,6,1), date(2028,7,31), 'Полный RTOS, DMA, interrupts, несколько MCU и JTAG/SWD · 150 ч + 23 ч резерв', 'Full RTOS, DMA, interrupts, multiple MCUs and JTAG/SWD · 150 h + 23 h buffer'),
        ('autonomy', '08–09/2028', date(2028,8,1), date(2028,9,30), 'Force control, QP, MPC и проверка ограничений · 105 ч + 16 ч резерв', 'Force control, QP, MPC and constraint validation · 105 h + 16 h buffer'),
        ('vision', '10/2028', date(2028,10,1), date(2028,10,31), 'Advanced vision, contact ML, IL/BC/DAgger/ACT · 160 ч + 24 ч резерв', 'Advanced vision, contact ML, IL/BC/DAgger/ACT · 160 h + 24 h buffer'),
        ('systems', '11/2028', date(2028,11,1), date(2028,11,30), 'SLAM, Nav2 и ограниченный PPO/RL · 140 ч + 21 ч резерв', 'SLAM, Nav2 and bounded PPO/RL · 140 h + 21 h buffer'),
    ]
    total_days = (finish-start).days+1
    def pos(day): return (day-start).days/total_days*100
    months=[]; m=start.replace(day=1)
    while m<=finish:
        n=(m.replace(day=28)+__import__('datetime').timedelta(days=4)).replace(day=1)
        months.append((m,pos(max(m,start)),(min(n,finish+__import__('datetime').timedelta(days=1))-max(m,start)).days/total_days*100)); m=n
    out=['<section class="roadmap roadmap-foundation" id="foundation-timeline" aria-labelledby="foundation-timeline-title" hidden>',
         '<div class="roadmap-heading"><div><h2 id="foundation-timeline-title">'+bi('Основной маршрут + последовательный фундамент · до 30.11.2028','Core path + sequential foundation · through 30 November 2028')+'</h2></div><a class="roadmap-method" href="growth.html">'+bi('Further development ↗','Further development ↗')+'</a></div>',
         '<p>'+bi('После основного ядра последовательно закрываются все добавленные темы. Расчёт: 1 000 ч новых работ + около 150 ч (15%) на отладку, повторные измерения и интеграцию; всего ≈1 150 ч при 40 ч/неделю.','After the core, all added topics are covered sequentially. Estimate: 1,000 h of new work + about 150 h (15%) for debugging, repeated measurements and integration; about 1,150 h total at 40 h/week.')+'</p>',
         '<div class="roadmap-stats"><div><span class="roadmap-stat-label">'+bi('Старт','Start')+'</span> <strong>04.01.2027</strong></div><div><span class="roadmap-stat-label">'+bi('Целевой финиш','Target finish')+'</span> <strong>30.11.2028</strong></div><div><span class="roadmap-stat-label">'+bi('Новые темы + резерв','New topics + buffer')+'</span> <strong>≈1 150 ч</strong></div></div>',
         '<div class="roadmap-scroll" tabindex="0" role="region" aria-labelledby="foundation-timeline-title"><div class="roadmap-chart"><div class="roadmap-axis"><div>'+bi('Направление / период','Track / period')+'</div><div class="roadmap-months">']
    for month,left,width in months: out.append(f'<div class="roadmap-month" style="left:{left:.5f}%;width:{width:.5f}%"><small>{month.year}</small>'+bi('Янв Фев Мар Апр Май Июн Июл Авг Сен Окт Ноя Дек'.split()[month.month-1],'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[month.month-1])+'</div>')
    out.append('</div></div>')
    for key,label,start_d,end_d,ru,en in blocks:
        left=pos(start_d); width=pos(end_d+__import__('datetime').timedelta(days=1))-left
        out.append(f'<div class="roadmap-row roadmap-{key}"><div class="roadmap-label"><span>{bi(ru,en)}</span><small>{label}</small></div><div class="roadmap-lane">'+''.join(f'<i class="roadmap-gridline" style="left:{x[1]:.5f}%"></i>' for x in months)+f'<a class="roadmap-bar" href="growth.html" style="left:{left:.5f}%;width:{width:.5f}%" aria-label="{ru}">{label}</a></div></div>')
    out += ['</div></div><p class="roadmap-caption">'+bi('Порядок: база → RTOS/несколько MCU → force control → advanced vision/contact ML/IL → SLAM/Nav2 → RL. Учебные ссылки и практические шаги находятся в «Further development»: там же отмечены следующие пробелы — EMC/сертификация, DFM/DFA, производство и полноценная промышленная safety case.','Order: foundations → RTOS/multiple MCUs → force control → advanced vision/contact ML/IL → SLAM/Nav2 → RL. Study links and practice steps are in Further development; remaining gaps are EMC/certification, DFM/DFA, manufacturing and a full industrial safety case.')+'</p><p>'+bi('Как проходить: читать только нужные главы, затем повторить один воспроизводимый пример, затем встроить его в общий репозиторий и закрыть независимой проверкой. RTOS/MCU — два разных микроконтроллера с одинаковым тестовым протоколом; force control — симуляция QP и fallback; vision/contact ML — разделённые по эпизодам данные и reject-ветка; IL/RL — сначала симуляция, затем перенос с ограничителями; SLAM/Nav2 — карта, локализация, планирование и измеренная ошибка.','How to study: read only the needed chapters, reproduce one bounded example, integrate it into the shared repository and close it with an independent check. RTOS/MCU uses two microcontrollers with the same test protocol; force control uses simulated QP and fallback; vision/contact ML uses episode-level splits and a reject path; IL/RL starts in simulation and transfers with safety limits; SLAM/Nav2 ends with a map, localization, planning and measured error.')+'</p><p class="small"><a href="https://www.freertos.org/Documentation/02-Kernel/01-About-the-FreeRTOS-kernel">FreeRTOS: kernel</a> · <a href="https://docs.ros.org/en/jazzy/">ROS 2 Jazzy</a> · <a href="https://docs.nav2.org/">Nav2</a> · <a href="https://modernrobotics.northwestern.edu/nu-gm-book-resource/11-5-force-control/">Modern Robotics: force control</a> · <a href="https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html">OpenCV calibration/3D vision</a> · <a href="https://spinningup.openai.com/en/latest/">Spinning Up: RL</a> · <a href="https://huggingface.co/learn/deep-rl-course/unit0/introduction">Hugging Face Deep RL</a></p></section>']
    return ''.join(out)
