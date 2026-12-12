#!/usr/bin/env python3
"""Сборка HTML из pages-src/*.src.html с подстановкой partials и плейсхолдеров.
   ЧПУ: вложенные каталоги slug/index.html (GitHub Pages). Запуск из корня: python3 scripts/build-pages.py"""
from __future__ import annotations

import html
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "pages-src"
SITE_SEO_PATH = ROOT / "scripts" / "site-seo.json"

INCLUDE_RE = re.compile(r"^\s*<!--\s*@include\s+(.+?)\s*-->\s*$", re.MULTILINE)

# Исходник → сегмент пути (пусто = главная index.html в корне)
PAGE_SLUGS: dict[str, str] = {
    "index.src.html": "",
    "photoseparator.src.html": "fotoseparator",
    "privacy.src.html": "politika-konfidencialnosti",
    "agv.src.html": "agv",
    "manipulator.src.html": "robot-manipulyator",
    "svarochnyj-robot.src.html": "svarochnyj-robot",
    "svarochnyj-pozicioner.src.html": "svarochnyj-pozicioner",
    "svarochnaya-osnastka.src.html": "svarochnaya-osnastka",
    "mashinnoe-zrenie-inspection.src.html": "mashinnoe-zrenie/inspection",
    "mashinnoe-zrenie-codes.src.html": "mashinnoe-zrenie/codes",
    "mashinnoe-zrenie-edge.src.html": "mashinnoe-zrenie/edge",
    "mashinnoe-zrenie-motion.src.html": "mashinnoe-zrenie/motion",
    "mashinnoe-zrenie-speed.src.html": "mashinnoe-zrenie/speed",
    "mashinnoe-zrenie.src.html": "mashinnoe-zrenie",
    "manipulator-setup.src.html": "nastrojka-manipulyatorov",
    "contacts.src.html": "kontakty",
    "repair.src.html": "remont",
    "proektirovanie.src.html": "proektirovanie",
    "cases.src.html": "keysy",
    "komanda.src.html": "komanda",
    "case-vagon.src.html": "keysy/robotizirovannaya-svarka-stenki-vagona",
    "case-svarka.src.html": "keysy/robotizirovannaya-svarka-ramnyh-konstrukciy",
    "case-palletirovanie.src.html": "keysy/palletirovanie-meshkov",
    "case-stanok.src.html": "keysy/obsluzhivanie-stanka-chpu",
    "case-sortirovka.src.html": "keysy/opticheskaya-sortirovka",
    "case-logistika.src.html": "keysy/avtonomnaya-transportirovka-pallet",
    "case-fotoseparator.src.html": "keysy/razrabotka-fotoseparatora",
    "case-plata.src.html": "keysy/plata-upravleniya-robota",
    "case-kd.src.html": "keysy/kd-nestandartnogo-oborudovaniya",
    "case-trayb.src.html": "keysy/trayb-apparat-uchet-provoloki",
    "case-monitoring.src.html": "keysy/udalennyj-monitoring-oborudovaniya",
    "case-izmereniya.src.html": "keysy/avtomatizaciya-izmeritelnogo-oborudovaniya",
    "case-integraciya.src.html": "keysy/integraciya-promyshlennogo-oborudovaniya",
    "case-elektrika.src.html": "keysy/elektroshemy-i-shkafy-avtomatizacii",
}

# Старые плоские имена → слаг (редирект-заглушки в корне)
REDIRECT_STUBS: dict[str, str] = {
    "photoseparator.html": "fotoseparator",
    "privacy.html": "politika-konfidencialnosti",
    "agv.html": "agv",
    "manipulator.html": "robot-manipulyator",
    "svarochnyj-robot.html": "svarochnyj-robot",
    "contacts.html": "kontakty",
    "repair.html": "remont",
    "proektirovanie.html": "proektirovanie",
}

PAGE_ORDER: list[str] = [
    "index.src.html",
    "photoseparator.src.html",
    "privacy.src.html",
    "agv.src.html",
    "manipulator.src.html",
    "svarochnyj-robot.src.html",
    "svarochnyj-pozicioner.src.html",
    "svarochnaya-osnastka.src.html",
    "mashinnoe-zrenie-inspection.src.html",
    "mashinnoe-zrenie-codes.src.html",
    "mashinnoe-zrenie-edge.src.html",
    "mashinnoe-zrenie-motion.src.html",
    "mashinnoe-zrenie-speed.src.html",
    "mashinnoe-zrenie.src.html",
    "manipulator-setup.src.html",
    "contacts.src.html",
    "repair.src.html",
    "proektirovanie.src.html",
    "cases.src.html",
    "komanda.src.html",
    "case-vagon.src.html",
    "case-svarka.src.html",
    "case-palletirovanie.src.html",
    "case-stanok.src.html",
    "case-sortirovka.src.html",
    "case-logistika.src.html",
    "case-fotoseparator.src.html",
    "case-plata.src.html",
    "case-kd.src.html",
    "case-trayb.src.html",
    "case-monitoring.src.html",
    "case-izmereniya.src.html",
    "case-integraciya.src.html",
    "case-elektrika.src.html",
]

