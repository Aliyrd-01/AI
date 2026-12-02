import os
import re
import html

def load_lines(filename):
    with open(filename, 'r', encoding='utf-8') as f:
        return [l.strip() for l in f if l.strip()]

def b_list(text):
    # Splits on '🔹' and returns clean non-empty items
    parts = [b.strip() for b in text.split('🔹') if b.strip()]
    return parts

def generate_resume(lang_code):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    lang_file = os.path.join(base_dir, f'extracted_{lang_code.upper()}.txt')
    lines = load_lines(lang_file)
    
    # Common assets & localized labels
    if lang_code == 'ru':
        html_lang = 'ru'
        doc_title = 'Александр Сиротенко — Резюме QA Engineer & AI Automation'
        nav_brand_name = 'Александр Сиротенко'
        nav_brand_role = 'QA Engineer • Lead QA'
        nav_home = 'Главная'
        nav_portfolio = 'Портфолио'
        nav_resume = 'Резюме'
        nav_docs = 'Документация'
        nav_ai = 'AI'
        link_home = 'index.html'
        link_portfolio = 'portfolio.html'
        link_resume = 'resume.html'
        link_docs = 'docs.html'
        link_ai = 'ai.html'
        footer_role = 'Lead QA & AI Automation Engineer'
        footer_rights = 'Все права защищены.'
        print_btn_text = 'Печать в PDF'
        exp_badge = 'Опыт: 14+ лет'
        exp_header = 'Опыт работы'
        edu_header = 'Образование'
        skills_header = 'Навыки'
        company_subhead_expofp = 'ExpoFP — SaaS платформа планирования мероприятий и интерактивных карт площадок'
        company_subhead_sqlbak = 'SQLBak — Сервис резервного копирования баз данных'
        pos_title = 'QA Engineer'
        freelance_proj_title = 'Примеры проектов'
        freelance_summary = 'Тестовые проекты на Upwork: функциональное, исследовательское (exploratory) и регрессионное тестирование веб-сайтов и мобильных версий, проверка кросс-браузерной совместимости, тестирование адаптивности (responsive design), составление баг-репортов с воспроизводимыми шагами.'
        freelance_projects = [
            ('Highburg', 'https://highburg.ca/', 'highburg.ca', 'Функциональное и кросс-браузерное тестирование сайта (десктоп и мобильные устройства), проверка адаптивной верстки под различные разрешения экранов, валидация веб-форм и пользовательских сценариев.'),
            ('Слетать.ру', 'https://sletat.ru/', 'sletat.ru', 'Тестирование поисковой системы туров и авиабилетов, валидация фильтров, форм бронирования и интеграций, кросс-браузерное тестирование на мобильных браузерах (iOS/Android) и планшетах, выявление визуальных дефектов и проблем юзабилити.')
        ]
        salary_info = 'Зарплата: $2200 | Удалённая работа'
        testing_title = 'Тестирование'
        testing_items = [
            'Виды тестирования: функциональное, регрессионное, Smoke, Sanity, End-to-End (E2E), интеграционное',
            'UI/UX, кросс-браузерное и кросс-платформенное тестирование (Windows, macOS, Android, iOS)',
            'Исследовательские техники: Exploratory, Ad-hoc, тестирование совместимости, Recovery, локализационное (Localization) и доступности (Accessibility / a11y)',
            'API-тестирование: REST, GraphQL, gRPC',
            'Тест-дизайн: классы эквивалентности (Equivalence Partitioning), граничные значения (BVA), таблицы решений, попарное тестирование (Pairwise), переходы состояний, предугадывание ошибок (Error Guessing)'
        ]
    elif lang_code == 'en':
        html_lang = 'en'
        doc_title = 'Alexander Syrotenko — Resume QA Engineer & AI Automation'
        nav_brand_name = 'Alexander Syrotenko'
        nav_brand_role = 'QA Engineer • Lead QA'
        nav_home = 'Home'
        nav_portfolio = 'Portfolio'
        nav_resume = 'Resume'
        nav_docs = 'Documentation'
        nav_ai = 'AI'
        link_home = 'index-en.html'
        link_portfolio = 'portfolio-en.html'
        link_resume = 'resume-en.html'
        link_docs = 'docs-en.html'
        link_ai = 'ai-en.html'
        footer_role = 'Lead QA & AI Automation Engineer'
        footer_rights = 'All rights reserved.'
        print_btn_text = 'Print PDF'
        exp_badge = 'Experience: 14+ years'
        exp_header = 'Work Experience'
        edu_header = 'Education'
        skills_header = 'Skills'
        company_subhead_expofp = 'ExpoFP — SaaS platform for event planning & interactive venue floor plans'
        company_subhead_sqlbak = 'SQLBak — Database backup automation service'
        pos_title = 'QA Engineer'
        freelance_proj_title = 'Featured Projects'
        freelance_summary = 'Testing projects on Upwork: functional, exploratory, and regression testing of web applications and mobile versions, cross-browser compatibility verification, responsive design validation, creating detailed bug reports with reproducible steps.'
        freelance_projects = [
            ('Highburg', 'https://highburg.ca/', 'highburg.ca', 'Functional and cross-browser testing across desktop and mobile devices, responsive layout verification for various screen resolutions, form validation, and user journey checks.'),
            ('Sletat.ru', 'https://sletat.ru/', 'sletat.ru', 'Testing search engine for tours and travel bookings, validation of complex filtering criteria, cross-browser and mobile viewport testing (iOS/Android), identifying usability issues and layout defects.')
        ]
        salary_info = 'Salary: $2200 | Remote work'
        testing_title = 'Testing'
        testing_items = [
            'Testing types: Functional, Regression, Smoke, Sanity, End-to-End (E2E), Integration testing',
            'UI/UX, Cross-browser & Cross-platform testing (Windows, macOS, Android, iOS)',
            'Exploratory & Ad-hoc testing, Compatibility, Recovery, Localization (L10n), Accessibility (a11y)',
            'API testing: REST, GraphQL, gRPC',
            'Test design: Equivalence Partitioning, Boundary Value Analysis (BVA), Decision Tables, Pairwise Testing, State Transition, Error Guessing'
        ]
    else: # ua
        html_lang = 'uk'
        doc_title = 'Олександр Сиротенко — Резюме QA Engineer & AI Automation'
        nav_brand_name = 'Олександр Сиротенко'
        nav_brand_role = 'QA Engineer • Lead QA'
        nav_home = 'Головна'
        nav_portfolio = 'Портфоліо'
        nav_resume = 'Резюме'
        nav_docs = 'Документація'
        nav_ai = 'AI'
        link_home = 'index-ua.html'
        link_portfolio = 'portfolio-ua.html'
        link_resume = 'resume-ua.html'
        link_docs = 'docs-ua.html'
        link_ai = 'ai-ua.html'
        footer_role = 'Lead QA & AI Automation Engineer'
        footer_rights = 'Всі права захищені.'
        print_btn_text = 'Друк у PDF'
        exp_badge = 'Досвід: 14+ років'
        exp_header = 'Досвід роботи'
        edu_header = 'Освіта'
        skills_header = 'Навички'
        company_subhead_expofp = 'ExpoFP — SaaS платформа для планування подій та інтерактивних карт майданчиків'
        company_subhead_sqlbak = 'SQLBak — Сервіс резервного копіювання баз даних'
        pos_title = 'QA Engineer'
        freelance_proj_title = 'Приклади проєктів'
        freelance_summary = 'Тестові проєкти на Upwork: функціональне, дослідницьке (exploratory) та регресійне тестування вебсайтів і мобільних версій, перевірка кросбраузерності, тестування адаптивності, складання баг-репортів із детальними кроками відтворення.'
        freelance_projects = [
            ('Highburg', 'https://highburg.ca/', 'highburg.ca', 'Функціональне та кросбраузерне тестування вебсайту (десктоп та мобільні пристрої), перевірка адаптивної верстки під різні розширення екранів, валідація форм та користувацьких сценаріїв.'),
            ('Слітати.ру', 'https://sletat.ru/', 'sletat.ru', 'Тестування пошукової системи турів та авіаквитків, валідація фільтрів, форм бронювання та інтеграцій, кросбраузерне тестування у мобільних браузерах (iOS/Android), виявлення дефектів верстки та юзабіліті.')
        ]
        salary_info = 'Зарплата: $2200 | Віддалена робота'
        testing_title = 'Тестування'
        testing_items = [
            'Види тестування: функціональне, регресійне, Smoke, Sanity, End-to-End (E2E), інтеграційне',
            'UI/UX, кросбраузерне та кросплатформне тестування (Windows, macOS, Android, iOS)',
            'Дослідницькі техніки: Exploratory, Ad-hoc, тестування сумісності, Recovery, локалізаційне (Localization) та Accessibility (a11y)',
            'API-тестування: REST, GraphQL, gRPC',
            'Тест-дизайн: класи еквівалентності (Equivalence Partitioning), аналіз граничних значень (BVA), таблиці рішень, попарне тестування (Pairwise), переходи станів, вгадування помилок (Error Guessing)'
        ]

    name = lines[0]
    personal_info = lines[1]
    email = 'aliyrd.com@gmail.com'
    telegram = '@pranson01'
    youtube_url = 'https://www.youtube.com/@automation-field-notes/videos'
    location = lines[6].replace('Локация: ', '').replace('Location: ', '').replace('Локація: ', '')

    # Job 1: RYO Digital
    j1_raw = lines[10]
    j1_date_match = re.search(r'(Июль|July|Липень).+', j1_raw)
    j1_date = j1_date_match.group(0) if j1_date_match else ''
    j1_comp_role = j1_raw[:j1_date_match.start()].strip() if j1_date_match else j1_raw
    if ' — ' in j1_comp_role:
        j1_comp, j1_role = j1_comp_role.split(' — ', 1)
    else:
        j1_comp, j1_role = j1_comp_role, 'Lead QA'
    j1_bullets = b_list(lines[11])

    # Job 2: Lunu Solutions (Moved above Pranas as requested)
    j_lunu_role = 'Senior QA Engineer'
    if lang_code == 'ru':
        j_lunu_comp = 'Lunu Solutions GmbH (Германия, lunu.io)'
        j_lunu_date = 'Сентябрь 2020 — июль 2026'
    elif lang_code == 'en':
        j_lunu_comp = 'Lunu Solutions GmbH (Germany, lunu.io)'
        j_lunu_date = 'September 2020 — July 2026'
    else:
        j_lunu_comp = 'Lunu Solutions GmbH (Німеччина, lunu.io)'
        j_lunu_date = 'Вересень 2020 — липень 2026'
    j_lunu_bullets = b_list(lines[44])

    # Job 3: Pranas.net (Moved below Lunu with updated date & QA Engineer role)
    j_pranas_role = 'QA Engineer'
    if lang_code == 'ru':
        j_pranas_comp = 'Pranas.net (США)'
        j_pranas_date = 'Март 2018 — октябрь 2025'
    elif lang_code == 'en':
        j_pranas_comp = 'Pranas.net (USA)'
        j_pranas_date = 'March 2018 — October 2025'
    else:
        j_pranas_comp = 'Pranas.net (США)'
        j_pranas_date = 'Березень 2018 — жовтень 2025'
    j_pranas_expofp_bullets = b_list(lines[13])
    
    sqlbak_intro = lines[14]
    sqlbak_plat_title = lines[15]
    sqlbak_plat_bullets = [b_list(lines[i])[0] for i in range(16, 21)]
    sqlbak_func_title = lines[21]
    sqlbak_func_bullets = [b_list(lines[i])[0] for i in range(22, 30)]
    sqlbak_rest_title = lines[30]
    sqlbak_rest_bullets = [b_list(lines[i])[0] for i in range(31, 36)]
    sqlbak_integ_title = lines[36]
    sqlbak_integ_bullets = [b_list(lines[i])[0] for i in range(37, 43)]

    # Job 4: Freelance
    j4_raw = lines[45]
    if 'Май 2012' in j4_raw:
        j4_comp_role = 'Freelance — Тестировщик'
        j4_date = 'Май 2012 — сентябрь 2017'
        j4_desc = 'Тестовые проекты на Upwork'
    elif 'May 2012' in j4_raw:
        j4_comp_role = 'Freelance — Tester'
        j4_date = 'May 2012 — September 2017'
        j4_desc = 'Testing projects with Upwork'
    else:
        j4_comp_role = 'Freelance — Тестувальник'
        j4_date = 'Травень 2012 — вересень 2017'
        j4_desc = 'Тестові проєкти на Upwork'

    # Education
    edu_raw = lines[47]
    if '2006' in edu_raw:
        parts = edu_raw.split('2006')
        edu_uni = parts[0].strip().rstrip(',') + ', 2006'
        edu_fac = parts[1].strip()
    else:
        edu_uni = edu_raw
        edu_fac = ''

    # Skills parsing
    skills_sections = []
    
    # 1. Testing (Expanded with user's list)
    skills_sections.append({
        'title': testing_title,
        'type': 'bullets',
        'items': testing_items
    })
    
    # 2. Test Management (51, 52)
    skills_sections.append({
        'title': lines[51],
        'type': 'badges',
        'items': b_list(lines[52])
    })

    # 3. API Testing Tools (53, 54)
    skills_sections.append({
        'title': lines[53],
        'type': 'badges',
        'items': b_list(lines[54])
    })

    # 4. CI/CD (55, 56) with GitHub Actions added
    cicd_items = b_list(lines[56])
    if 'GitHub Actions' not in cicd_items:
        cicd_items.insert(1, 'GitHub Actions')
    skills_sections.append({
        'title': lines[55],
        'type': 'badges',
        'items': cicd_items
    })

    # 5. Containerization & Infrastructure (57, 58)
    skills_sections.append({
        'title': lines[57],
        'type': 'badges',
        'items': b_list(lines[58])
    })

    # 6. Messaging Systems (59, 60)
    skills_sections.append({
        'title': lines[59],
        'type': 'badges',
        'items': b_list(lines[60])
    })

    # 7. Monitoring & Logging (61, 62)
    skills_sections.append({
        'title': lines[61],
        'type': 'badges',
        'items': b_list(lines[62])
    })

    # 8. Network Traffic Analysis (63, 64)
    skills_sections.append({
        'title': lines[63],
        'type': 'badges',
        'items': b_list(lines[64])
    })

    # 9. Databases (65, 66)
    skills_sections.append({
        'title': lines[65],
        'type': 'badges',
        'items': b_list(lines[66])
    })

    # 10. Version Control (67, 68)
    skills_sections.append({
        'title': lines[67],
        'type': 'badges',
        'items': b_list(lines[68])
    })

    # 11. Operating Systems & Environments (69, 70) with Xcode added
    os_env_items = b_list(lines[70])
    if 'Xcode' not in os_env_items and 'xCode' not in os_env_items:
        os_env_items.append('Xcode')
    skills_sections.append({
        'title': lines[69],
        'type': 'badges',
        'items': os_env_items
    })

    # 12. Cloud Testing Platforms (82, 83) - PLACED ABOVE AUTOMATION
    skills_sections.append({
        'title': lines[82],
        'type': 'badges',
        'items': b_list(lines[83])
    })

    # 13. Test Automation (71, 72)
    skills_sections.append({
        'title': lines[71],
        'type': 'bullets',
        'items': b_list(lines[72])
    })

    # 14. AI Tools (73..81)
    ai_main_bullet = lines[74].split('-')[0].replace('🔹', '').strip()
    ai_sub_bullets = [lines[74].split('-')[1].strip()] + [lines[i].replace('-', '').strip() for i in range(75, 81)]
    ai_extra_bullets = b_list(lines[81])
    skills_sections.append({
        'title': lines[73],
        'type': 'ai_tools',
        'main': ai_main_bullet,
        'subs': ai_sub_bullets,
        'extras': ai_extra_bullets
    })

    # 15. Languages (84, 85)
    skills_sections.append({
        'title': lines[84],
        'type': 'text',
        'text': lines[85]
    })

    # 16. AI & Automation Engineering (86..97)
    ai_eng_items = [lines[i].replace('🔹', '').strip() for i in range(87, 98)]
    skills_sections.append({
        'title': lines[86],
        'type': 'bullets',
        'items': ai_eng_items
    })

    # Generate HTML content
    out = []
    out.append(f'''<!DOCTYPE html>
<html lang="{html_lang}"> 
<head>
	<title>{html.escape(doc_title)}</title>
	
	<!-- Meta -->
	<meta charset="utf-8">
	<meta http-equiv="X-UA-Compatible" content="IE=edge">
	<meta name="viewport" content="width=device-width, initial-scale=1.0">
	<link rel="shortcut icon" href="favicon.ico"> 
	
	<!-- Google Fonts -->
	<link href="https://fonts.googleapis.com/css?family=Roboto:300,400,500,700,900" rel="stylesheet">
	
	<!-- FontAwesome JS-->
	<script defer src="assets/fontawesome/js/all.min.js"></script>
	
	<!-- DevResume Theme CSS -->  
	<link id="theme-style" rel="stylesheet" href="assets/css/devresume.css">
	
	<!-- Global Navigation CSS -->
	<link rel="stylesheet" href="assets/css/site-nav.css">
</head> 

<body>

	<!-- ===== Global Site Navigation ===== -->
	<nav class="site-nav">
		<div class="site-nav__container">
			<a href="{link_home}" class="site-nav__brand">
				<div class="site-nav__badge">AS</div>
				<div>
					<div class="site-nav__name">{html.escape(nav_brand_name)}</div>
					<div class="site-nav__role">{html.escape(nav_brand_role)}</div>
				</div>
			</a>

			<ul class="site-nav__menu">
				<li><a href="{link_home}"      class="site-nav__link">{html.escape(nav_home)}</a></li>
				<li><a href="{link_portfolio}" class="site-nav__link">{html.escape(nav_portfolio)}</a></li>
				<li><a href="{link_resume}"    class="site-nav__link active">{html.escape(nav_resume)}</a></li>
				<li><a href="{link_docs}"      class="site-nav__link">{html.escape(nav_docs)}</a></li>
				<li><a href="{link_ai}"        class="site-nav__link">{html.escape(nav_ai)}</a></li>
			</ul>

			<div class="site-nav__controls">
				<div class="lang-switch">
					<a href="resume-en.html" class="lang-btn {'active' if lang_code == 'en' else ''}">EN</a>
					<a href="resume.html"    class="lang-btn {'active' if lang_code == 'ru' else ''}">RU</a>
					<a href="resume-ua.html" class="lang-btn {'active' if lang_code == 'ua' else ''}">UA</a>
				</div>
				<button class="site-nav__burger" aria-label="Toggle menu">
					<i class="fas fa-bars"></i>
				</button>
			</div>
		</div>
	</nav>

	<!-- ===== DevResume Main Wrapper ===== -->
	<div class="main-wrapper">
		<div class="container px-3 px-lg-5">

			<article class="resume-wrapper mx-auto theme-bg-light p-4 p-md-5 mb-5 shadow-lg">
				
				<!-- ===== Header ===== -->
				<header class="resume-header mb-4">
					<div class="row align-items-center">
						<div class="col-12 col-md-auto text-center text-md-start mb-3 mb-md-0">
							<img class="resume-profile-image rounded border shadow-sm" src="assets/images/profile_headshot.jpg" alt="{html.escape(name)}" style="width: 145px; height: 145px; object-fit: cover;">
						</div>
						<div class="col-12 col-md">
							<div class="row justify-content-between align-items-center">
								<div class="col-12 col-lg-7">
									<h1 class="resume-name mb-1 text-uppercase fw-bold" style="color: #434e5e; font-size: 2.1rem; letter-spacing: 0.05rem;">{html.escape(name)}</h1>
									<div class="resume-tagline fw-semibold text-primary mb-2" style="font-size: 1.15rem;">
										{html.escape(pos_title)} <span class="text-muted fw-normal">| {html.escape(salary_info)}</span>
									</div>
									<div class="text-muted small mb-2 d-flex flex-wrap gap-3">
										<span><i class="fas fa-user me-1 text-primary"></i>{html.escape(personal_info)}</span>
										<span><i class="fas fa-map-marker-alt me-1 text-primary"></i>{html.escape(location)}</span>
										<span><i class="fas fa-award me-1 text-primary"></i><strong>{exp_badge}</strong></span>
									</div>
								</div>
								<div class="col-12 col-lg-5 mt-2 mt-lg-0">
									<ul class="list-unstyled resume-contact-list mb-0 small" style="line-height: 1.95;">
										<li><i class="fas fa-envelope fa-fw me-2 text-primary"></i><a class="text-decoration-none text-muted" href="mailto:{email}">{email}</a></li>
										<li><i class="fab fa-telegram fa-fw me-2 text-primary"></i><a class="text-decoration-none text-muted" href="https://t.me/pranson01" target="_blank">{telegram}</a></li>
										<li><i class="fab fa-youtube fa-fw me-2 text-danger"></i><a class="text-decoration-none text-muted" href="{youtube_url}" target="_blank">YouTube: @automation-field-notes</a></li>
									</ul>
								</div>
							</div>
						</div>
					</div>
				</header>

				<hr class="my-4">

				<!-- ===== Resume Body (2 Columns) ===== -->
				<div class="resume-body">
					<div class="row">
						
						<!-- Left Column: Work Experience & Education (col-lg-7) -->
						<div class="resume-main col-12 col-lg-7 pe-0 pe-lg-4">
							
							<!-- Work Experience Section -->
							<section class="work-section mb-5">
								<h3 class="text-uppercase resume-section-heading mb-4" style="color: #434e5e; font-weight: 700; border-bottom: 2px solid #58677c; padding-bottom: 0.5rem; letter-spacing: 0.08rem;">
									<i class="fas fa-briefcase me-2 text-primary"></i>{html.escape(exp_header)}
								</h3>

								<!-- 1. RYO Digital -->
								<div class="item mb-4 pb-3 border-bottom">
									<div class="item-heading row align-items-center mb-1">
										<h4 class="item-title col-12 col-md-7 mb-1 mb-md-0 fw-bold" style="color: #434e5e; font-size: 1.1rem;">{html.escape(j1_role)}</h4>
										<div class="item-meta col-12 col-md-5 text-muted text-start text-md-end small fw-semibold">{html.escape(j1_date)}</div>
									</div>
									<div class="text-primary fw-semibold mb-2" style="font-size: 0.95rem;">{html.escape(j1_comp)}</div>
									<div class="item-content small" style="color: #4a5568; line-height: 1.65;">
										<ul class="resume-list ps-3 mb-0">''')
    for b in j1_bullets:
        out.append(f'\t\t\t\t\t\t\t\t\t\t\t<li class="mb-1">{html.escape(b)}</li>')
    out.append(f'''										</ul>
									</div>
								</div>

								<!-- 2. Lunu Solutions GmbH -->
								<div class="item mb-4 pb-3 border-bottom">
									<div class="item-heading row align-items-center mb-1">
										<h4 class="item-title col-12 col-md-7 mb-1 mb-md-0 fw-bold" style="color: #434e5e; font-size: 1.1rem;">{html.escape(j_lunu_role)}</h4>
										<div class="item-meta col-12 col-md-5 text-muted text-start text-md-end small fw-semibold">{html.escape(j_lunu_date)}</div>
									</div>
									<div class="text-primary fw-semibold mb-2" style="font-size: 0.95rem;">{html.escape(j_lunu_comp)}</div>
									<div class="item-content small" style="color: #4a5568; line-height: 1.65;">
										<ul class="resume-list ps-3 mb-0">''')
    for b in j_lunu_bullets:
        out.append(f'\t\t\t\t\t\t\t\t\t\t\t<li class="mb-1">{html.escape(b)}</li>')
    out.append(f'''										</ul>
									</div>
								</div>

								<!-- 3. Pranas.net -->
								<div class="item mb-4 pb-3 border-bottom">
									<div class="item-heading row align-items-center mb-1">
										<h4 class="item-title col-12 col-md-7 mb-1 mb-md-0 fw-bold" style="color: #434e5e; font-size: 1.1rem;">{html.escape(j_pranas_role)}</h4>
										<div class="item-meta col-12 col-md-5 text-muted text-start text-md-end small fw-semibold">{html.escape(j_pranas_date)}</div>
									</div>
									<div class="text-primary fw-semibold mb-2" style="font-size: 0.95rem;">{html.escape(j_pranas_comp)}</div>
									
									<!-- Subproject: ExpoFP -->
									<div class="mb-3">
										<div class="fw-bold small text-dark mb-2" style="color: #2d3748 !important;">
											<i class="fas fa-layer-group me-1 text-primary"></i>{html.escape(company_subhead_expofp)}
										</div>
										<div class="item-content small" style="color: #4a5568; line-height: 1.65;">
											<ul class="resume-list ps-3 mb-0">''')
    for b in j_pranas_expofp_bullets:
        out.append(f'\t\t\t\t\t\t\t\t\t\t\t\t<li class="mb-1">{html.escape(b)}</li>')
    out.append(f'''											</ul>
										</div>
									</div>

									<!-- Subproject: SQLBak -->
									<div class="p-3 rounded border mb-3">
										<div class="fw-semibold small text-muted mb-2">
											{html.escape(company_subhead_sqlbak)}
										</div>
										<p class="small text-muted mb-3">{html.escape(sqlbak_intro)}</p>
										
										<!-- Platform testing -->
										<div class="mb-2">
											<div class="fw-semibold small text-primary mb-1">{html.escape(sqlbak_plat_title)}</div>
											<ul class="resume-list ps-3 mb-0 small" style="color: #4a5568;">''')
    for b in sqlbak_plat_bullets:
        out.append(f'\t\t\t\t\t\t\t\t\t\t\t\t<li class="mb-1">{html.escape(b)}</li>')
    out.append(f'''											</ul>
										</div>

										<!-- Functional testing -->
										<div class="mb-2">
											<div class="fw-semibold small text-primary mb-1">{html.escape(sqlbak_func_title)}</div>
											<ul class="resume-list ps-3 mb-0 small" style="color: #4a5568;">''')
    for b in sqlbak_func_bullets:
        out.append(f'\t\t\t\t\t\t\t\t\t\t\t\t<li class="mb-1">{html.escape(b)}</li>')
    out.append(f'''											</ul>
										</div>

										<!-- Restore testing -->
										<div class="mb-2">
											<div class="fw-semibold small text-primary mb-1">{html.escape(sqlbak_rest_title)}</div>
											<ul class="resume-list ps-3 mb-0 small" style="color: #4a5568;">''')
    for b in sqlbak_rest_bullets:
        out.append(f'\t\t\t\t\t\t\t\t\t\t\t\t<li class="mb-1">{html.escape(b)}</li>')
    out.append(f'''											</ul>
										</div>

										<!-- Integration & load testing -->
										<div class="mb-0">
											<div class="fw-semibold small text-primary mb-1">{html.escape(sqlbak_integ_title)}</div>
											<ul class="resume-list ps-3 mb-0 small" style="color: #4a5568;">''')
    for b in sqlbak_integ_bullets:
        out.append(f'\t\t\t\t\t\t\t\t\t\t\t\t<li class="mb-1">{html.escape(b)}</li>')
    out.append(f'''											</ul>
										</div>
									</div>
								</div>

								<!-- 4. Freelance -->
								<div class="item mb-4 pb-2">
									<div class="item-heading row align-items-center mb-1">
										<h4 class="item-title col-12 col-md-7 mb-1 mb-md-0 fw-bold" style="color: #434e5e; font-size: 1.1rem;">{html.escape(j4_comp_role)}</h4>
										<div class="item-meta col-12 col-md-5 text-muted text-start text-md-end small fw-semibold">{html.escape(j4_date)}</div>
									</div>
									<div class="item-content small" style="color: #4a5568; line-height: 1.65;">
										<p class="text-muted mb-2">{html.escape(freelance_summary)}</p>
										<div class="p-3 rounded border shadow-sm mb-2 bg-white">
											<div class="fw-semibold small text-muted mb-2">
												{html.escape(freelance_proj_title)}:
											</div>
											<ul class="resume-list ps-3 mb-0 small">''')
    for p_name, p_url, p_domain, p_desc in freelance_projects:
        out.append(f'''												<li class="mb-2">
													<a href="{p_url}" target="_blank" class="fw-bold text-decoration-none text-primary">{html.escape(p_name)} ({p_domain})</a>: {html.escape(p_desc)}
												</li>''')
    out.append(f'''											</ul>
										</div>
									</div>
								</div>

							</section>

							<!-- Education Section -->
							<section class="education-section mb-4">
								<h3 class="text-uppercase resume-section-heading mb-4" style="color: #434e5e; font-weight: 700; border-bottom: 2px solid #58677c; padding-bottom: 0.5rem; letter-spacing: 0.08rem;">
									<i class="fas fa-graduation-cap me-2 text-primary"></i>{html.escape(edu_header)}
								</h3>
								<div class="item">
									<h5 class="fw-bold mb-1" style="color: #434e5e; font-size: 1rem;">{html.escape(edu_uni)}</h5>
									<div class="text-muted small">{html.escape(edu_fac)}</div>
								</div>
							</section>

						</div>

						<!-- Right Column: Skills Categories (col-lg-5) -->
						<div class="resume-aside col-12 col-lg-5 ps-0 ps-lg-4 border-start-lg">
							<section class="skills-section">
								<h3 class="text-uppercase resume-section-heading mb-4" style="color: #434e5e; font-weight: 700; border-bottom: 2px solid #58677c; padding-bottom: 0.5rem; letter-spacing: 0.08rem;">
									<i class="fas fa-tools me-2 text-primary"></i>{html.escape(skills_header)}
								</h3>''')

    for s in skills_sections:
        out.append(f'''
								<div class="card mb-3 border shadow-sm">
									<div class="card-body p-3">
										<h6 class="fw-bold mb-2 text-uppercase small" style="color: #434e5e; letter-spacing: 0.05rem;">
											<i class="fas fa-check-circle me-1 text-primary"></i>{html.escape(s['title'])}
										</h6>''')
        if s['type'] == 'badges':
            out.append('\t\t\t\t\t\t\t\t\t\t<div class="d-flex flex-wrap gap-1">')
            for itm in s['items']:
                out.append(f'\t\t\t\t\t\t\t\t\t\t\t<span class="badge bg-light text-dark border px-2 py-1 small">{html.escape(itm)}</span>')
            out.append('\t\t\t\t\t\t\t\t\t\t</div>')
        elif s['type'] == 'bullets':
            out.append('\t\t\t\t\t\t\t\t\t\t<ul class="ps-3 mb-0 small" style="color: #4a5568; line-height: 1.6;">')
            for itm in s['items']:
                out.append(f'\t\t\t\t\t\t\t\t\t\t\t<li class="mb-1">{html.escape(itm)}</li>')
            out.append('\t\t\t\t\t\t\t\t\t\t</ul>')
        elif s['type'] == 'ai_tools':
            out.append(f'\t\t\t\t\t\t\t\t\t\t<p class="small text-muted mb-2">{html.escape(s["main"])}</p>')
            out.append('\t\t\t\t\t\t\t\t\t\t<ul class="ps-3 mb-2 small" style="color: #4a5568; line-height: 1.55;">')
            for sub in s['subs']:
                out.append(f'\t\t\t\t\t\t\t\t\t\t\t<li>{html.escape(sub)}</li>')
            out.append('\t\t\t\t\t\t\t\t\t\t</ul>')
            out.append('\t\t\t\t\t\t\t\t\t\t<ul class="ps-3 mb-0 small" style="color: #4a5568; line-height: 1.55;">')
            for ex in s['extras']:
                out.append(f'\t\t\t\t\t\t\t\t\t\t\t<li>{html.escape(ex)}</li>')
            out.append('\t\t\t\t\t\t\t\t\t\t</ul>')
        elif s['type'] == 'text':
            out.append(f'\t\t\t\t\t\t\t\t\t\t<div class="small fw-semibold text-primary">{html.escape(s["text"])}</div>')
        out.append('''									</div>
								</div>''')

    out.append(f'''
								<!-- Print to PDF button under skills -->
								<div class="mt-4 pt-2">
									<button onclick="window.print()" class="btn btn-primary text-white w-100 py-2 d-flex align-items-center justify-content-center gap-2 shadow-sm btn-print" title="{print_btn_text}">
										<i class="fas fa-file-pdf"></i> {print_btn_text}
									</button>
								</div>
							</section>
						</div>

					</div>
				</div>

			</article>

		</div>
	</div>

	<!-- ===== Modern Deep-Slate Footer ===== -->
	<footer class="site-footer">
		<div class="site-footer__container">
			<div class="site-footer__top">
				<div>
					<div class="site-footer__brand-title">{html.escape(name)}</div>
					<div class="site-footer__brand-subtitle">{html.escape(footer_role)}</div>
				</div>
				<div class="site-footer__contacts">
					<a href="mailto:{email}" class="site-footer__contact-pill">
						<i class="fas fa-envelope text-primary"></i> {email}
					</a>
					<a href="https://t.me/pranson01" target="_blank" class="site-footer__contact-pill">
						<i class="fab fa-telegram text-info"></i> @pranson01
					</a>
					<a href="{youtube_url}" target="_blank" class="site-footer__contact-pill">
						<i class="fab fa-youtube text-danger"></i> YouTube
					</a>
				</div>
			</div>
			<div class="site-footer__bottom">
				<div>&copy; 2026 {html.escape(name)}. {html.escape(footer_rights)}</div>
				<ul class="site-footer__nav">
					<li><a href="{link_home}">{html.escape(nav_home)}</a></li>
					<li><a href="{link_portfolio}">{html.escape(nav_portfolio)}</a></li>
					<li><a href="{link_resume}">{html.escape(nav_resume)}</a></li>
					<li><a href="{link_docs}">{html.escape(nav_docs)}</a></li>
					<li><a href="{link_ai}">{html.escape(nav_ai)}</a></li>
				</ul>
			</div>
		</div>
	</footer>

	<script>
		const burger = document.querySelector('.site-nav__burger');
		const menu = document.querySelector('.site-nav__menu');
		if (burger && menu) {{
			burger.addEventListener('click', () => menu.classList.toggle('open'));
		}}
	</script>
</body>
</html>''')

    return '\n'.join(out)

# Generate and save all 3
base_dir = os.path.dirname(os.path.abspath(__file__))
for lang, out_name in [('ru', 'resume.html'), ('en', 'resume-en.html'), ('ua', 'resume-ua.html')]:
    full_html = generate_resume(lang)
    target_path = os.path.join(base_dir, out_name)
    with open(target_path, 'w', encoding='utf-8') as f:
        f.write(full_html)
    print(f'Successfully generated {out_name}: {len(full_html)} bytes')
