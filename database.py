import sqlite3
import hashlib
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "sirdaryo24.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def init_db(force_reseed=False):
    conn = get_db()
    cursor = conn.cursor()
    
    if force_reseed:
        cursor.execute("DROP TABLE IF EXISTS categories")
        cursor.execute("DROP TABLE IF EXISTS news")
        cursor.execute("DROP TABLE IF EXISTS messages")
        cursor.execute("DROP TABLE IF EXISTS settings")
        cursor.execute("DROP TABLE IF EXISTS users")

    # Categories table (Multilingual: uz and ru)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name_uz TEXT NOT NULL,
        name_ru TEXT NOT NULL,
        slug TEXT UNIQUE NOT NULL
    )
    """)

    # News table (Multilingual: uz and ru)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS news (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        slug TEXT,
        category_id INTEGER,
        title_uz TEXT NOT NULL,
        title_ru TEXT NOT NULL,
        description_uz TEXT,
        description_ru TEXT,
        content_uz TEXT,
        content_ru TEXT,
        important_text_uz TEXT,
        important_text_ru TEXT,
        quote_text_uz TEXT,
        quote_text_ru TEXT,
        image_url TEXT,
        is_top INTEGER DEFAULT 0,
        is_popular INTEGER DEFAULT 0,
        views_count INTEGER DEFAULT 0,
        tags TEXT,
        created_at TEXT,
        FOREIGN KEY (category_id) REFERENCES categories (id) ON DELETE SET NULL
    )
    """)

    # Messages table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT,
        phone TEXT,
        subject TEXT,
        message TEXT NOT NULL,
        file_url TEXT,
        created_at TEXT,
        is_read INTEGER DEFAULT 0
    )
    """)

    # Settings table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT
    )
    """)

    # Users table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL
    )
    """)

    # Article views log (for 24-hour view statistics)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS article_views (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        news_id INTEGER NOT NULL,
        visitor_ip TEXT,
        viewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (news_id) REFERENCES news (id) ON DELETE CASCADE
    )
    """)

    conn.commit()
    conn.close()

    seed_initial_data()