# priority, changefreq (sitemap)
SITEMAP_META: dict[str, tuple[str, str]] = {
    "index.src.html": ("1.0", "weekly"),
    "photoseparator.src.html": ("0.9", "monthly"),
    "agv.src.html": ("0.9", "monthly"),
    "manipulator.src.html": ("0.9", "monthly"),
    "svarochnyj-robot.src.html": ("0.9", "monthly"),
    "svarochnyj-pozicioner.src.html": ("0.9", "monthly"),
    "svarochnaya-osnastka.src.html": ("0.9", "monthly"),
    "mashinnoe-zrenie.src.html": ("0.9", "weekly"),
    "manipulator-setup.src.html": ("0.9", "monthly"),
    "repair.src.html": ("0.85", "monthly"),
    "proektirovanie.src.html": ("0.85", "monthly"),
    "contacts.src.html": ("0.8", "monthly"),
    "cases.src.html": ("0.8", "monthly"),
    "komanda.src.html": ("0.8", "monthly"),
    "case-vagon.src.html": ("0.75", "monthly"),
    "case-svarka.src.html": ("0.7", "monthly"),
    "case-palletirovanie.src.html": ("0.7", "monthly"),
    "case-stanok.src.html": ("0.7", "monthly"),
    "case-sortirovka.src.html": ("0.7", "monthly"),
    "case-logistika.src.html": ("0.7", "monthly"),
    "case-fotoseparator.src.html": ("0.7", "monthly"),
    "case-plata.src.html": ("0.7", "monthly"),
    "case-kd.src.html": ("0.7", "monthly"),
    "case-trayb.src.html": ("0.7", "monthly"),
    "case-monitoring.src.html": ("0.7", "monthly"),
    "case-izmereniya.src.html": ("0.7", "monthly"),
    "case-integraciya.src.html": ("0.7", "monthly"),
    "case-elektrika.src.html": ("0.7", "monthly"),
    "privacy.src.html": ("0.3", "yearly"),
}

PRODUCT_SRC: frozenset[str] = frozenset(
    {
        "photoseparator.src.html",
        "agv.src.html",
        "manipulator.src.html",
        "svarochnyj-robot.src.html",
        "svarochnyj-pozicioner.src.html",
        "svarochnaya-osnastka.src.html",
    }
)

