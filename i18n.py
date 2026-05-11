"""Tiny i18n module: bot UI text in UZ / RU / EN.

All user-facing strings live here. Code looks them up via `t(key, lang, **kwargs)`.
Slide *content* language is separate — see services/groq_service.py.
"""
from __future__ import annotations

DEFAULT_LANG = "uz"
SUPPORTED_LANGS = ("uz", "ru", "en")

TRANSLATIONS: dict[str, dict[str, str]] = {
    "uz": {
        # Language picker
        "choose_lang": "🌐 Iltimos, bot tilini tanlang / Выберите язык / Choose language:",
        "lang_set": "✅ Bot tili o'rnatildi: O'zbek 🇺🇿",

        # Welcome
        "welcome": (
            "👋 Salom, {name}!\n\n"
            "🤖 SlideBot — AI yordamida professional prezentatsiya yaratuvchi bot.\n\n"
            "📌 Men siz uchun:\n"
            "• Mavzu yoki matndan slayd qilaman\n"
            "• PDF / Word fayldan prezentatsiya yasayman\n"
            "• 5+ chiroyli shablonda dizayn beraman\n"
            "• PPTX / nutq matni formatida yuboraman\n\n"
            "⚡️ Bepul {quota} ta prezentatsiya — qolgani Premium'da.\n\n"
            "Quyidan kerakli bo'limni tanlang 👇"
        ),

        # Main menu buttons
        "menu_create":     "➕ Prezentatsiya yaratish",
        "menu_templates":  "🎨 Shablon tanlash",
        "menu_text":       "📄 Matndan slide qilish",
        "menu_file":       "📎 Fayldan yaratish",
        "menu_ai":         "🧠 AI yordamida yaratish",
        "menu_samples":    "📚 Tayyor namunalar",
        "menu_my":         "🗂 Mening ishlarim",
        "menu_recent":     "⭐️ Tayyor fayllar",
        "menu_premium":    "💎 Premium",
        "menu_help":       "💬 Yordam",
        "menu_support":    "👨‍💻 Operator",
        "menu_share":      "🔗 Do'stlarga ulashish",
        "menu_settings":   "⚙️ Sozlamalar",
        "menu_back":       "🔙 Asosiy menyu",

        # Common
        "cancelled":      "❌ Bekor qilindi. Asosiy menyuga qaytdik.",
        "session_expired":"❌ Sessiya muddati tugadi. Qayta boshlang.",
        "back":           "🔙 Orqaga",
        "skip":           "⏭ O'tkazib yuborish",
        "yes":            "✅ Ha",
        "no":             "❌ Yo'q",
        "confirm":        "✅ Tasdiqlash",
        "edit":           "✏️ Tahrirlash",

        # Create flow
        "ask_topic":      "📝 Prezentatsiya mavzusini kiriting:\n\nMasalan: Sun'iy intellekt, Marketing strategiyasi 2026, O'zbekiston iqtisodiyoti",
        "ask_content_lang":"🌐 Slayd matnining tilini tanlang.\n\nBot mavzuni shu tilda yozadi.",
        "ask_slide_count":"🔢 Necha slaydlik prezentatsiya kerak?\n\n💡 Qisqa nutq → 5–7 / Dars → 10–12 / Hisobot → 15–20",
        "ask_goal":       "🎯 Prezentatsiya kim uchun?\n\nBot uslubni shunga moslab tanlaydi.",
        "ask_words":      "✍️ Har bir slaydda taxminan necha so'z?",
        "ask_images":     "🖼️ Slaydlarga rasm qo'shilsinmi?",
        "ask_template":   "🎨 Shablon tanlang:",
        "generating":     "⏳ Tayyorlanmoqda...",
        "gen_text":       "🔄 Slayd matnlari yozilmoqda...",
        "gen_images":     "🖼️ Rasmlar yaratilmoqda...",
        "gen_design":     "🎨 Dizayn qo'shilmoqda...",
        "gen_pack":       "📦 Fayl yig'ilmoqda...",
        "done":           "✅ Tayyor!",
        "empty_topic":    "❌ Iltimos, mavzu kiriting",
        "invalid_choice": "❌ Noto'g'ri tanlov. Qayta urinib ko'ring.",
        "error_generic":  "❌ Xatolik yuz berdi. Qayta urinib ko'ring yoki operatorga murojaat qiling.",

        "result_caption": (
            "🎉 Prezentatsiyangiz tayyor!\n\n"
            "📊 Mavzu: {topic}\n"
            "🌐 Til: {language}\n"
            "📄 Slaydlar: {count} ta\n"
            "✍️ So'zlar/slayd: ~{words}\n"
            "🖼️ Rasmlar: {images}\n"
            "🎨 Shablon: {template}\n\n"
            "💡 Yana yaratish: /new"
        ),
        "again_prompt":   "Yana prezentatsiya yasaymizmi?",

        # Goal labels
        "goal_education": "🎓 Ta'lim",
        "goal_business":  "💼 Biznes",
        "goal_report":    "📊 Hisobot",
        "goal_speech":    "🎤 Nutq",
        "goal_startup":   "🚀 Startup",

        # Images interval
        "img_none":  "❌ Rasmsiz",
        "img_every": "🖼️ Har slaydga",
        "img_2":     "🖼️ Har 2 slaydga",
        "img_3":     "🖼️ Har 3 slaydga",

        # AI quick
        "ai_intro":  "🧠 AI yordamida tezkor rejim.\n\nFaqat mavzuni yozing — qolganini bot o'zi tanlaydi (til, slayd soni, dizayn, rasmlar).",

        # Text to slides
        "text_intro": "📄 Matndan slide qilish.\n\nMatningizni shu chatga yuboring (max {max_chars} belgi).",
        "text_too_long": "❌ Matn juda uzun ({n} belgi). Hozirgi tarifda max {max_chars}.",

        # File to slides
        "file_intro": "📎 Fayldan prezentatsiya.\n\nPDF, Word (.docx) yoki TXT faylni yuboring.\nMax fayl o'lchami: {max_mb} MB.",
        "file_unsupported": "❌ Bunday format qo'llab-quvvatlanmaydi. Faqat PDF, DOCX, TXT.",
        "file_too_large": "❌ Fayl juda katta ({mb} MB). Hozirgi tarifda max {max_mb} MB.",
        "file_empty": "❌ Faylda matn topilmadi.",
        "file_processing": "📥 Fayl o'qilmoqda...",

        # My presentations
        "my_title":    "🗂 Sizning prezentatsiyalaringiz:",
        "my_empty":    "🗂 Sizda hali prezentatsiyalar yo'q.\n\n➕ Yaratish uchun «Prezentatsiya yaratish» tugmasini bosing.",
        "recent_title":"⭐️ So'nggi 7 kun fayllari:",
        "recent_empty":"⭐️ Sizda yangi fayllar yo'q.",

        # Premium
        "premium_intro": (
            "💎 *Premium imkoniyatlar*\n\n"
            "🆓 *Bepul* — 3 prezentatsiya/oy, 10 slayd, 5 shablon\n\n"
            "💳 *Standard* — 29 000 so'm/oy\n• 30 prezentatsiya/oy\n• 20 slayd\n• 15 shablon\n• HD rasmlar\n• PDF format\n\n"
            "🌟 *Premium* — 79 000 so'm/oy\n• ♾ Cheksiz prezentatsiya\n• 50 slayd\n• 50+ shablon\n• 4K rasmlar\n• Nutq matni\n• 3× tezroq\n\n"
            "🏢 *Biznes* — 199 000 so'm/oy\n• Hammasi + brending\n• 100 slayd\n• Komanda foydalanish (10 ta)\n• Shaxsiy menejer\n\n"
            "💳 To'lov uchun: `{card}`\n📞 Sotuv menejer: {phone}\n\n"
            "_To'lovni amalga oshirgach chek bilan operatorga yozing._"
        ),
        "quota_left":    "📊 Sizning kvota: {used}/{total} ishlatilgan.\nTarif: *{tier}*",
        "quota_exceeded":(
            "🚫 Bepul kvotangiz ({total}) tugadi.\n\n"
            "💎 Premium'da ♾ cheksiz prezentatsiya.\n"
            "👉 Asosiy menyudan «💎 Premium» ni bosing."
        ),

        # Help / FAQ
        "help_intro":   "💬 *Yordam — tez-tez beriladigan savollar*\n\nQuyidan tanlang:",
        "faq_how":      "🤖 Bot qanday ishlaydi?",
        "faq_format":   "📊 Qaysi formatlar?",
        "faq_lang":     "🌐 Qaysi tillarda?",
        "faq_image":    "🖼️ Rasmlar qayerdan?",
        "faq_privacy":  "🔒 Ma'lumotlarim xavfsizmi?",
        "faq_refund":   "💸 To'lov qaytariladimi?",
        "faq_how_a": (
            "🤖 *Bot qanday ishlaydi?*\n\n"
            "1. Siz mavzu, til, slayd sonini tanlaysiz\n"
            "2. AI (Groq Llama 3.3) slayd matnlarini yozadi\n"
            "3. AI rasmlar yaratiladi (Pollinations)\n"
            "4. Bot tayyor PPTX faylni yuboradi\n\n"
            "⏱ O'rtacha 15–60 soniya."
        ),
        "faq_format_a": (
            "📊 *Formatlar:*\n\n"
            "• PPTX — PowerPoint (hammada bor)\n"
            "• PDF — Premium\n"
            "• Nutq matni (DOCX) — Premium\n"
            "• Reja — barchasi uchun"
        ),
        "faq_lang_a": (
            "🌐 *Tillar:*\n\n"
            "Slayd matni: O'zbek, Rus, Ingliz\n"
            "Bot interfeysi: UZ / RU / EN — ⚙️ Sozlamalardan o'zgartiring"
        ),
        "faq_image_a": (
            "🖼️ *Rasmlar:*\n\n"
            "Rasmlar AI orqali har bir mavzu uchun avtomatik yaratiladi (Pollinations / Flux). "
            "Hech qanday telif huquqi muammosi yo'q — to'liq sizga tegishli."
        ),
        "faq_privacy_a": (
            "🔒 *Maxfiylik:*\n\n"
            "• Sizning mavzu va matnlaringiz faqat AI'ga yuboriladi (Groq)\n"
            "• Bizning serverda 30 kundan keyin o'chiriladi\n"
            "• 3-tomonga sotmaymiz va ulashmaymiz"
        ),
        "faq_refund_a": (
            "💸 *To'lov qaytarish:*\n\n"
            "Premium tarif sotib olganidan keyin 3 kun ichida foydalanmagan bo'lsangiz "
            "to'liq qaytariladi. 👨‍💻 Operatorga murojaat qiling."
        ),

        # Support
        "support_intro": (
            "👨‍💻 *Operatorga murojaat*\n\n"
            "Savolingizni quyiga yozing — operator 1-2 soat ichida javob beradi."
        ),
        "support_ack":   "✅ Murojaatingiz operatorga yuborildi (#{ticket_id}). Tez orada javob olasiz.",
        "support_admin_header": "🎫 *Yangi murojaat #{ticket_id}*\nFoydalanuvchi: {name} (id: {user_id})\nUsername: @{username}\n\nXabar:",

        # Referral
        "referral_intro": (
            "🎁 *Do'stlarga ulashish*\n\n"
            "Har bir do'st ro'yxatdan o'tsa — sizga *+1 bepul prezentatsiya*!\n\n"
            "Sizning referal havolangiz:\n`{link}`\n\n"
            "📊 Kim chaqirilgan: *{count}* ta\n"
            "🎁 Bonus kvota: *{bonus}* ta"
        ),
        "referral_welcome": "🎁 Sizni {inviter} taklif qildi! Unga +1 bonus berildi.",

        # Settings
        "settings_intro": "⚙️ *Sozlamalar*\n\nNimani o'zgartirmoqchisiz?",
        "settings_language": "🌐 Bot tilini o'zgartirish",
        "settings_quota": "📊 Mening kvotam",
    },

    # ---------------------------------------------------------------- RU
    "ru": {
        "choose_lang": "🌐 Iltimos, bot tilini tanlang / Выберите язык / Choose language:",
        "lang_set": "✅ Язык интерфейса установлен: Русский 🇷🇺",
        "welcome": (
            "👋 Привет, {name}!\n\n"
            "🤖 SlideBot — бот для создания презентаций с помощью AI.\n\n"
            "📌 Я умею:\n"
            "• Создавать слайды из темы или текста\n"
            "• Генерировать презентации из PDF / Word\n"
            "• 5+ красивых шаблонов\n"
            "• Отдавать PPTX или текст выступления\n\n"
            "⚡️ {quota} презентаций бесплатно, дальше — Premium.\n\n"
            "Выберите раздел 👇"
        ),
        "menu_create":     "➕ Создать презентацию",
        "menu_templates":  "🎨 Шаблоны",
        "menu_text":       "📄 Слайды из текста",
        "menu_file":       "📎 Из файла",
        "menu_ai":         "🧠 AI режим",
        "menu_samples":    "📚 Примеры",
        "menu_my":         "🗂 Мои работы",
        "menu_recent":     "⭐️ Готовые файлы",
        "menu_premium":    "💎 Premium",
        "menu_help":       "💬 Помощь",
        "menu_support":    "👨‍💻 Оператор",
        "menu_share":      "🔗 Поделиться",
        "menu_settings":   "⚙️ Настройки",
        "menu_back":       "🔙 Главное меню",

        "cancelled":      "❌ Отменено. Возврат в меню.",
        "session_expired":"❌ Сессия истекла.",
        "back":           "🔙 Назад",
        "skip":           "⏭ Пропустить",
        "yes":            "✅ Да",
        "no":             "❌ Нет",
        "confirm":        "✅ Подтвердить",
        "edit":           "✏️ Изменить",

        "ask_topic":      "📝 Введите тему презентации:\n\nНапример: Искусственный интеллект, Маркетинг 2026",
        "ask_content_lang":"🌐 Выберите язык содержания слайдов:",
        "ask_slide_count":"🔢 Сколько слайдов?",
        "ask_goal":       "🎯 Для кого презентация?",
        "ask_words":      "✍️ Сколько слов на слайде?",
        "ask_images":     "🖼️ Добавить картинки на слайды?",
        "ask_template":   "🎨 Выберите шаблон:",
        "generating":     "⏳ Готовится...",
        "gen_text":       "🔄 Пишутся тексты слайдов...",
        "gen_images":     "🖼️ Создаются картинки...",
        "gen_design":     "🎨 Добавляется дизайн...",
        "gen_pack":       "📦 Собираем файл...",
        "done":           "✅ Готово!",
        "empty_topic":    "❌ Введите тему",
        "invalid_choice": "❌ Неверный выбор.",
        "error_generic":  "❌ Произошла ошибка. Попробуйте снова.",
        "result_caption": (
            "🎉 Презентация готова!\n\n"
            "📊 Тема: {topic}\n"
            "🌐 Язык: {language}\n"
            "📄 Слайдов: {count}\n"
            "✍️ Слов/слайд: ~{words}\n"
            "🖼️ Картинки: {images}\n"
            "🎨 Шаблон: {template}\n\n"
            "💡 Новая: /new"
        ),
        "again_prompt":   "Создаём ещё одну?",

        "goal_education": "🎓 Учёба",
        "goal_business":  "💼 Бизнес",
        "goal_report":    "📊 Отчёт",
        "goal_speech":    "🎤 Выступление",
        "goal_startup":   "🚀 Стартап",

        "img_none":  "❌ Без картинок",
        "img_every": "🖼️ На каждом слайде",
        "img_2":     "🖼️ Каждый 2-й слайд",
        "img_3":     "🖼️ Каждый 3-й слайд",

        "ai_intro":  "🧠 Быстрый AI режим.\n\nВведите только тему — остальное бот выберет сам.",
        "text_intro": "📄 Слайды из текста.\n\nОтправьте текст сюда (макс {max_chars} символов).",
        "text_too_long": "❌ Текст слишком длинный ({n}). Макс {max_chars}.",
        "file_intro": "📎 Презентация из файла.\n\nОтправьте PDF, Word (.docx) или TXT.\nМакс размер: {max_mb} МБ.",
        "file_unsupported": "❌ Формат не поддерживается. Только PDF, DOCX, TXT.",
        "file_too_large": "❌ Файл слишком большой ({mb} МБ). Макс {max_mb} МБ.",
        "file_empty": "❌ В файле нет текста.",
        "file_processing": "📥 Читаем файл...",

        "my_title":    "🗂 Ваши презентации:",
        "my_empty":    "🗂 Пока пусто. Создайте первую!",
        "recent_title":"⭐️ Файлы за 7 дней:",
        "recent_empty":"⭐️ Нет новых файлов.",

        "premium_intro": (
            "💎 *Premium возможности*\n\n"
            "🆓 *Бесплатно* — 3 презентации/мес, 10 слайдов\n\n"
            "💳 *Standard* — 29 000 сум/мес\n• 30 презентаций\n• 20 слайдов\n• HD картинки\n• PDF\n\n"
            "🌟 *Premium* — 79 000 сум/мес\n• ♾ Безлимит\n• 50 слайдов\n• 50+ шаблонов\n• 4K картинки\n• 3× быстрее\n\n"
            "🏢 *Бизнес* — 199 000 сум/мес\n• Брендирование\n• 100 слайдов\n• Команда 10 чел.\n\n"
            "💳 Оплата: `{card}`\n📞 Менеджер: {phone}"
        ),
        "quota_left":    "📊 Квота: {used}/{total} | Тариф: *{tier}*",
        "quota_exceeded":(
            "🚫 Бесплатная квота ({total}) исчерпана.\n\n"
            "💎 В Premium — безлимит. Жмите «💎 Premium» в меню."
        ),

        "help_intro":   "💬 *Помощь — частые вопросы*",
        "faq_how":      "🤖 Как работает бот?",
        "faq_format":   "📊 Какие форматы?",
        "faq_lang":     "🌐 Какие языки?",
        "faq_image":    "🖼️ Откуда картинки?",
        "faq_privacy":  "🔒 Безопасны ли данные?",
        "faq_refund":   "💸 Возврат денег?",
        "faq_how_a": (
            "🤖 *Как работает:*\n\n"
            "1. Вы выбираете тему/язык/число слайдов\n"
            "2. AI (Llama 3.3 через Groq) пишет тексты\n"
            "3. AI генерирует картинки\n"
            "4. Бот отдаёт PPTX\n\n"
            "⏱ В среднем 15–60 сек."
        ),
        "faq_format_a": "📊 PPTX — всем\nPDF, DOCX — Premium",
        "faq_lang_a":   "🌐 Слайды: UZ / RU / EN\nUI: то же — в Настройках",
        "faq_image_a":  "🖼️ Картинки генерируются AI (Pollinations / Flux). Свои, без копирайта.",
        "faq_privacy_a":"🔒 Тексты идут только в Groq. Через 30 дней удаляются. Никому не продаём.",
        "faq_refund_a": "💸 В течение 3 дней — полный возврат. Обращайтесь к оператору.",

        "support_intro":"👨‍💻 *Связь с оператором*\n\nНапишите ваш вопрос — ответим в течение 1-2 часов.",
        "support_ack":  "✅ Запрос отправлен (#{ticket_id}).",
        "support_admin_header": "🎫 *Тикет #{ticket_id}*\nОт: {name} (id: {user_id})\n@{username}",

        "referral_intro": (
            "🎁 *Реферальная программа*\n\n"
            "Каждый друг = +1 бесплатная презентация.\n\n"
            "Ваша ссылка:\n`{link}`\n\n"
            "📊 Приглашено: *{count}*\n"
            "🎁 Бонус: *{bonus}*"
        ),
        "referral_welcome": "🎁 Вас пригласил {inviter}! Ему начислен +1 бонус.",

        "settings_intro": "⚙️ *Настройки*",
        "settings_language": "🌐 Язык интерфейса",
        "settings_quota":    "📊 Моя квота",
    },

    # ---------------------------------------------------------------- EN
    "en": {
        "choose_lang": "🌐 Iltimos, bot tilini tanlang / Выберите язык / Choose language:",
        "lang_set": "✅ Interface language set: English 🇬🇧",
        "welcome": (
            "👋 Hi {name}!\n\n"
            "🤖 SlideBot — AI-powered presentation creator.\n\n"
            "📌 What I do:\n"
            "• Slides from a topic or your text\n"
            "• PDF / Word → presentation\n"
            "• 5+ premium templates\n"
            "• PPTX / speech notes output\n\n"
            "⚡️ {quota} free presentations, then Premium.\n\n"
            "Pick a section 👇"
        ),
        "menu_create":     "➕ Create presentation",
        "menu_templates":  "🎨 Templates",
        "menu_text":       "📄 Slides from text",
        "menu_file":       "📎 From file",
        "menu_ai":         "🧠 AI quick mode",
        "menu_samples":    "📚 Samples",
        "menu_my":         "🗂 My work",
        "menu_recent":     "⭐️ Recent files",
        "menu_premium":    "💎 Premium",
        "menu_help":       "💬 Help",
        "menu_support":    "👨‍💻 Operator",
        "menu_share":      "🔗 Invite friends",
        "menu_settings":   "⚙️ Settings",
        "menu_back":       "🔙 Main menu",

        "cancelled":      "❌ Cancelled.",
        "session_expired":"❌ Session expired.",
        "back":           "🔙 Back",
        "skip":           "⏭ Skip",
        "yes":            "✅ Yes",
        "no":             "❌ No",
        "confirm":        "✅ Confirm",
        "edit":           "✏️ Edit",

        "ask_topic":      "📝 Enter the topic:\n\nExamples: Artificial intelligence, Marketing 2026",
        "ask_content_lang":"🌐 Choose slide content language:",
        "ask_slide_count":"🔢 How many slides?",
        "ask_goal":       "🎯 Who is this for?",
        "ask_words":      "✍️ Words per slide?",
        "ask_images":     "🖼️ Add images to slides?",
        "ask_template":   "🎨 Choose a template:",
        "generating":     "⏳ Preparing...",
        "gen_text":       "🔄 Writing slide text...",
        "gen_images":     "🖼️ Creating images...",
        "gen_design":     "🎨 Adding design...",
        "gen_pack":       "📦 Packing the file...",
        "done":           "✅ Done!",
        "empty_topic":    "❌ Please enter a topic",
        "invalid_choice": "❌ Invalid choice.",
        "error_generic":  "❌ Something went wrong. Try again.",
        "result_caption": (
            "🎉 Your presentation is ready!\n\n"
            "📊 Topic: {topic}\n"
            "🌐 Language: {language}\n"
            "📄 Slides: {count}\n"
            "✍️ Words/slide: ~{words}\n"
            "🖼️ Images: {images}\n"
            "🎨 Template: {template}\n\n"
            "💡 New one: /new"
        ),
        "again_prompt":   "Make another one?",

        "goal_education": "🎓 Education",
        "goal_business":  "💼 Business",
        "goal_report":    "📊 Report",
        "goal_speech":    "🎤 Speech",
        "goal_startup":   "🚀 Startup",

        "img_none":  "❌ No images",
        "img_every": "🖼️ Every slide",
        "img_2":     "🖼️ Every 2nd",
        "img_3":     "🖼️ Every 3rd",

        "ai_intro":  "🧠 Quick AI mode.\n\nJust send the topic — the bot picks everything else.",
        "text_intro": "📄 Slides from text.\n\nPaste your text (max {max_chars} chars).",
        "text_too_long": "❌ Text too long ({n}). Max {max_chars}.",
        "file_intro": "📎 Presentation from a file.\n\nSend PDF, Word (.docx), or TXT.\nMax: {max_mb} MB.",
        "file_unsupported": "❌ Unsupported format. PDF / DOCX / TXT only.",
        "file_too_large": "❌ File too big ({mb} MB). Max {max_mb} MB.",
        "file_empty": "❌ No text found in the file.",
        "file_processing": "📥 Reading the file...",

        "my_title":    "🗂 Your presentations:",
        "my_empty":    "🗂 Nothing yet. Create your first one!",
        "recent_title":"⭐️ Last 7 days:",
        "recent_empty":"⭐️ No recent files.",

        "premium_intro": (
            "💎 *Premium*\n\n"
            "🆓 *Free* — 3/month, 10 slides\n\n"
            "💳 *Standard* — 29 000 UZS/month\n• 30 decks\n• 20 slides\n• HD images\n• PDF\n\n"
            "🌟 *Premium* — 79 000 UZS/month\n• ♾ Unlimited\n• 50 slides\n• 50+ templates\n• 4K images\n• 3× faster\n\n"
            "🏢 *Business* — 199 000 UZS/month\n• Branding\n• 100 slides\n• Team of 10\n\n"
            "💳 Card: `{card}`\n📞 Sales: {phone}"
        ),
        "quota_left":    "📊 Quota: {used}/{total} | Plan: *{tier}*",
        "quota_exceeded":(
            "🚫 Free quota ({total}) used up.\n\n"
            "💎 Premium = unlimited. Tap «💎 Premium» in the menu."
        ),

        "help_intro":   "💬 *Help — FAQ*",
        "faq_how":      "🤖 How does the bot work?",
        "faq_format":   "📊 Formats?",
        "faq_lang":     "🌐 Languages?",
        "faq_image":    "🖼️ Where are images from?",
        "faq_privacy":  "🔒 Is my data safe?",
        "faq_refund":   "💸 Refunds?",
        "faq_how_a": (
            "🤖 *How it works:*\n\n"
            "1. You pick topic/language/slide count\n"
            "2. AI (Llama 3.3 via Groq) writes text\n"
            "3. AI generates images\n"
            "4. Bot returns a PPTX\n\n"
            "⏱ ~15–60 seconds."
        ),
        "faq_format_a": "📊 PPTX — everyone\nPDF / DOCX — Premium",
        "faq_lang_a":   "🌐 Slides: UZ / RU / EN. UI same — see Settings.",
        "faq_image_a":  "🖼️ Generated by AI (Pollinations / Flux). All rights yours.",
        "faq_privacy_a":"🔒 Texts go only to Groq. Deleted after 30 days. Never sold.",
        "faq_refund_a": "💸 Within 3 days of purchase — full refund. Contact operator.",

        "support_intro":"👨‍💻 *Contact operator*\n\nType your question — we'll reply within 1-2 hours.",
        "support_ack":  "✅ Sent to operator (#{ticket_id}).",
        "support_admin_header": "🎫 *Ticket #{ticket_id}*\nUser: {name} (id: {user_id})\n@{username}",

        "referral_intro": (
            "🎁 *Invite friends*\n\n"
            "Each signed-up friend = +1 free presentation for you.\n\n"
            "Your link:\n`{link}`\n\n"
            "📊 Invited: *{count}*\n"
            "🎁 Bonus: *{bonus}*"
        ),
        "referral_welcome": "🎁 Invited by {inviter}! They got +1 bonus.",

        "settings_intro": "⚙️ *Settings*",
        "settings_language": "🌐 Interface language",
        "settings_quota":    "📊 My quota",
    },
}


def t(key: str, lang: str = DEFAULT_LANG, **kwargs) -> str:
    """Translate a key. Fallback chain: requested lang → uz → key itself."""
    pool = TRANSLATIONS.get(lang) or TRANSLATIONS[DEFAULT_LANG]
    text = pool.get(key) or TRANSLATIONS[DEFAULT_LANG].get(key, key)
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, IndexError):
            return text
    return text


def menu_key_from_text(text: str) -> str | None:
    """Find which menu_* key matches a user-typed reply-keyboard button text."""
    for lang_dict in TRANSLATIONS.values():
        for key, value in lang_dict.items():
            if key.startswith("menu_") and value == text:
                return key
    return None