def seed_initial_data():
    conn = get_db()
    cursor = conn.cursor()

    # Check categories
    cursor.execute("SELECT COUNT(*) FROM categories")
    if cursor.fetchone()[0] == 0:
        default_categories = [
            ("O‘zbekiston", "Узбекистан", "uzbekistan"),
            ("Jahon", "Мир", "world"),
            ("Iqtisodiyot", "Экономика", "economy"),
            ("Siyosat", "Политика", "politics"),
            ("Jamiyat", "Общество", "society"),
            ("Texnologiyalar", "Технологии", "technology"),
            ("Sport", "Спорт", "sport"),
            ("Madaniyat", "Культура", "culture"),
            ("Hodisalar", "Происшествия", "incidents"),
            ("Turizm", "Туризм", "tourism")
        ]
        cursor.executemany("INSERT INTO categories (name_uz, name_ru, slug) VALUES (?, ?, ?)", default_categories)

    # Check settings
    cursor.execute("SELECT COUNT(*) FROM settings")
    if cursor.fetchone()[0] == 0:
        default_settings = [
            ("currency_usd", "12820.50"),
            ("currency_rub", "137.40"),
            ("currency_eur", "13910.00"),
            ("telegram_link", "https://t.me/sirdaryo24"),
            ("phone", "+998 67 225-00-00"),
            ("email", "info@sirdaryoliklar24.uz"),
            ("stats_title_ru", "Коронавирус COVID-19 в Узбекистане"),
            ("stats_title_uz", "O‘zbekistonda Koronavirus COVID-19"),
            ("stats_infected", "3000"),
            ("stats_recovered", "2438"),
            ("stats_died", "12")
        ]
        cursor.executemany("INSERT INTO settings (key, value) VALUES (?, ?)", default_settings)

    # Check admin user
    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", 
                       ("admin", hash_password("admin123")))

    # Check news
    cursor.execute("SELECT COUNT(*) FROM news")
    if cursor.fetchone()[0] == 0:
        cursor.execute("SELECT id, slug FROM categories")
        cat_map = {row["slug"]: row["id"] for row in cursor.fetchall()}

        sample_news = [
            {
                "slug": "mirziyoev-sardoba-vodohranilishe",
                "category_id": cat_map.get("uzbekistan", 1),
                "title_ru": "Мирзиёев рассказал, зачем было построено Сардобинское водохранилище",
                "title_uz": "Mirziyoyev Sardoba suv ombori nima maqsadda qurilganini tushuntirib berdi",
                "description_ru": "Президент Узбекистана Шавкат Мирзиёев разъяснил цели и предпосылки строительства Сардобинского водохранилища.",
                "description_uz": "O‘zbekiston Prezidenti Shavkat Mirziyoyev Sardoba suv ombori qurilishi sabablari va maqsadlarini ma’lum qildi.",
                "important_text_ru": "Водохранилище было построено для стабильного водоснабжения сельскохозяйственных угодий Сырдарьинской и Джизакской областей.",
                "important_text_uz": "Suv ombori Sirdaryo va Jizzax viloyatlaridagi qishloq xo‘jaligi yerlarini barqaror suv bilan ta’minlash uchun barpo etilgan.",
                "content_ru": "<p>Президент Узбекистана Шавкат Мирзиёев на встрече с активом Сырдарьинской области подробно остановился на истории и назначении Сардобинского водохранилища.</p><p>Глава государства отметил, что реализация этого проекта была необходима для предотвращения засухи и обеспечения продовольственной безопасности регионов.</p>",
                "content_uz": "<p>O‘zbekiston Prezidenti Shavkat Mirziyoyev Sirdaryo viloyati faollari bilan uchrashuvda Sardoba suv omborining tarixi va vazifasiga batafsil to‘xtaldi.</p><p>Davlat rahbari ushbu loyiha qurg‘oqchilikning oldini olish va hududlar oziq-ovqat xavfsizligini ta’minlash uchun zarur bo‘lganini ta’kidladi.</p>",
                "quote_text_ru": "«Мы восстановим разрушенные дома и обеспечим всех пострадавших граждан жильем и необходимой помощью в кратчайшие сроки», — заявил Президент.",
                "quote_text_uz": "«Biz talofat ko‘rgan uylarni qayta tiklaymiz va jabrlangan barcha fuqarolarni qisqa fursatda uy-joy hamda zarur yordam bilan ta’minlaymiz», — dedi Prezident.",
                "image_url": "img/top1.png",
                "is_top": 1,
                "is_popular": 1,
                "views_count": 4520,
                "tags": "#сардоба #президент #сырдарья #новости",
                "created_at": "05:28 / 16.05.2020"
            },
            {
                "slug": "karantin-prodlen-do-1-iyunya",
                "category_id": cat_map.get("society", 5),
                "title_ru": "Карантин в Узбекистане продлен до 1 июня",
                "title_uz": "O‘zbekistonda karantin choralari 1-iyungacha uzaytirildi",
                "description_ru": "Специальная республиканская комиссия приняла решение о продлении ограничительных мер для защиты населения.",
                "description_uz": "Respublika maxsus komissiyasi aholi salomatligini himoya qilish maqsadida cheklov choralarini uzaytirish haqida qaror qabul qildi.",
                "important_text_ru": "Решение принято с учетом эпидемиологической ситуации и рекомендаций ВОЗ.",
                "important_text_uz": "Qaror epidemiologik vaziyat va JSST tavsiyalarini hisobga olgan holda qabul qilindi.",
                "content_ru": "<p>Республиканская специальная комиссия по борьбе с коронавирусом объявила о продлении действующих карантинных ограничений до 1 июня.</p><p>При этом регионы страны разделены на «зеленую», «желтую» и «красную» зоны безопасности.</p>",
                "content_uz": "<p>Koronavirusga qarshi kurash bo‘yicha Respublika maxsus komissiyasi amaldagi karantin cheklovlarini 1-iyungacha uzaytirishni e’lon qildi.</p><p>Shu bilan birga, mamlakat hududlari «yashil», «sariq» va «qizil» toifalarga ajratildi.</p>",
                "quote_text_ru": "«Здоровье наших граждан — главный приоритет государства», — отметили в комиссии.",
                "quote_text_uz": "«Fuqarolarimiz salomatligi — davlatimizning eng oliy ustuvor vazifasidir», — deya ta’kidlandi komissiyada.",
                "image_url": "img/top2.png",
                "is_top": 1,
                "is_popular": 0,
                "views_count": 3120,
                "tags": "#карантин #узбекистан #пандемия",
                "created_at": "05:28 / 16.05.2020"
            },
            {
                "slug": "obmelevshaya-sardoba",
                "category_id": cat_map.get("incidents", 9),
                "title_ru": "Обмелевшая Сардоба: стихия или человеческий фактор?",
                "title_uz": "Suvi kamaygan Sardoba: tabiiy ofatmi yoki inson omili?",
                "description_ru": "Специалисты и международные эксперты продолжают изучение причин чрезвычайного происшествия.",
                "description_uz": "Mutaxassislar va xalqaro ekspertlar favqulodda hodisa sabablarini o‘rganishni davom ettirmoqda.",
                "important_text_ru": "К анализу привлечены ведущие эксперты из Франции, Турции и России.",
                "important_text_uz": "Tahlilga Fransiya, Turkiya va Rossiyadan yetakchi mutaxassislar jalb qilindi.",
                "content_ru": "<p>На месте инцидента в Сардобинском районе продолжают работу экспертные группы и исследователи гидротехнических сооружений.</p><p>Проводится комплексное моделирование всех процессов, предшествовавших прорыву дамбы.</p>",
                "content_uz": "<p>Sardoba tumanidagi hodisa joyida ekspertlar guruhi va gidrotexnika inshootlari tadqiqotchilari faoliyat yuritmoqda.</p><p>To‘g‘on yorilishidan oldingi barcha jarayonlar kompleks modellashtirilmoqda.</p>",
                "quote_text_ru": "",
                "quote_text_uz": "",
                "image_url": "img/top3.png",
                "is_top": 1,
                "is_popular": 1,
                "views_count": 5280,
                "tags": "#сардоба #эксперты #расследование",
                "created_at": "05:28 / 16.05.2020"
            },
            {
                "slug": "sledstvie-versii-sardoba",
                "category_id": cat_map.get("politics", 4),
                "title_ru": "Следствие проверяет четыре версии прорыва Сардобинской плотины",
                "title_uz": "Tergov Sardoba to‘g‘oni yorilishi bo‘yicha to‘rtta taxminni tekshirmoqda",
                "description_ru": "В рамках уголовного дела создана следственно-оперативная группа из числа высококвалифицированных следователей.",
                "description_uz": "Jinoyat ishi doirasida yuqori malakali tergovchilardan iborat tergov-tezkor guruhi tuzildi.",
                "important_text_ru": "Следствие рассматривает проектные ошибки, нарушения норм строительства, эксплуатационные факторы и природные аномалии.",
                "important_text_uz": "Tergov loyihalashdagi xatoliklar, qurilish me’yorlarining buzilishi, ekspluatatsiya va tabiiy ofat omillarini ko‘rib chiqmoqda.",
                "content_ru": "<p>Генеральная прокуратура Республики Узбекистан сообщила, что следствие ведет всестороннюю проверку всех обстоятельств строительства и эксплуатации объекта.</p>",
                "content_uz": "<p>O‘zbekiston Bosh prokuraturasi tergov organi inshoot qurilishi va uning ekspluatatsiyasi bilan bog‘liq barcha holatlarni har tomonlama tekshirayotganini bildirdi.</p>",
                "quote_text_ru": "«Виновные лица независимо от занимаемой должности понесут законное наказание», — заявили в Генпрокуратуре.",
                "quote_text_uz": "«Egallab turgan lavozimidan qat’i nazar, aybdor shaxslar qonun oldida javob beradi», — deya ta’kidladi Bosh prokuratura.",
                "image_url": "img/top4.png",
                "is_top": 1,
                "is_popular": 1,
                "views_count": 6120,
                "tags": "#следствие #прокуратура #закон",
                "created_at": "05:28 / 16.05.2020"
            },
            {
                "slug": "vyyavleno-eshe-7-sluchaev",
                "category_id": cat_map.get("society", 5),
                "title_ru": "Выявлено еще 7 случаев коронавируса",
                "title_uz": "Yana 7 kishida koronavirus infeksiyasi aniqlandi",
                "description_ru": "Министерство здравоохранения обновило суточную статистику заболеваемости по регионам страны.",
                "description_uz": "Sog‘liqni saqlash vazirligi mamlakat hududlari bo‘yicha kunlik kasallanish statistikasini yangiladi.",
                "important_text_ru": "Все новые пациенты помещены под круглосуточное медицинское наблюдение.",
                "important_text_uz": "Yangi bemorlarning barchasi kecha-yu kunduz tibbiy nazoratga olindi.",
                "content_ru": "<p>По состоянию на утро текущих суток Минздрав зафиксировал 7 новых случаев заражения в карантинных учреждениях.</p>",
                "content_uz": "<p>Sog‘liqni saqlash vazirligi ma’lumotlariga ko‘ra, karantin muassasalarida yana 7 ta zararlanish holati qayd etildi.</p>",
                "quote_text_ru": "",
                "quote_text_uz": "",
                "image_url": "img/top5.png",
                "is_top": 1,
                "is_popular": 0,
                "views_count": 2190,
                "tags": "#минздрав #статистика #медицина",
                "created_at": "05:28 / 16.05.2020"
            },
            {
                "slug": "itogi-vtorogo-mesyaca-karantina",
                "category_id": cat_map.get("economy", 3),
                "title_ru": "Итоги второго месяца карантина: поддержка бизнеса и граждан",
                "title_uz": "Karantinning ikkinchi oyi sarhisobi: biznes va fuqarolarni qo‘llab-quvvatlash",
                "description_ru": "Правительство подвело предварительные итоги реализации пакета антикризисных мер в период пандемии.",
                "description_uz": "Hukumat pandemiya davrida inqirozga qarshi choralar paketining dastlabki natijalarini e’lon qildi.",
                "important_text_ru": "Налоговые льготы и отсрочки по кредитам получили свыше 500 тысяч субъектов предпринимательства.",
                "important_text_uz": "500 mingdan ortiq tadbirkorlik subyektlariga soliq imtiyozlari va kredit ta’tillari berildi.",
                "content_ru": "<p>Второй месяц карантинных мер показал высокую устойчивость финансовой системы страны благодаря своевременно принятым указам Главы государства.</p>",
                "content_uz": "<p>Karantin choralarining ikkinchi oyi davlatimiz rahbari tomonidan o‘z vaqtida qabul qilingan farmonlar tufayli moliya tizimining barqarorligini ko‘rsatdi.</p>",
                "quote_text_ru": "",
                "quote_text_uz": "",
                "image_url": "img/top6.png",
                "is_top": 1,
                "is_popular": 0,
                "views_count": 1840,
                "tags": "#экономика #бизнес #поддержка",
                "created_at": "05:28 / 16.05.2020"
            },
            {
                "slug": "vozbujdeno-ugolovnoe-delo-sardoba",
                "category_id": cat_map.get("incidents", 9),
                "title_ru": "По факту прорыва Сардобинского водохранилища возбуждено уголовное дело",
                "title_uz": "Sardoba suv ombori to‘g‘oni o‘pirilishi holati yuzasidan jinoyat ishi qo‘zg‘atildi",
                "description_ru": "После прорыва дамбы Сардобинского водохранилища возбуждено уголовное дело, сообщили в пресс-службе Генпрокуратуры Узбекистана.",
                "description_uz": "Sardoba suv ombori dambasi yorilishi ortidan jinoyat ishi ochildi, deb xabar berdi O‘zbekiston Bosh prokuraturasi.",
                "important_text_ru": "Дело возбуждено по статьям о должностной халатности и нарушении правил безопасности при ведении строительных работ.",
                "important_text_uz": "Ish mansabga sovuqqonlik bilan qarash va qurilish xavfsizligi qoidalarini buzish moddalari bo‘yicha qo‘zg‘atildi.",
                "content_ru": "<p>После прорыва дамбы Сардобинского водохранилища возбуждено уголовное дело, сообщили в пресс-службе Генпрокуратуры Узбекистана.</p><p>Специальная группа приступила к изъятию документации и опросу ответственных лиц проектных и подрядных организаций.</p>",
                "content_uz": "<p>Sardoba dambasi yorilishi holati yuzasidan jinoyat ishi ochilib, maxsus tergov guruhi tuzildi.</p>",
                "quote_text_ru": "",
                "quote_text_uz": "",
                "image_url": "img/bottom1.png",
                "is_top": 0,
                "is_popular": 1,
                "views_count": 8900,
                "tags": "#криминал #прокуратура #сырдарья",
                "created_at": "11:31 / 15.05.2020"
            },
            {
                "slug": "pravila-karantina-chast-jizni",
                "category_id": cat_map.get("uzbekistan", 1),
                "title_ru": "Мирзиёев: «Нам следовало бы принять некоторые правила карантина как часть повседневной жизни»",
                "title_uz": "Mirziyoyev: «Karantin qoidalarining ayrimlarini kundalik hayotimizning bir qismiga aylantirishimiz kerak»",
                "description_ru": "Президент Узбекистана заявил, что после того, как угроза коронавируса исчезнет, в стране следовало бы принять некоторые правила периода карантина как часть своей повседневной жизни.",
                "description_uz": "Prezident koronavirus xavfi bartaraf etilganidan keyin ham gigiyena va tozalik madaniyati doimiy odat bo‘lib qolishi lozimligini aytdi.",
                "important_text_ru": "Соблюдение санитарно-гигиенических норм, дистанцирование и цифровая трансформация процессов станут стандартом.",
                "important_text_uz": "Sanitariya qoidalariga rioya qilish, masofa saqlash va raqamlashtirish yangi standartga aylanadi.",
                "content_ru": "<p>Президент Узбекистана подчеркнул, что гигиенические привычки, культура чистоты и цифровизация рабочих процессов доказали свою эффективность.</p><p>«Эти полезные привычки защищают здоровье нации в любых обстоятельствах», — отметил Глава государства.</p>",
                "content_uz": "<p>Prezident Shavkat Mirziyoyev tozalik madaniyati va raqamli texnologiyalar xalqimiz salomatligini asrashda yuqori samaradorlik ko‘rsatganini qayd etdi.</p>",
                "quote_text_ru": "",
                "quote_text_uz": "",
                "image_url": "img/bottom2.png",
                "is_top": 0,
                "is_popular": 1,
                "views_count": 7300,
                "tags": "#президент #культура #общество",
                "created_at": "11:31 / 15.05.2020"
            },
            {
                "slug": "novaya-sistema-proezdnyh-biletov",
                "category_id": cat_map.get("technology", 6),
                "title_ru": "В Ташкенте планируют ввести новую систему электронных проездных билетов",
                "title_uz": "Toshkentda yagona elektron yo‘l chiptalari tizimini joriy etish rejalashtirilmoqda",
                "description_ru": "Целью этих изменений является максимально возможное сокращение количества других маршрутов на улицах, где проходят основные маршруты.",
                "description_uz": "Ushbu o‘zgarishlarning maqsadi jamoat transporti harakatini qulay va tezkor tashkil etishdan iborat.",
                "important_text_ru": "Пассажиры смогут оплачивать проезд бесконтактными картами ATTO, смартфонами и QR-кодами.",
                "important_text_uz": "Yo‘lovchilar ATTO kartalari, smartfonlar va QR-kodlar orqali to‘lov qilish imkoniyatiga ega bo‘ladi.",
                "content_ru": "<p>Столичный транспорт переходит на современные цифровые стандарты обслуживания пассажиров.</p><p>Внедрение единого билета позволит осуществлять удобные пересадки без дополнительной оплаты в течение часа.</p>",
                "content_uz": "<p>Poytaxt jamoat transporti yo‘lovchilarga xizmat ko‘rsatishning zamonaviy raqamli standartlariga o‘tmoqda.</p>",
                "quote_text_ru": "",
                "quote_text_uz": "",
                "image_url": "img/bottom3.png",
                "is_top": 0,
                "is_popular": 0,
                "views_count": 3400,
                "tags": "#транспорт #технологии #ташкент",
                "created_at": "11:31 / 15.05.2020"
            },
            {
                "slug": "shavkat-mirziyoev-predupredil-hokimov",
                "category_id": cat_map.get("politics", 4),
                "title_ru": "Шавкат Мирзиёев строго предупредил хокимов всех уровней",
                "title_uz": "Shavkat Mirziyoyev barcha darajadagi hokimlarni qat’iy ogohlantirdi",
                "description_ru": "19 мая состоялось видеоселекторное совещание, посвященное дополнительным мерам поддержки предпринимательства.",
                "description_uz": "19-may kuni tadbirkorlikni qo‘llab-quvvatlash bo‘yicha qo‘shimcha chora-tadbirlarga bag‘ishlangan videoselektor yig‘ilishi o‘tkazildi.",
                "important_text_ru": "19 мая состоялось видеоселекторное совещание, посвященное дополнительным мерам поддержки предпринимательства.",
                "important_text_uz": "Tadbirkorlar mulki daxlsizligi va ularning qonuniy huquqlari kafolatiga alohida e’tibor qaratildi.",
                "content_ru": "<p>По данным пресс-службы главы государства, из-за пандемии в Узбекистане число бедных и безработных увеличится, а доходы семей уменьшатся. На совещании обсуждены дополнительные меры и приоритетные задачи в этом направлении.</p><p>Прежде всего, серьезное внимание уделено обеспечению гарантий прав предпринимателей и неприкосновенности их имущества.</p>",
                "content_uz": "<p>Prezident tadbirkorlar faoliyatiga noqonuniy aralashuv va mulkini noqonuniy olib qo‘yish holatlariga qat’iy chek qo‘yilishini bildirdi.</p><p>Tadbirkorlar huquqlarini buzgan mansabdorlar javobgarlikka tortiladi.</p>",
                "quote_text_ru": "«Предупреждаю всех хокимов. Если имущество хоть одного предпринимателя будет изъято незаконно, хоким одной лишь отставкой не отделается, но и ответит перед законом», - подчеркнул Шавкат Мирзиёев.",
                "quote_text_uz": "«Barcha hokimlarni ogohlantiraman: agar birorta tadbirkorning mulki noqonuniy tortib olinsa, hokim faqat iste’fo bilan qutulib qolmaydi, qonun oldida javob beradi», — dedi Shavkat Mirziyoyev.",
                "image_url": "img/article-img.png",
                "is_top": 0,
                "is_popular": 1,
                "views_count": 9410,
                "tags": "#хоким #предприниматели #закон",
                "created_at": "11:31 / 15.05.2020"
            },
            {
                "slug": "sirdaryo-yangi-it-park",
                "category_id": cat_map.get("technology", 6),
                "title_ru": "В Сырдарье открылся новый филиал IT-Парка для молодежи",
                "title_uz": "Sirdaryoda yoshlar uchun yangi IT-Park filiali ochildi",
                "description_ru": "Для молодежи региона начал работу современный центр цифровых технологий и стартапов.",
                "description_uz": "Viloyat yoshlari uchun zamonaviy raqamli texnologiyalar va startaplar markazi ish boshladi.",
                "important_text_ru": "Центр способен обучать свыше 500 молодых людей современным IT-специальностям.",
                "important_text_uz": "Markaz 500 dan ortiq yoshlarni zamonaviy IT-yo‘nalishlariga bepul o‘qitish imkoniyatiga ega.",
                "content_ru": "<p>В Сырдарьинской области торжественно открылся новый филиал IT-Парка. Здесь созданы коворкинг-зоны, лаборатории робототехники и инкубатор для технологических стартапов.</p>",
                "content_uz": "<p>Sirdaryo viloyatida yosh dasturchilar va startapchilar uchun zamonaviy IT-Park filiali o‘z eshiklarini ochdi. Bu yerda kovorking maydonchalari, robototexnika laboratoriyalari tashkil etilgan.</p>",
                "quote_text_ru": "«Наша цель — превратить Сырдарью в один из ведущих IT-хабов региона», — отметили на открытии.",
                "quote_text_uz": "«Bizning maqsadimiz — Sirdaryoni mintaqaning yetakchi IT-hablaridan biriga aylantirishdir», — dedi ochilishda so‘zga chiqqanlar.",
                "image_url": "img/bottom2.png",
                "is_top": 1,
                "is_popular": 1,
                "views_count": 2150,
                "tags": "#sirdaryo #itpark #texnologiya",
                "created_at": "12:00 / 25.11.2026"
            }
        ]

        for item in sample_news:
            cursor.execute("""
            INSERT INTO news (
                slug, category_id, title_uz, title_ru, description_uz, description_ru,
                content_uz, content_ru, important_text_uz, important_text_ru,
                quote_text_uz, quote_text_ru, image_url, is_top, is_popular,
                views_count, tags, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                item["slug"], item["category_id"], item["title_uz"], item["title_ru"],
                item["description_uz"], item["description_ru"], item["content_uz"], item["content_ru"],
                item["important_text_uz"], item["important_text_ru"], item["quote_text_uz"], item["quote_text_ru"],
                item["image_url"], item["is_top"], item["is_popular"], item["views_count"],
                item["tags"], item["created_at"]
            ))

    conn.commit()
    conn.close()

def localize_news(item: dict, lang: str = "uz") -> dict:
    if not item:
        return item
    d = dict(item)
    d["title"] = d.get(f"title_{lang}") or d.get("title_uz") or d.get("title_ru", "")
    d["description"] = d.get(f"description_{lang}") or d.get("description_uz") or d.get("description_ru", "")
    d["content"] = d.get(f"content_{lang}") or d.get("content_uz") or d.get("content_ru", "")
    d["important_text"] = d.get(f"important_text_{lang}") or d.get("important_text_uz") or d.get("important_text_ru", "")
    d["quote_text"] = d.get(f"quote_text_{lang}") or d.get("quote_text_uz") or d.get("quote_text_ru", "")
    d["category_name"] = d.get(f"category_name_{lang}") or d.get("category_name_uz") or d.get("category_name_ru", "")
    return d

def localize_category(item: dict, lang: str = "uz") -> dict:
    if not item:
        return item
    d = dict(item)
    d["name"] = d.get(f"name_{lang}") or d.get("name_uz") or d.get("name_ru", "")
    return d

def get_categories(lang: str = "uz"):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM categories ORDER BY id ASC")
    rows = [localize_category(dict(r), lang) for r in cursor.fetchall()]
    conn.close()
    return rows

def get_category_by_slug(slug: str, lang: str = "uz"):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM categories WHERE slug = ?", (slug,))
    row = cursor.fetchone()
    conn.close()
    return localize_category(dict(row), lang) if row else None

def add_category(name_uz: str, name_ru: str, slug: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO categories (name_uz, name_ru, slug) VALUES (?, ?, ?)", (name_uz, name_ru, slug))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id

def delete_category(category_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM categories WHERE id = ?", (category_id,))
    conn.commit()
    conn.close()

def get_top_news(limit: int = 6, lang: str = "uz"):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT n.*, c.name_uz as category_name_uz, c.name_ru as category_name_ru
    FROM news n LEFT JOIN categories c ON n.category_id = c.id
    WHERE n.is_top = 1 ORDER BY n.id DESC LIMIT ?
    """, (limit,))
    rows = [localize_news(dict(r), lang) for r in cursor.fetchall()]
    conn.close()
    return rows