# SEO: заголовок, описание, относительный путь к og:image (от корня сайта)
SEO_PAGE: dict[str, dict[str, str]] = {
    "index.src.html": {
        "SEO_TITLE": "Роботизация производства под ключ — проект, поставка, запуск",
        "SEO_DESCRIPTION": "Роботизируем производственные участки под ключ: расчёт окупаемости, проект, поставка робота, монтаж и запуск. Работаем по Беларуси и России.",
        "OG_IMAGE": "assets/images/lab-hero.webp",
        "BREADCRUMB_NAME": "Главная",
    },
    "photoseparator.src.html": {
        "SEO_TITLE": "Фотосепаратор — оптическая сортировка и отбраковка",
        "SEO_DESCRIPTION": (
            "Проектирование и производство оптических фотосепараторов, сортировка по компьютерному зрению. "
            "ООО «Промышленные роботы», Республика Беларусь."
        ),
        "OG_IMAGE": "assets/images/products/photoseparator/hero-apple-detection.webp",
        "BREADCRUMB_NAME": "Фотосепаратор",
    },
    "privacy.src.html": {
        "SEO_TITLE": "Политика конфиденциальности — ООО «Промышленные роботы»",
        "SEO_DESCRIPTION": "Порядок обработки персональных данных посетителей сайта ООО «Промышленные роботы», УНП 591043841, Гродно. Права субъекта и контакты.",
        "OG_IMAGE": "assets/images/lab-hero.webp",
        "BREADCRUMB_NAME": "Политика конфиденциальности",
    },
    "agv.src.html": {
        "SEO_TITLE": "Автономная рохля AGV — перевозка паллет без оператора",
        "SEO_DESCRIPTION": "Автономная рохля AGV для перевозки паллет на складе и производстве без оператора. Подбираем под объект, внедряем и обучаем персонал.",
        "OG_IMAGE": "assets/images/agv-rohly.webp",
        "BREADCRUMB_NAME": "Автономная рохля (AGV)",
    },
    "mashinnoe-zrenie-inspection.src.html": {"SEO_TITLE": "Контроль дефектов и сборки — MindVision MV-GE502C-T1V-C", "SEO_DESCRIPTION": "Проверить, на месте ли уплотнение, совпадает ли цвет крышки, нет ли скола на кромке. Снимок делаем в момент остановки детали.", "OG_IMAGE": "assets/vision/inspection.png", "BREADCRUMB_NAME": "Контроль дефектов и сборки"},
    "mashinnoe-zrenie-codes.src.html": {"SEO_TITLE": "Чтение Data Matrix и QR — Hikrobot MV-ID2013EMI-05-WBP-U", "SEO_DESCRIPTION": "Оператор подносит упаковку к считывателю. Прибор сам распознаёт код и передаёт результат по USB.", "OG_IMAGE": "assets/vision/codes.png", "BREADCRUMB_NAME": "Чтение Data Matrix и QR"},
    "mashinnoe-zrenie-edge.src.html": {"SEO_TITLE": "Своё ПО внутри камеры — MindVision MV-ITAE501GC-T-4G64G", "SEO_DESCRIPTION": "Установить собственное приложение прямо на станке и передавать в контроллер результат проверки без отдельного компьютера.", "OG_IMAGE": "assets/vision/edge.png", "BREADCRUMB_NAME": "Своё ПО внутри камеры"},
    "mashinnoe-zrenie-motion.src.html": {"SEO_TITLE": "Детали на конвейере и наведение робота — MindVision MV-GE501GM", "SEO_DESCRIPTION": "Определить положение и угол плоской детали на ленте. Глобальный затвор фиксирует все строки одновременно. Короткая выдержка и свет помогают убрать смаз.", "OG_IMAGE": "assets/vision/motion.png", "BREADCRUMB_NAME": "Детали на конвейере и наведение робота"},
    "mashinnoe-zrenie-speed.src.html": {"SEO_TITLE": "Скоростная съёмка механизмов — MindVision MV-SUA134GM", "SEO_DESCRIPTION": "Разобрать по кадрам сбой подачи или момент срабатывания захвата. При максимальной частоте между снимками проходит около 4,7 мс.", "OG_IMAGE": "assets/vision/speed.png", "BREADCRUMB_NAME": "Скоростная съёмка механизмов"},
    "mashinnoe-zrenie.src.html": {"SEO_TITLE": "Камеры машинного зрения MindVision и Hikrobot для производства", "SEO_DESCRIPTION": "Подбор и поставка промышленных камер, объективов и подсветки в Беларусь и Россию. Цены с доставкой, технические характеристики и внедрение на производстве.", "OG_IMAGE": "assets/images/vision/hero-camera-conveyor.webp", "BREADCRUMB_NAME": "Камеры машинного зрения MindVision и Hikrobot"},
    "manipulator.src.html": {
        "SEO_TITLE": "Промышленный робот-манипулятор — подбор и внедрение",
        "SEO_DESCRIPTION": "Подбор и внедрение промышленных роботов-манипуляторов под задачу: до 150 кг, 6 осей. Проект, поставка, монтаж и запуск под ключ.",
        "OG_IMAGE": "assets/images/progress-1-robot.png",
        "BREADCRUMB_NAME": "Роботы-манипуляторы",
    },
    "svarochnyj-robot.src.html": {
        "SEO_TITLE": "Роботизированная сварка под ключ — сварочный комплекс",
        "SEO_DESCRIPTION": (
            "Сварочный робот-манипулятор Прогресс-1: 6 осей, 150 кг, вылет 3100 мм, "
            "MIG/MAG, TIG, лазерная сварка. Комплекс под ключ. Поставки по РБ и РФ."
        ),
        "OG_IMAGE": "assets/images/progress-1-welding.png",
        "BREADCRUMB_NAME": "Сварочный робот Прогресс-1",
    },
    "svarochnyj-pozicioner.src.html": {
        "SEO_TITLE": "Сварочный позиционер и вращатель — расчёт и изготовление под изделие",
        "SEO_DESCRIPTION": (
            "Сварочные позиционеры, вращатели, роликоопоры и кантователи под ваше изделие: "
            "расчёт момента, проект, изготовление и стыковка с роботом. Поставки по РБ и РФ."
        ),
        "OG_IMAGE": "assets/images/osnastka/yacheyka-robot-pozicioner.webp",
        "BREADCRUMB_NAME": "Сварочные позиционеры",
    },
    "svarochnaya-osnastka.src.html": {
        "SEO_TITLE": "Сварочная оснастка и кондукторы — проект и изготовление",
        "SEO_DESCRIPTION": (
            "Сборочно-сварочные кондукторы, стенды, столы и приспособления под ваш узел: "
            "схема базирования, конструкторская документация, изготовление. РБ и РФ."
        ),
        "OG_IMAGE": "assets/images/osnastka/konduktor-s-prizhimami.webp",
        "BREADCRUMB_NAME": "Сварочная оснастка",
    },
    "manipulator-setup.src.html": {
        "SEO_TITLE": "Настройка и программирование промышленных роботов",
        "SEO_DESCRIPTION": "Установка, настройка и программирование промышленных роботов FANUC, KUKA, ABB, UR. Выезд инженера, отладка цикла, обучение операторов.",
        "OG_IMAGE": "assets/images/manipulator-setup-welding.webp",
        "BREADCRUMB_NAME": "Настройка манипуляторов",
    },
    "contacts.src.html": {
        "SEO_TITLE": "Контакты и реквизиты — ООО «Промышленные роботы», Гродно",
        "SEO_DESCRIPTION": (
            "Контакты ООО «Промышленные роботы»: адрес в Гродно, реквизиты, телефон, email, мессенджеры и форма обратной связи. "
            "Работаем с предприятиями Беларуси и России."
        ),
        "OG_IMAGE": "assets/images/lab-hero.webp",
        "BREADCRUMB_NAME": "Контакты",
    },
    "repair.src.html": {
        "SEO_TITLE": "Ремонт и модернизация промышленного оборудования",
        "SEO_DESCRIPTION": (
            "Ремонт станков, электроники, выезд по области. Выезд и диагностика — от 2 500 ₽ (90 BYN), остальное по смете "
            "после осмотра. Звоните — обсудим."
        ),
        "OG_IMAGE": "assets/images/repair/repair-welding.webp",
        "BREADCRUMB_NAME": "Ремонт оборудования",
    },
    "proektirovanie.src.html": {
        "SEO_TITLE": "Инженерное проектирование и конструкторская документация",
        "SEO_DESCRIPTION": (
            "Инжиниринговые услуги: 3D проектирование, конструкторская документация по ЕСКД, рабочие чертежи. "
            "Промышленное проектирование узлов. Работаем по РБ и РФ."
        ),
        "OG_IMAGE": "assets/images/concept.jpg",
        "BREADCRUMB_NAME": "Инженерное проектирование",
    },
    "cases.src.html": {
        "SEO_TITLE": "Кейсы роботизации — операции, которые мы автоматизировали",
        "SEO_DESCRIPTION": "Кейсы с производств: линия сварки стенки вагона, рамные конструкции, паллетирование, станок с ЧПУ, сортировка, логистика, разработка оборудования.",
        "OG_IMAGE": "assets/images/cases/vagon/card.webp",
        "BREADCRUMB_NAME": "Кейсы",
    },
    "case-vagon.src.html": {
        "SEO_TITLE": "Кейс: линия сварки стенки вагона — 4 ячейки, 8 роботов",
        "SEO_DESCRIPTION": (
            "Автоматическая линия сварки стенки вагона: рольганг, распознавание детали, перекладчик, "
            "4 ячейки с роботами FANUC и поворотными столами. Видео с площадки."
        ),
        "OG_IMAGE": "assets/images/cases/vagon/card.webp",
        "BREADCRUMB_NAME": "Сварка стенки вагона",
    },
    "komanda.src.html": {
        "SEO_TITLE": "Команда инженеров — резюме специалистов по роботизации",
        "SEO_DESCRIPTION": (
            "Примеры резюме инженеров ООО «Промышленные роботы»: сварочные РТК, пусконаладка, "
            "АСУ ТП, машинное зрение и разработка. Оцените уровень команды до старта проекта."
        ),
        "OG_IMAGE": "assets/images/lab-hero.webp",
        "BREADCRUMB_NAME": "Команда",
    },
    "case-svarka.src.html": {
        "SEO_TITLE": "Кейс: роботизированная сварка рамных конструкций",
        "SEO_DESCRIPTION": "Как мы заменили ручную сварку рамной конструкции роботизированной ячейкой с позиционером: обследование участка, проект, программирование и запуск.",
        "OG_IMAGE": "assets/images/doka/doka-welding-part.webp",
        "BREADCRUMB_NAME": "Сварка рамных конструкций",
    },
    "case-palletirovanie.src.html": {
        "SEO_TITLE": "Кейс: роботизированное паллетирование мешков на линии",
        "SEO_DESCRIPTION": "Как мы заменили ручную укладку мешков роботом с клещевым захватом: разработка захвата под мягкий груз и параметрическая схема укладки под форматы.",
        "OG_IMAGE": "assets/images/stock-pd/palletizing-line.webp",
        "BREADCRUMB_NAME": "Паллетирование мешков",
    },
    "case-stanok.src.html": {
        "SEO_TITLE": "Кейс: робот на загрузке и выгрузке станка с ЧПУ",
        "SEO_DESCRIPTION": "Как мы убрали простой обрабатывающего центра между циклами: робот на загрузке-выгрузке, накопитель заготовок и стыковка с системой управления станка.",
        "OG_IMAGE": "assets/images/doka/doka-machine-tending.webp",
        "BREADCRUMB_NAME": "Обслуживание станка с ЧПУ",
    },
    "case-sortirovka.src.html": {
        "SEO_TITLE": "Кейс: оптическая сортировка и отбраковка на линии",
        "SEO_DESCRIPTION": "Как мы закрыли ручной выборочный контроль системой технического зрения: своя камера, алгоритмы распознавания и плата управления, отсев без остановки линии.",
        "OG_IMAGE": "assets/images/cases/sortirovka-card.webp",
        "BREADCRUMB_NAME": "Оптическая сортировка",
    },
    "case-logistika.src.html": {
        "SEO_TITLE": "Кейс: автономная транспортировка паллет по складу",
        "SEO_DESCRIPTION": "Как мы автоматизировали повторяющийся маршрут перевозки паллет автономной тележкой, связали её с учётной системой и оставили ручной режим на нештатное.",
        "OG_IMAGE": "assets/images/agv-real/agv-fleet-hall.webp",
        "BREADCRUMB_NAME": "Транспортировка паллет",
    },
    "case-fotoseparator.src.html": {
        "SEO_TITLE": "Кейс: разработка фотосепаратора от эскиза до прототипа",
        "SEO_DESCRIPTION": "Как мы спроектировали фотосепаратор под продукцию заказчика: камера, алгоритмы компьютерного зрения, платы управления и прототип за три месяца.",
        "OG_IMAGE": "assets/images/cases/fotoseparator-card.webp",
        "BREADCRUMB_NAME": "Разработка фотосепаратора",
    },
    "case-plata.src.html": {
        "SEO_TITLE": "Кейс: плата управления и связи промышленного робота",
        "SEO_DESCRIPTION": "Как мы разработали плату ввода-вывода для промышленного робота: клеммные зоны, интерфейсы для ПЛК и полевой проводки, серийный образец за месяц.",
        "OG_IMAGE": "assets/images/pcb-board.webp",
        "BREADCRUMB_NAME": "Плата управления робота",
    },
    "case-kd.src.html": {
        "SEO_TITLE": "Кейс: КД и 3D-модели нестандартного оборудования",
        "SEO_DESCRIPTION": (
            "Проектирование специализированных механизмов: 3D-модели, сборочные чертежи, "
            "спецификации и полный комплект конструкторской документации для изготовления."
        ),
        "OG_IMAGE": "assets/images/custom-equipment-1.jpeg",
        "BREADCRUMB_NAME": "КД нестандартного оборудования",
    },
    "case-trayb.src.html": {
        "SEO_TITLE": "Кейс: трайб-аппарат — учёт проволоки со стана",
        "SEO_DESCRIPTION": (
            "Разработали и поставили трайб-аппарат для учёта проволоки со стана: конструкторская документация, "
            "мерный узел с пневмоприжимом, контроллер. С видео."
        ),
        "OG_IMAGE": "assets/images/cases/trayb/trayb-card.webp",
        "BREADCRUMB_NAME": "Трайб-аппарат: учёт проволоки",
    },
    "case-monitoring.src.html": {
        "SEO_TITLE": "Кейс: удалённый мониторинг промышленного оборудования",
        "SEO_DESCRIPTION": (
            "Система централизованного мониторинга удалённых установок: телеметрия с ПЛК по Modbus, VPN-доступ, "
            "отчёты и разграничение прав. Python/FastAPI, React, SQL."
        ),
        "OG_IMAGE": "assets/images/cases/asu/cover-monitoring.webp",
        "BREADCRUMB_NAME": "Удалённый мониторинг оборудования",
    },
    "case-izmereniya.src.html": {
        "SEO_TITLE": "Кейс: автоматизация измерительного оборудования",
        "SEO_DESCRIPTION": (
            "ПО ПЛК для измерительных установок: обработка сигналов датчиков, калибровочные зависимости, "
            "расчёт технологических параметров, пусконаладка на объекте."
        ),
        "OG_IMAGE": "assets/images/cases/asu/cover-izmereniya.webp",
        "BREADCRUMB_NAME": "Автоматизация измерений",
    },
    "case-integraciya.src.html": {
        "SEO_TITLE": "Кейс: интеграция промышленного оборудования в АСУ",
        "SEO_DESCRIPTION": (
            "Подключение датчиков, расходомеров и частотных преобразователей к системам автоматизации: "
            "настройка интерфейсов, диагностика RS-485/Modbus, алгоритмы защиты."
        ),
        "OG_IMAGE": "assets/images/cases/asu/cover-integraciya.webp",
        "BREADCRUMB_NAME": "Интеграция оборудования",
    },
    "case-elektrika.src.html": {
        "SEO_TITLE": "Кейс: электросхемы и шкафы автоматизации в EPLAN",
        "SEO_DESCRIPTION": (
            "Электротехническая часть проектов автоматизации: принципиальные схемы и схемы подключения в EPLAN, "
            "шкафы автоматизации, сопровождение сборки и ПНР."
        ),
        "OG_IMAGE": "assets/images/cases/asu/card-elektrika.webp",
        "BREADCRUMB_NAME": "Схемы и шкафы автоматизации",
    },
}


