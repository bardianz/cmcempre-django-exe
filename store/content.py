from django import forms

from .models import SiteContent

# هر بخش: toggle = (کلید نمایش، برچسب) — فیلدها: (کلید، برچسب، متن بلند؟، مقدار پیش‌فرض)
CONTENT_SECTIONS = [
    {
        'title': 'هیرو — بنر اصلی',
        'toggle': ('show_hero', 'نمایش بخش هیرو'),
        'fields': [
            ('hero_badge', 'متن نشان بالای عنوان', False, 'خوش اومدی'),
            ('hero_title', 'عنوان — قسمت اول', False, 'کمیک'),
            ('hero_title_highlight', 'عنوان — قسمت دوم (رنگی)', False, 'امپایر'),
            ('hero_subtitle', 'توضیح زیر عنوان', True, 'مرجع کامیک فارسی؛ کامیک‌های مورد علاقه‌ات را آنلاین بخوان، ذخیره کن و هر وقت خواستی به آن‌ها برگرد. از دی‌سی و مارول تا کامیک‌های ایرانی.'),
            ('hero_cta_primary', 'متن دکمه اصلی', False, 'شروع اشتراک'),
            ('hero_cta_secondary', 'متن دکمه دوم', False, 'مشاهده ویژه‌ها'),
        ],
    },
    {
        'title': 'کارت‌های دسترسی سریع (موقتاً غیرفعال)',
        'toggle': ('show_quick', 'نمایش کارت‌های دسترسی سریع'),
        'fields': [
            ('quick_new_title', 'جدیدترین‌ها — عنوان', False, 'جدیدترین‌ها'),
            ('quick_new_sub', 'جدیدترین‌ها — زیرعنوان', False, 'تازه‌های مرجع'),
            ('quick_deals_title', 'ویژه‌ها — عنوان', False, 'ویژه‌ها'),
            ('quick_deals_sub', 'ویژه‌ها — زیرعنوان', False, 'پیشنهاد سردبیر'),
            ('quick_free_title', 'اشتراک — عنوان', False, 'اشتراک'),
            ('quick_free_sub', 'اشتراک — زیرعنوان', False, 'دسترسی به کل آرشیو'),
        ],
    },
    {
        'title': 'بخش ویژه‌ها',
        'toggle': ('show_featured_section', 'نمایش بخش ویژه‌ها'),
        'fields': [
            ('section_featured_title', 'عنوان بخش', False, 'ویژه‌ها'),
        ],
    },
    {
        'title': 'بخش شخصیت‌ها',
        'toggle': ('show_characters_section', 'نمایش بخش شخصیت‌های محبوب'),
        'fields': [
            ('section_characters_title', 'عنوان بخش', False, 'شخصیت‌های محبوب'),
        ],
    },
    {
        'title': 'بخش تخفیف‌های داغ',
        'toggle': ('show_deals_section', 'نمایش بخش تخفیف‌های داغ'),
        'fields': [
            ('section_deals_title', 'عنوان بخش', False, 'پیشنهادهای سردبیر'),
        ],
    },
    {
        'title': 'بخش جدیدترین کامیک‌ها',
        'toggle': ('show_latest_section', 'نمایش بخش جدیدترین کامیک‌ها'),
        'fields': [
            ('section_latest_title', 'عنوان بخش', False, 'جدیدترین کامیک‌ها'),
        ],
    },
    {
        'title': 'بنر دعوت پایانی (CTA)',
        'toggle': ('show_cta', 'نمایش بنر دعوت پایانی'),
        'fields': [
            ('cta_title', 'عنوان', False, 'آرشیو کامیک فارسی، همیشه در دسترس'),
            ('cta_text', 'توضیح', True, 'با یک اشتراک به همه کامیک‌ها و خواننده آنلاین دسترسی داشته باش — بدون خرید تک‌کامیک.'),
            ('cta_button', 'متن دکمه', False, 'مشاهده اشتراک‌ها'),
        ],
    },
    {
        'title': 'فوتر',
        'toggle': ('show_footer', 'نمایش فوتر سایت'),
        'fields': [
            ('footer_about', 'توضیح زیر لوگو', True, 'مرجع کامیک فارسی؛ کامیک‌های مورد علاقه‌ات را آنلاین بخوان، ذخیره کن و هر وقت خواستی به آن‌ها برگرد.'),
            ('footer_bottom', 'متن کپی‌رایت', False, '© ۱۴۰۵ کمیک امپایر — تقدیم به کلیه علاقمندان حوزه کامیک'),
        ],
    },
    {
        'title': 'صفحه درباره ما',
        'fields': [
            ('about_title', 'عنوان صفحه', False, 'درباره کمیک امپایر'),
            ('about_intro', 'معرفی کوتاه', True, 'کمیک امپایر مرجع کامیک فارسی است؛ جایی که دنیاهای دی‌سی، مارول و کمیک‌های اورجینال ایرانی در آن کنار هم جمع شده‌اند.'),
            ('about_story_title', 'عنوان بخش داستان', False, 'داستان ما'),
            ('about_story_text', 'متن داستان', True, 'کمیک امپایر از عشق به دنیای کامیک متولد شد. هدف ما ساده است: دسترسی آسان، مطالعه راحت و آرشیوی همیشگی برای هر کسی که کامیک دوست دارد. ما باور داریم داستان‌های مصور فقط سرگرمی نیستند؛ یک فرهنگ‌اند و باید برای همه در دسترس باشند.'),
            ('about_team_title', 'عنوان بخش تیم', False, 'تیم کمیک امپایر'),
            ('team1_name', 'نام عضو اول تیم', False, 'ابوالفضل قلی نژاد'),
            ('team1_role', 'نقش عضو اول تیم', False, 'سردبیر و مدیر آرشیو'),
            ('team1_bio', 'بیوگرافی عضو اول تیم', True, 'من ابوالفضل قلی نژاد، سردبیر وبسایت و مدیر آرشیو کمیک امپایر هستم! من از حدود سال 2016 به حوزه کمیک علاقه‌مند شدم و اول از همه فقط دنبال فیلم و سریال های کمیک بوکی و فکت های کمیکی بودم که به مرور این علاقه بیشتر شد و سمت مطالعه خود کمیک ها هم رفت. البته که حوزه اصلی فعالیت من، در زمینه سئو و مدیریت محتوا هستش. به خاطر علاقه ای که من نسبت به این حوزه داشتم، تصمیم گرفتم تا یه سایت توی این زمینه و برای علاقمندان حوزه کمیک راه اندازی کنم و اینطوری شد که مرد کمیکی ظهور کرد.'),
            ('team2_name', 'نام عضو دوم تیم', False, 'بردیا نیک بخش'),
            ('team2_role', 'نقش عضو دوم تیم', False, 'مهندس نرم افزار و برنامه نویس'),
            ('team2_bio', 'بیوگرافی عضو دوم تیم', True, 'من بردیا نیک بخش، توسعه‌دهنده و برنامه نویس کمیک امپایر هستم و از سال 2019 وارد حوزه مهندسی کامپیوتر شدم. فعالیت خودم رو با برنامه‌نویسی اپلیکیشن‌های دسکتاپ و ویندوزی شروع کردم و در حوزه‌های برنامه‌نویسی وب و موبایل، در شرکت‌های مختلفی تجربه کسب کردم. از ساختن چیزهای جدید لذت می‌برم و در سال 2024 مدرک کارشناسی مهندسی کامپیوتر رو گرفتم. در حال حاضر هم بیشتر روی پروژه‌های هوش مصنوعی و ماشین لرنینگ کار می‌کنم.'),
        ],
    },
    {
        'title': 'صفحه تماس با ما',
        'fields': [
            ('contact_title', 'عنوان صفحه', False, 'تماس با ما'),
            ('contact_intro', 'توضیح کوتاه', True, 'سوالی داری یا پیشنهادی برای مرجع کامیک؟ از طریق فرم زیر یا راه‌های ارتباطی برایمان پیام بفرست.'),
            ('contact_email', 'ایمیل', False, 'support@comicempire.ir'),
            ('contact_phone', 'تلفن', False, '011-44712345'),
            ('contact_address', 'آدرس', False, 'محمودآباد، خیابان آزادی، پلاک 1234'),
            ('contact_instagram', 'اینستاگرام (آیدی بدون @)', False, 'comicempire'),
            ('contact_telegram', 'تلگرام (آیدی بدون @)', False, 'comicempire'),
        ],
    },
    {
        'title': 'صفحه دانلود اپلیکیشن',
        'fields': [
            ('app_title', 'عنوان صفحه', False, 'اپلیکیشن کمیک امپایر'),
            ('app_intro', 'معرفی کوتاه', True, 'کامیک‌هایت را همه‌جا همراه داشته باش! اپلیکیشن کمیک امپایر را برای اندروید یا ویندوز دانلود کن و هر وقت خواستی بخوان.'),
            ('app_android_version', 'نسخه اندروید', False, 'v1.0.0'),
            ('app_android_size', 'حجم اندروید', False, '۲۴ مگابایت'),
            ('app_windows_version', 'نسخه ویندوز', False, 'v1.0.0'),
            ('app_windows_size', 'حجم ویندوز', False, '۶۸ مگابایت'),
        ],
    },
]

DEFAULTS = {key: default for section in CONTENT_SECTIONS for key, _label, _long, default in section['fields']}
VISIBILITY_DEFAULTS = {section['toggle'][0]: '1' for section in CONTENT_SECTIONS if section.get('toggle')}


def get_site_content():
    stored = dict(SiteContent.objects.values_list('key', 'value'))
    content = {key: (stored.get(key) or default) for key, default in DEFAULTS.items()}
    for key, default in VISIBILITY_DEFAULTS.items():
        content[key] = (stored.get(key) or default) == '1'
    return content


def build_content_form():
    fields = {}
    for section in CONTENT_SECTIONS:
        if section.get('toggle'):
            toggle_key, toggle_label = section['toggle']
            fields[toggle_key] = forms.BooleanField(label=toggle_label, required=False)
        for key, label, long_text, _default in section['fields']:
            widget = forms.Textarea(attrs={'class': 'field', 'rows': 3}) if long_text else forms.TextInput(attrs={'class': 'field'})
            fields[key] = forms.CharField(label=label, required=False, widget=widget)
    return type('HomeContentForm', (forms.Form,), fields)