def get_latest_news(limit: int = 10, offset: int = 0, category_id: int = None, search: str = None, lang: str = "uz"):
    conn = get_db()
    cursor = conn.cursor()
    query = """
    SELECT n.*, c.name_uz as category_name_uz, c.name_ru as category_name_ru
    FROM news n LEFT JOIN categories c ON n.category_id = c.id
    WHERE 1=1
    """
    params = []

    if category_id:
        query += " AND n.category_id = ?"
        params.append(category_id)
    if search:
        query += " AND (n.title_uz LIKE ? OR n.title_ru LIKE ? OR n.description_uz LIKE ? OR n.description_ru LIKE ? OR n.content_uz LIKE ? OR n.content_ru LIKE ?)"
        wildcard = f"%{search}%"
        params.extend([wildcard, wildcard, wildcard, wildcard, wildcard, wildcard])

    query += " ORDER BY n.id DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    cursor.execute(query, params)
    rows = [localize_news(dict(r), lang) for r in cursor.fetchall()]
    conn.close()
    return rows

def count_news(category_id: int = None, search: str = None):
    conn = get_db()
    cursor = conn.cursor()
    query = "SELECT COUNT(*) FROM news WHERE 1=1"
    params = []
    if category_id:
        query += " AND category_id = ?"
        params.append(category_id)
    if search:
        query += " AND (title_uz LIKE ? OR title_ru LIKE ? OR description_uz LIKE ? OR description_ru LIKE ?)"
        wildcard = f"%{search}%"
        params.extend([wildcard, wildcard, wildcard, wildcard])

    cursor.execute(query, params)
    total = cursor.fetchone()[0]
    conn.close()
    return total