def load_site_seo() -> dict[str, Any]:
    if not SITE_SEO_PATH.is_file():
        return {
            "site_origin": "https://promroboty.by",
            "base_path": "",
            "og_locale": "ru_BY",
            "site_name": "ООО «Промышленные роботы»",
            "default_og_image": "assets/images/lab-hero.webp",
            "theme_color": "#00327d",
        }
    return json.loads(SITE_SEO_PATH.read_text(encoding="utf-8"))


def normalize_base_path(raw: str | None) -> str:
    s = (raw or "").strip()
    if not s:
        return ""
    s = s.strip("/")
    return "/" + s if s else ""


def page_path(base_path: str, slug: str) -> str:
    """Путь от корня сайта: /, /repo/, /fotoseparator/, /repo/fotoseparator/."""
    bp = normalize_base_path(base_path)
    slug = (slug or "").strip().strip("/")
    if not slug:
        return f"{bp}/" if bp else "/"
    if not bp:
        return f"/{slug}/"
    return f"{bp}/{slug}/"


def canonical_url(site_origin: str, base_path: str, slug: str) -> str:
    """Абсолютный canonical для страницы."""
    origin = site_origin.rstrip("/")
    bp = normalize_base_path(base_path)
    slug = (slug or "").strip().strip("/")
    if not slug:
        return f"{origin}{bp}/" if bp else f"{origin}/"
    if not bp:
        return f"{origin}/{slug}/"
    return f"{origin}{bp}/{slug}/"


def absolute_asset_url(site_origin: str, base_path: str, rel: str) -> str:
    rel = rel.strip().lstrip("/")
    origin = site_origin.rstrip("/")
    bp = normalize_base_path(base_path)
    if not bp:
        return f"{origin}/{rel}"
    return f"{origin}{bp}/{rel}"


def out_relative_path(src_name: str) -> Path:
    slug = PAGE_SLUGS[src_name]
    if not slug:
        return Path("index.html")
    return Path(slug) / "index.html"


def site_root_prefix(base_path: str) -> str:
    """Префикс для шаблонов: '' или '/industrial-robots' → {{SITE_ROOT_PREFIX}}/assets/..."""
    return normalize_base_path(base_path)


def json_ld_script(data: dict[str, Any]) -> str:
    return '<script type="application/ld+json">\n' + json.dumps(data, ensure_ascii=False) + "\n</script>"


def json_ld_organization(site_origin: str, base_path: str) -> str:
    home = canonical_url(site_origin, base_path, "")
    data = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": "ООО «Промышленные роботы»",
        "url": home,
        "logo": absolute_asset_url(site_origin, base_path, "apple-touch-icon.png"),
        "telephone": "+375255092206",
        "email": "info@promroboty.by",
        "address": {
            "@type": "PostalAddress",
            "streetAddress": "ул. Коммунальная, 32А",
            "addressLocality": "Гродно",
            "addressCountry": "BY",
        },
    }
    return json.dumps(data, ensure_ascii=False)