def get_popular_news(limit: int = 4, lang: str = "uz"):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT n.*, c.name_uz as category_name_uz, c.name_ru as category_name_ru
    FROM news n LEFT JOIN categories c ON n.category_id = c.id
    WHERE n.is_popular = 1 ORDER BY n.views_count DESC, n.id DESC LIMIT ?
    """, (limit,))
    rows = [localize_news(dict(r), lang) for r in cursor.fetchall()]
    conn.close()
    return rows

def get_news_by_id(news_id: int, lang: str = "uz"):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT n.*, c.name_uz as category_name_uz, c.name_ru as category_name_ru
    FROM news n LEFT JOIN categories c ON n.category_id = c.id
    WHERE n.id = ?
    """, (news_id,))
    row = cursor.fetchone()
    conn.close()
    return localize_news(dict(row), lang) if row else None

def get_raw_news_by_id(news_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM news WHERE id = ?", (news_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def increment_views(news_id: int, visitor_ip: str = ""):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE news SET views_count = views_count + 1 WHERE id = ?", (news_id,))
    cursor.execute(
        "INSERT INTO article_views (news_id, visitor_ip, viewed_at) VALUES (?, ?, datetime('now'))",
        (news_id, visitor_ip or "")
    )
    conn.commit()
    conn.close()