def json_ld_local_business(site_origin: str, base_path: str) -> str:
    home_img = absolute_asset_url(site_origin, base_path, "assets/images/lab-hero.webp")
    contacts = canonical_url(site_origin, base_path, "kontakty")
    data = {
        "@context": "https://schema.org",
        "@type": "LocalBusiness",
        "name": "ООО «Промышленные роботы»",
        "image": home_img,
        "telephone": "+375255092206",
        "email": "info@promroboty.by",
        "url": contacts,
        "address": {
            "@type": "PostalAddress",
            "streetAddress": "ул. Коммунальная, 32А",
            "addressLocality": "Гродно",
            "addressCountry": "BY",
        },
    }
    return json.dumps(data, ensure_ascii=False)


def build_breadcrumb_ld(site_origin: str, base_path: str, src_name: str) -> dict[str, Any]:
    seo = SEO_PAGE[src_name]
    name = seo.get("BREADCRUMB_NAME", seo["SEO_TITLE"].split("|")[0].strip())
    home = canonical_url(site_origin, base_path, "")
    products_url = f"{home}#solutions"
    items: list[dict[str, Any]] = [
        {"@type": "ListItem", "position": 1, "name": "Главная", "item": home},
    ]
    if src_name in PRODUCT_SRC:
        items.append({"@type": "ListItem", "position": 2, "name": "Продукты", "item": products_url})
        items.append(
            {
                "@type": "ListItem",
                "position": 3,
                "name": name,
                "item": canonical_url(site_origin, base_path, PAGE_SLUGS[src_name]),
            }
        )
    else:
        items.append(
            {
                "@type": "ListItem",
                "position": 2,
                "name": name,
                "item": canonical_url(site_origin, base_path, PAGE_SLUGS[src_name]),
            }
        )
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}


def build_webpage_ld(site_origin: str, base_path: str, src_name: str, site_name: str) -> dict[str, Any]:
    seo = SEO_PAGE[src_name]
    cid = canonical_url(site_origin, base_path, PAGE_SLUGS[src_name])
    home = canonical_url(site_origin, base_path, "")
    return {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": seo["SEO_TITLE"].split("|")[0].strip(),
        "description": seo["SEO_DESCRIPTION"],
        "url": cid,
        "isPartOf": {"@type": "WebSite", "name": site_name, "url": home},
    }


def build_product_or_service_ld(site_origin: str, base_path: str, src_name: str, site_name: str) -> dict[str, Any] | None:
    if src_name in ("repair.src.html", "manipulator-setup.src.html", "proektirovanie.src.html"):
        seo = SEO_PAGE[src_name]
        cid = canonical_url(site_origin, base_path, PAGE_SLUGS[src_name])
        home = canonical_url(site_origin, base_path, "")
        return {
            "@context": "https://schema.org",
            "@type": "Service",
            "name": seo.get("BREADCRUMB_NAME", "Услуга"),
            "description": seo["SEO_DESCRIPTION"],
            "url": cid,
            "provider": {"@type": "Organization", "name": site_name, "url": home},
        }
    if src_name in PRODUCT_SRC:
        seo = SEO_PAGE[src_name]
        cid = canonical_url(site_origin, base_path, PAGE_SLUGS[src_name])
        home = canonical_url(site_origin, base_path, "")
        og_rel = seo.get("OG_IMAGE", "")
        image_url = f"{site_origin.rstrip('/')}/{og_rel.lstrip('/')}" if og_rel else None
        product: dict = {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": seo.get("BREADCRUMB_NAME", seo["SEO_TITLE"].split("|")[0].strip()),
            "description": seo["SEO_DESCRIPTION"],
            "url": cid,
            "brand": {"@type": "Brand", "name": site_name},
            "manufacturer": {"@type": "Organization", "name": site_name, "url": home},
        }
        if image_url:
            product["image"] = image_url
        return product
    return None


def build_json_ld_extra_html(site_origin: str, base_path: str, src_name: str, site_name: str) -> str:
    if src_name == "index.src.html":
        return ""
    parts: list[str] = []
    parts.append(json_ld_script(build_breadcrumb_ld(site_origin, base_path, src_name)))
    parts.append(json_ld_script(build_webpage_ld(site_origin, base_path, src_name, site_name)))
    ps = build_product_or_service_ld(site_origin, base_path, src_name, site_name)
    if ps:
        parts.append(json_ld_script(ps))
    return "\n".join(parts)


def build_page_vars(src_name: str) -> dict[str, str]:
    cfg = load_site_seo()
    base_path = normalize_base_path(str(cfg.get("base_path", "")))
    bp = base_path

    def po(slug: str) -> str:
        return page_path(bp, slug)

    home_path = po("")
    contacts_path = po("kontakty")

    if src_name == "contacts.src.html":
        cta_contacts = "#contacts"
    else:
        cta_contacts = f"{contacts_path}#contacts"

    brand_cls_static = (
        "headline min-w-0 flex-1 pr-1 text-sm leading-snug break-words font-bold uppercase "
        "tracking-tight text-slate-900 sm:text-xl sm:tracking-tighter "
        "xl:flex-none xl:shrink-0 xl:whitespace-nowrap xl:text-base 2xl:text-lg"
    )
    brand_cls_link = brand_cls_static + " hover:text-[#00327d] transition-colors"
    if src_name == "index.src.html":
        header_brand_html = (
            f'<span class="{brand_cls_static}">'
            f'<span class="hidden 2xl:inline">ООО </span>«Промышленные роботы»</span>'
        )
    else:
        header_brand_html = (
            f'<a class="{brand_cls_link}" href="{html.escape(home_path, quote=True)}">'
            f'<span class="hidden 2xl:inline">ООО </span>«Промышленные роботы»</a>'
        )

    return {
        "SITE_ROOT_PREFIX": site_root_prefix(bp),
        "HOME_PATH": home_path,
        "HOME_HREF": home_path,
        "HEADER_BRAND_HTML": header_brand_html,
        "PHOTO_PRODUCT_HREF": po("fotoseparator"),
        "AGV_PRODUCT_HREF": po("agv"),
        "VISION_PRODUCT_HREF": po("mashinnoe-zrenie"),
        "MANIPULATOR_PRODUCT_HREF": po("robot-manipulyator"),
        "WELDING_ROBOT_HREF": po("svarochnyj-robot"),
        "WELDING_POSITIONER_HREF": po("svarochnyj-pozicioner"),
        "WELDING_TOOLING_HREF": po("svarochnaya-osnastka"),
        "MANIPULATOR_SETUP_HREF": po("nastrojka-manipulyatorov"),
        "REPAIR_SERVICE_HREF": po("remont"),
        "ENGINEERING_DESIGN_HREF": po("proektirovanie"),
        "CASES_INDEX_HREF": po("keysy"),
        "TEAM_PAGE_HREF": po("komanda"),
        "CASE_VAGON_HREF": po("keysy/robotizirovannaya-svarka-stenki-vagona"),
        "CASE_0_HREF": po("keysy/robotizirovannaya-svarka-ramnyh-konstrukciy"),
        "CASE_1_HREF": po("keysy/palletirovanie-meshkov"),
        "CASE_2_HREF": po("keysy/obsluzhivanie-stanka-chpu"),
        "CASE_3_HREF": po("keysy/opticheskaya-sortirovka"),
        "CASE_4_HREF": po("keysy/avtonomnaya-transportirovka-pallet"),
        "CASE_5_HREF": po("keysy/razrabotka-fotoseparatora"),
        "CASE_6_HREF": po("keysy/plata-upravleniya-robota"),
        "CASE_KD_HREF": po("keysy/kd-nestandartnogo-oborudovaniya"),
        "CASE_TRAYB_HREF": po("keysy/trayb-apparat-uchet-provoloki"),
        "CASE_MON_HREF": po("keysy/udalennyj-monitoring-oborudovaniya"),
        "CASE_IZM_HREF": po("keysy/avtomatizaciya-izmeritelnogo-oborudovaniya"),
        "CASE_INT_HREF": po("keysy/integraciya-promyshlennogo-oborudovaniya"),
        "CASE_ELEK_HREF": po("keysy/elektroshemy-i-shkafy-avtomatizacii"),
        "CONTACTS_PAGE_HREF": contacts_path,
        "PRIVACY_PAGE_HREF": po("politika-konfidencialnosti"),
        "CTA_CONTACTS_HREF": cta_contacts,
        "PHONE_TEL_HREF": "tel:+375255092206",
        "TELEGRAM_HREF": "https://t.me/+375255092206",
        "EMAIL_ADDRESS": "info@promroboty.by",
        "EMAIL_MAILTO_HREF": "mailto:info@promroboty.by",
    }


def merge_seo_vars(src_name: str, base: dict[str, str]) -> dict[str, str]:
    cfg = load_site_seo()
    site_origin = str(cfg.get("site_origin", "https://promroboty.by")).rstrip("/")
    base_path = normalize_base_path(str(cfg.get("base_path", "")))
    site_name = str(cfg.get("site_name", "ООО «Промышленные роботы»"))

    canonical = canonical_url(site_origin, base_path, PAGE_SLUGS[src_name])
    seo = SEO_PAGE[src_name]
    og_rel = seo.get("OG_IMAGE") or str(cfg.get("default_og_image", "assets/images/lab-hero.webp"))
    og_full = absolute_asset_url(site_origin, base_path, og_rel)

    merged = dict(base)
    merged["SITE_ORIGIN"] = site_origin
    merged["CANONICAL_URL"] = canonical
    merged["SEO_SITE_NAME"] = html.escape(site_name, quote=True)
    raw_title = seo["SEO_TITLE"]
    raw_desc = seo["SEO_DESCRIPTION"]
    merged["SEO_TITLE"] = html.escape(raw_title, quote=False)
    merged["SEO_TITLE_META"] = html.escape(raw_title, quote=True)
    merged["SEO_DESCRIPTION"] = html.escape(raw_desc, quote=True)
    merged["OG_IMAGE_FULL_URL"] = og_full
    merged["OG_LOCALE"] = str(cfg.get("og_locale", "ru_BY"))
    merged["THEME_COLOR"] = str(cfg.get("theme_color", "#00327d"))

    if src_name == "index.src.html":
        merged["JSON_LD_ORG"] = json_ld_organization(site_origin, base_path)
    else:
        merged["JSON_LD_ORG"] = ""

    if src_name == "contacts.src.html":
        merged["JSON_LD_LOCAL"] = json_ld_local_business(site_origin, base_path)
    else:
        merged["JSON_LD_LOCAL"] = ""

    merged["JSON_LD_EXTRA_HTML"] = build_json_ld_extra_html(site_origin, base_path, src_name, site_name)

    return merged