def count_views_last_24h() -> int:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM article_views WHERE viewed_at >= datetime('now', '-24 hours')")
    count = cursor.fetchone()[0] or 0
    conn.close()
    return count

def add_news(title_uz, title_ru, slug, category_id, description_uz, description_ru,
             content_uz, content_ru, important_text_uz, important_text_ru,
             quote_text_uz, quote_text_ru, image_url, is_top, is_popular, tags):
    conn = get_db()
    cursor = conn.cursor()
    now_formatted = datetime.now().strftime("%H:%M / %d.%m.%Y")
    cursor.execute("""
    INSERT INTO news (
        slug, category_id, title_uz, title_ru, description_uz, description_ru,
        content_uz, content_ru, important_text_uz, important_text_ru,
        quote_text_uz, quote_text_ru, image_url, is_top, is_popular,
        views_count, tags, created_at
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
    """, (
        slug, category_id, title_uz, title_ru, description_uz, description_ru,
        content_uz, content_ru, important_text_uz, important_text_ru,
        quote_text_uz, quote_text_ru, image_url, 1 if is_top else 0, 1 if is_popular else 0,
        tags, now_formatted
    ))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id

def update_news(news_id, title_uz, title_ru, slug, category_id, description_uz, description_ru,
                content_uz, content_ru, important_text_uz, important_text_ru,
                quote_text_uz, quote_text_ru, image_url, is_top, is_popular, tags):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE news SET
        slug = ?, category_id = ?, title_uz = ?, title_ru = ?,
        description_uz = ?, description_ru = ?, content_uz = ?, content_ru = ?,
        important_text_uz = ?, important_text_ru = ?, quote_text_uz = ?, quote_text_ru = ?,
        image_url = ?, is_top = ?, is_popular = ?, tags = ?
    WHERE id = ?
    """, (
        slug, category_id, title_uz, title_ru, description_uz, description_ru,
        content_uz, content_ru, important_text_uz, important_text_ru,
        quote_text_uz, quote_text_ru, image_url, 1 if is_top else 0, 1 if is_popular else 0,
        tags, news_id
    ))
    conn.commit()
    conn.close()

def delete_news(news_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM news WHERE id = ?", (news_id,))
    conn.commit()
    conn.close()

def add_message(name, email, phone, subject, message, file_url=None):
    conn = get_db()
    cursor = conn.cursor()
    now_formatted = datetime.now().strftime("%H:%M / %d.%m.%Y")
    cursor.execute("""
    INSERT INTO messages (name, email, phone, subject, message, file_url, created_at, is_read)
    VALUES (?, ?, ?, ?, ?, ?, ?, 0)
    """, (name, email, phone, subject, message, file_url, now_formatted))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id

def get_messages(limit: int = 50):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM messages ORDER BY id DESC LIMIT ?", (limit,))
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows

def get_message_by_id(msg_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM messages WHERE id = ?", (msg_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def mark_message_read(msg_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE messages SET is_read = 1 WHERE id = ?", (msg_id,))
    conn.commit()
    conn.close()

def delete_message(msg_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM messages WHERE id = ?", (msg_id,))
    conn.commit()
    conn.close()

def count_unread_messages():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM messages WHERE is_read = 0")
    count = cursor.fetchone()[0]
    conn.close()
    return count

def get_settings():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM settings")
    settings = {row["key"]: row["value"] for row in cursor.fetchall()}
    conn.close()
    return settings

def get_ads():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM settings WHERE key LIKE 'ad_%'")
    s = {row["key"]: row["value"] for row in cursor.fetchall()}
    conn.close()
    return {
        "top_banner": {
            "title": s.get("ad_top_title", "Sirdaryo 24 Reklama"),
            "image_url": s.get("ad_top_image", ""),
            "link_url": s.get("ad_top_link", "https://t.me/sirdaryo24"),
            "text": s.get("ad_top_text", "Saytda reklama joylashtiring"),
            "is_active": s.get("ad_top_active", "0") == "1"
        },
        "sidebar_banner": {
            "title": s.get("ad_side_title", "Hamkorlar reklamasi"),
            "image_url": s.get("ad_side_image", ""),
            "link_url": s.get("ad_side_link", "https://t.me/sirdaryo24"),
            "text": s.get("ad_side_text", "Biznesingizni Sirdaryo 24 bilan rivojlantiring"),
            "is_active": s.get("ad_side_active", "0") == "1"
        }
    }

def update_settings(data: dict):
    conn = get_db()
    cursor = conn.cursor()
    for k, v in data.items():
        cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (k, str(v)))
    conn.commit()
    conn.close()

def verify_user(username: str, password: str):
    conn = get_db()
    cursor = conn.cursor()
    p_hash = hash_password(password)
    cursor.execute("SELECT * FROM users WHERE username = ? AND password_hash = ?", (username, p_hash))
    user = cursor.fetchone()
    conn.close()
    return dict(user) if user else None

def get_first_user():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users ORDER BY id ASC LIMIT 1")
    user = cursor.fetchone()
    conn.close()
    return dict(user) if user else None

def update_admin_credentials(current_username: str, new_password: str, new_username: str = None):
    conn = get_db()
    cursor = conn.cursor()
    target_username = new_username.strip() if new_username and new_username.strip() else current_username
    p_hash = hash_password(new_password)
    cursor.execute("UPDATE users SET username = ?, password_hash = ? WHERE username = ?", (target_username, p_hash, current_username))
    conn.commit()
    conn.close()
    return target_username

if __name__ == "__main__":
    init_db(force_reseed=True)
    print("Multilingual Database initialized successfully!")