def read_partial(rel_path: str) -> str:
    path = ROOT / rel_path.strip()
    if not path.is_file():
        raise FileNotFoundError(path)
    return path.read_text(encoding="utf-8")


def expand_includes(text: str) -> str:
    def repl(m: re.Match[str]) -> str:
        return read_partial(m.group(1).strip())

    prev = None
    while prev != text:
        prev = text
        text = INCLUDE_RE.sub(repl, text)
    return text


def apply_vars(text: str, vars_map: dict[str, str]) -> str:
    for key, val in vars_map.items():
        text = text.replace("{{" + key + "}}", val)
    if "{{" in text and "}}" in text:
        remaining = set(re.findall(r"\{\{(\w+)\}\}", text))
        if remaining:
            print(f"Предупреждение: не подставлены плейсхолдеры: {remaining}", file=sys.stderr)
    return text


def write_robots_and_sitemap(site_origin: str, base_path: str) -> None:
    bp = normalize_base_path(base_path)
    origin = site_origin.rstrip("/")
    sitemap_loc = f"{origin}{bp}/sitemap.xml" if bp else f"{origin}/sitemap.xml"
    robots = (
        "User-agent: *\n"
        "Allow: /\n\n"
        "# Build sources and internal tools — not for indexing\n"
        "Disallow: /pages-src/\n"
        "Disallow: /partials/\n"
        "Disallow: /scripts/\n"
        "Disallow: /team-src/\n"
        "Disallow: /.cursor/\n"
        "Disallow: /.agents/\n"
        "Disallow: /audit-output/\n\n"
        f"Sitemap: {sitemap_loc}\n"
    )
    (ROOT / "robots.txt").write_text(robots, encoding="utf-8")

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for src_name in PAGE_ORDER:
        loc = canonical_url(site_origin, base_path, PAGE_SLUGS[src_name])
        pr, ch = SITEMAP_META.get(src_name, ("0.5", "monthly"))
        lines.append("  <url>")
        lines.append(f"    <loc>{xml_escape(loc)}</loc>")
        lines.append(f"    <lastmod>{today}</lastmod>")
        lines.append(f"    <changefreq>{ch}</changefreq>")
        lines.append(f"    <priority>{pr}</priority>")
        lines.append("  </url>")
    lines.append("</urlset>")
    lines.append("")
    (ROOT / "sitemap.xml").write_text("\n".join(lines), encoding="utf-8")
    print(f"OK {ROOT / 'robots.txt'}")
    print(f"OK {ROOT / 'sitemap.xml'}")


def redirect_stub_html(site_origin: str, base_path: str, slug: str) -> str:
    target = canonical_url(site_origin, base_path, slug)
    rel = page_path(base_path, slug)
    rel_js = json.dumps(rel, ensure_ascii=False)
    gtag = read_partial("partials/gtag.html")
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8"/>
{gtag}<link rel="canonical" href="{html.escape(target, quote=True)}"/>
<meta http-equiv="refresh" content="0;url={html.escape(rel, quote=True)}"/>
<title>Перенаправление</title>
<script>location.replace({rel_js});</script>
</head>
<body><p><a href="{html.escape(rel, quote=True)}">Перейти на новый адрес</a></p></body>
</html>
"""


def write_redirect_stubs(site_origin: str, base_path: str) -> None:
    for fname, slug in REDIRECT_STUBS.items():
        out = ROOT / fname
        out.write_text(redirect_stub_html(site_origin, base_path, slug), encoding="utf-8")
        print(f"OK redirect {out.relative_to(ROOT)}")


def build_one(src_name: str) -> None:
    src_path = SRC / src_name
    if not src_path.is_file():
        print(f"Пропуск: нет {src_path}", file=sys.stderr)
        return
    vars_map = build_page_vars(src_name)
    merged = merge_seo_vars(src_name, vars_map)
    text = src_path.read_text(encoding="utf-8")
    text = expand_includes(text)
    text = apply_vars(text, merged)
    rel = out_relative_path(src_name)
    out_path = ROOT / rel
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(text, encoding="utf-8")
    print(f"OK {out_path.relative_to(ROOT)}")


def main() -> None:
    if not SRC.is_dir():
        print(f"Создайте каталог {SRC}", file=sys.stderr)
        sys.exit(1)
    cfg = load_site_seo()
    site_origin = str(cfg.get("site_origin", "https://promroboty.by"))
    base_path = normalize_base_path(str(cfg.get("base_path", "")))
    for src_name in PAGE_ORDER:
        build_one(src_name)
    write_redirect_stubs(site_origin, base_path)
    write_robots_and_sitemap(site_origin, base_path)


if __name__ == "__main__":
    main()
