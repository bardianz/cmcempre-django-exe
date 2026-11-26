from django.conf import settings
from django.db import models


COLOR_CHOICES = [
    ('orange', 'نارنجی'),
    ('purple', 'بنفش'),
    ('pink', 'صورتی'),
    ('cyan', 'فیروزه‌ای'),
    ('red', 'قرمز'),
    ('green', 'سبز'),
]

ROLE_CHOICES = [
    ('hero', 'قهرمان'),
    ('antihero', 'ضدقهرمان'),
    ('villain', 'شرور'),
    ('side', 'شخصیت فرعی'),
]

def file_extension(name):
    """Return a lowercase extension from a file name or URL (query string ignored)."""
    cleaned = (name or '').split('?', 1)[0].split('#', 1)[0]
    base = cleaned.rsplit('/', 1)[-1]
    return base.rsplit('.', 1)[-1].lower() if '.' in base else ''


CREDIT_ROLE_CHOICES = [
    ('writer', 'نویسنده'),
    ('artist', 'طراح'),
    ('penciler', 'مدادکار'),
    ('inker', 'جوهرزن'),
    ('colorist', 'رنگ‌آمیز'),
    ('letterer', 'حروف‌چین'),
    ('cover', 'طراح کاور'),
    ('editor', 'ویراستار'),
    ('publisher', 'ناشر'),
    ('translator', 'مترجم'),
    ('other', 'سایر'),
]


class Character(models.Model):
    name = models.CharField(max_length=120, verbose_name='نام شخصیت')
    slug = models.SlugField(unique=True, allow_unicode=True, verbose_name='اسلاگ')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='hero', verbose_name='نقش')
    description = models.TextField(blank=True, verbose_name='توضیحات')
    image = models.ImageField(upload_to='characters/', blank=True, verbose_name='تصویر')
    image_alt = models.CharField(max_length=200, blank=True, verbose_name='متن جایگزین تصویر (alt)')
    color = models.CharField(max_length=20, choices=COLOR_CHOICES, default='purple', verbose_name='رنگ آواتار')

    class Meta:
        ordering = ['name']
        verbose_name = 'شخصیت'
        verbose_name_plural = 'شخصیت‌ها'

    def __str__(self):
        return self.name

    @property
    def initial(self):
        return (self.name[:1] or '؟').upper()


class Creator(models.Model):
    name = models.CharField(max_length=120, verbose_name='نام')
    slug = models.SlugField(unique=True, allow_unicode=True, verbose_name='اسلاگ')
    role = models.CharField(
        max_length=20, choices=CREDIT_ROLE_CHOICES, default='writer', verbose_name='نقش اصلی'
    )
    bio = models.TextField(blank=True, verbose_name='بیوگرافی')
    photo = models.ImageField(upload_to='creators/', blank=True, verbose_name='تصویر')
    photo_alt = models.CharField(max_length=200, blank=True, verbose_name='متن جایگزین تصویر (alt)')
    is_active = models.BooleanField(default=True, verbose_name='فعال')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')

    class Meta:
        ordering = ['name']
        verbose_name = 'عامل'
        verbose_name_plural = 'عوامل'

    def __str__(self):
        return self.name

    @property
    def initial(self):
        return (self.name[:1] or '؟').upper()


class Publisher(models.Model):
    name = models.CharField(max_length=150, verbose_name='نام ناشر')
    slug = models.SlugField(unique=True, allow_unicode=True, verbose_name='اسلاگ')
    description = models.TextField(blank=True, verbose_name='توضیحات')
    logo = models.ImageField(upload_to='publishers/', blank=True, verbose_name='لوگو / تصویر')
    logo_alt = models.CharField(max_length=200, blank=True, verbose_name='متن جایگزین تصویر (alt)')
    order = models.PositiveIntegerField(default=0, verbose_name='ترتیب نمایش')
    is_active = models.BooleanField(default=True, verbose_name='فعال')

    class Meta:
        ordering = ['order', 'name']
        verbose_name = 'ناشر'
        verbose_name_plural = 'ناشران'

    def __str__(self):
        return self.name

    @property
    def initial(self):
        return (self.name[:1] or '؟').upper()


class Comic(models.Model):
    title = models.CharField(max_length=200, verbose_name='عنوان')
    slug = models.SlugField(unique=True, allow_unicode=True, verbose_name='اسلاگ')
    cover = models.ImageField(upload_to='covers/', verbose_name='کاور')
    cover_alt = models.CharField(max_length=200, blank=True, verbose_name='متن جایگزین کاور (alt)')
    description = models.TextField(verbose_name='توضیحات')
    characters = models.ManyToManyField(
        Character, related_name='comics', blank=True, verbose_name='شخصیت‌های حاضر'
    )
    labels = models.ManyToManyField(
        'ComicLabel', related_name='comics', blank=True, verbose_name='برچسب‌ها'
    )
    publisher_name = models.CharField(max_length=120, blank=True, verbose_name='نام ناشر (قدیمی)')
    publisher = models.ForeignKey(
        Publisher, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='comics', verbose_name='ناشر',
    )
    groups = models.ManyToManyField(
        'ComicGroup', related_name='comics', blank=True, verbose_name='گروه‌ها',
    )
    translator = models.CharField(max_length=200, blank=True, verbose_name='مترجم')
    cleaner = models.CharField(max_length=200, blank=True, verbose_name='کلینر')
    typist = models.CharField(max_length=200, blank=True, verbose_name='تایپیست')
    cover_artist = models.CharField(max_length=200, blank=True, verbose_name='کاور')
    page_count = models.PositiveIntegerField(default=0, verbose_name='تعداد صفحات')
    release_date = models.DateField(null=True, blank=True, verbose_name='تاریخ انتشار')
    price = models.DecimalField(max_digits=10, decimal_places=0, default=0, verbose_name='قیمت (تومان)')
    discount = models.PositiveIntegerField(default=0, verbose_name='تخفیف (٪)')
    file = models.FileField(upload_to='files/', blank=True, verbose_name='فایل کامیک (قدیمی)')
    download_url = models.URLField(
        max_length=1000, blank=True, verbose_name='لینک مطالعه آنلاین',
        help_text='لینک مستقیم فایل CBR، CBZ، ZIP یا PDF. این لینک فقط در پنل نمایش داده می‌شود.',
    )
    is_featured = models.BooleanField(default=False, verbose_name='ویژه')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'کامیک'
        verbose_name_plural = 'کامیک‌ها'

    def __str__(self):
        return self.title

    @property
    def is_free(self):
        return self.price == 0

    @property
    def final_price(self):
        if self.discount:
            return int(self.price * (100 - self.discount) / 100)
        return int(self.price)

    @property
    def has_seasons(self):
        return self.seasons.exists()

    @property
    def published_seasons(self):
        return self.seasons.filter(is_published=True)

    @property
    def has_reader_source(self):
        return bool(self.download_url or self.file)

    @property
    def source_extension(self):
        return file_extension(self.download_url) or file_extension(self.file.name if self.file else '')

    @property
    def publisher_title(self):
        return self.publisher.name if self.publisher else self.publisher_name


class ComicGroup(models.Model):
    name = models.CharField(max_length=160, verbose_name='نام گروه')
    slug = models.SlugField(unique=True, allow_unicode=True, verbose_name='اسلاگ')
    description = models.TextField(blank=True, verbose_name='توضیحات')
    image = models.ImageField(upload_to='groups/', blank=True, verbose_name='تصویر')
    image_alt = models.CharField(max_length=200, blank=True, verbose_name='متن جایگزین تصویر (alt)')
    order = models.PositiveIntegerField(default=0, verbose_name='ترتیب نمایش')
    is_active = models.BooleanField(default=True, verbose_name='فعال')

    class Meta:
        ordering = ['order', 'name']
        verbose_name = 'گروه کامیک'
        verbose_name_plural = 'گروه‌های کامیک'

    def __str__(self):
        return self.name

    @property
    def initial(self):
        return (self.name[:1] or '؟').upper()


class Season(models.Model):
    comic = models.ForeignKey(Comic, on_delete=models.CASCADE, related_name='seasons', verbose_name='کامیک')
    number = models.PositiveIntegerField(default=1, verbose_name='شماره فصل')
    title = models.CharField(max_length=160, blank=True, verbose_name='عنوان فصل')
    description = models.TextField(blank=True, verbose_name='توضیحات')
    is_published = models.BooleanField(default=True, verbose_name='منتشر شده')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')

    class Meta:
        ordering = ['number', 'id']
        verbose_name = 'فصل'
        verbose_name_plural = 'فصل‌ها'
        constraints = [
            models.UniqueConstraint(fields=['comic', 'number'], name='unique_comic_season_number'),
        ]

    def __str__(self):
        return self.display_title

    @property
    def display_title(self):
        return self.title or f'فصل {self.number}'


class Episode(models.Model):
    season = models.ForeignKey(Season, on_delete=models.CASCADE, related_name='episodes', verbose_name='فصل')
    number = models.PositiveIntegerField(default=1, verbose_name='شماره اپیزود')
    title = models.CharField(max_length=160, verbose_name='عنوان اپیزود')
    description = models.TextField(blank=True, verbose_name='توضیحات')
    file = models.FileField(upload_to='episodes/', blank=True, verbose_name='فایل اپیزود (قدیمی)')
    download_url = models.URLField(
        max_length=1000, blank=True, verbose_name='لینک مطالعه آنلاین',
        help_text='لینک مستقیم فایل CBR، CBZ، ZIP یا PDF. این لینک فقط در پنل نمایش داده می‌شود.',
    )
    page_count = models.PositiveIntegerField(default=0, verbose_name='تعداد صفحات')
    is_published = models.BooleanField(default=True, verbose_name='منتشر شده')
    published_at = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ انتشار')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')

    class Meta:
        ordering = ['number', 'id']
        verbose_name = 'اپیزود'
        verbose_name_plural = 'اپیزودها'
        constraints = [
            models.UniqueConstraint(fields=['season', 'number'], name='unique_season_episode_number'),
        ]

    def __str__(self):
        return f'{self.season.display_title} — {self.title}'

    @property
    def display_title(self):
        return f'قسمت {self.number}: {self.title}'

    @property
    def has_reader_source(self):
        return bool(self.download_url or self.file)

    @property
    def extension(self):
        return file_extension(self.download_url) or file_extension(self.file.name if self.file else '')


class ComicCredit(models.Model):
    comic = models.ForeignKey(Comic, on_delete=models.CASCADE, related_name='credits', verbose_name='کامیک')
    creator = models.ForeignKey(Creator, on_delete=models.CASCADE, related_name='credits', verbose_name='عامل')
    role = models.CharField(max_length=20, choices=CREDIT_ROLE_CHOICES, verbose_name='نقش')
    order = models.PositiveIntegerField(default=0, verbose_name='ترتیب')

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'عامل کامیک'
        verbose_name_plural = 'عوامل کامیک'
        constraints = [
            models.UniqueConstraint(fields=['comic', 'creator', 'role'], name='unique_comic_creator_role'),
        ]

    def __str__(self):
        return f'{self.creator.name} — {self.get_role_display()}'


class Favorite(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='favorites', verbose_name='کاربر'
    )
    comic = models.ForeignKey(Comic, on_delete=models.CASCADE, related_name='favorites', verbose_name='کامیک')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ افزودن')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'علاقه‌مندی'
        verbose_name_plural = 'علاقه‌مندی‌ها'
        constraints = [
            models.UniqueConstraint(fields=['user', 'comic'], name='unique_user_favorite'),
        ]

    def __str__(self):
        return f'{self.user.username} — {self.comic.title}'


class SiteContent(models.Model):
    key = models.CharField(max_length=100, unique=True, verbose_name='کلید')
    value = models.TextField(blank=True, verbose_name='مقدار')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='آخرین ویرایش')

    class Meta:
        verbose_name = 'محتوای سایت'
        verbose_name_plural = 'محتوای سایت'

    def __str__(self):
        return self.key


class ContactMessage(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name='contact_messages', verbose_name='کاربر',
    )
    name = models.CharField(max_length=120, verbose_name='نام')
    email = models.EmailField(verbose_name='ایمیل')
    subject = models.CharField(max_length=160, blank=True, verbose_name='موضوع')
    message = models.TextField(verbose_name='متن پیام')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'پیام تماس'
        verbose_name_plural = 'پیام‌های تماس'

    def __str__(self):
        return f'{self.name} — {self.email}'


def human_file_size(size):
    try:
        size = int(size)
    except (TypeError, ValueError):
        return ''
    if size < 1024:
        return f'{size} بایت'
    if size < 1024 * 1024:
        return f'{size / 1024:.0f} کیلوبایت'
    return f'{size / (1024 * 1024):.1f} مگابایت'


class AppRelease(models.Model):
    PLATFORM_CHOICES = [
        ('android', 'اندروید'),
        ('windows', 'ویندوز'),
    ]

    platform = models.CharField(max_length=20, choices=PLATFORM_CHOICES, verbose_name='پلتفرم')
    version = models.CharField(max_length=40, verbose_name='نسخه')
    file = models.FileField(upload_to='app/', verbose_name='فایل نصبی')
    size = models.CharField(max_length=40, blank=True, verbose_name='حجم فایل')
    changelog = models.TextField(blank=True, verbose_name='تغییرات این نسخه')
    is_active = models.BooleanField(default=True, verbose_name='فعال')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ انتشار')

    class Meta:
        ordering = ['-created_at', '-id']
        verbose_name = 'نسخه اپلیکیشن'
        verbose_name_plural = 'نسخه‌های اپلیکیشن'
        constraints = [
            models.UniqueConstraint(fields=['platform', 'version'], name='unique_app_platform_version'),
        ]

    def __str__(self):
        return f'{self.get_platform_display()} — {self.version}'

    def save(self, *args, **kwargs):
        if self.file and not self.size:
            try:
                self.size = human_file_size(self.file.size)
            except (OSError, ValueError):
                self.size = ''
        super().save(*args, **kwargs)

    @property
    def download_name(self):
        return self.file.name.rsplit('/', 1)[-1] if self.file else ''


class SubscriptionPlan(models.Model):
    name = models.CharField(max_length=100, verbose_name='نام پلن')
    duration_days = models.PositiveIntegerField(default=30, verbose_name='مدت (روز)')
    price = models.DecimalField(max_digits=10, decimal_places=0, default=0, verbose_name='قیمت (تومان)')
    description = models.TextField(blank=True, verbose_name='توضیحات')
    order = models.PositiveIntegerField(default=0, verbose_name='ترتیب نمایش')
    is_active = models.BooleanField(default=True, verbose_name='فعال')

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'پلن اشتراک'
        verbose_name_plural = 'پلن‌های اشتراک'

    def __str__(self):
        return self.name

    @property
    def duration_label(self):
        if self.duration_days % 30 == 0:
            months = self.duration_days // 30
            return f'{months} ماهه'
        return f'{self.duration_days} روزه'


class Subscription(models.Model):
    STATUS_CHOICES = [
        ('pending', 'در انتظار پرداخت'),
        ('active', 'فعال'),
        ('expired', 'منقضی شده'),
        ('cancelled', 'لغو شده'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='subscriptions', verbose_name='کاربر'
    )
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.PROTECT, related_name='subscriptions', verbose_name='پلن')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='وضعیت')
    price = models.DecimalField(max_digits=10, decimal_places=0, default=0, verbose_name='مبلغ')
    starts_at = models.DateTimeField(null=True, blank=True, verbose_name='شروع')
    expires_at = models.DateTimeField(null=True, blank=True, verbose_name='پایان')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')
    paid_at = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ پرداخت')
    payment_track_id = models.CharField(max_length=100, blank=True, verbose_name='شناسه تراکنش زیبال')
    payment_ref_id = models.CharField(max_length=100, blank=True, verbose_name='شماره پیگیری بانکی')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'اشتراک'
        verbose_name_plural = 'اشتراک‌ها'

    def __str__(self):
        return f'{self.user.username} — {self.plan.name}'

    @property
    def is_active(self):
        from django.utils import timezone
        return self.status == 'active' and bool(self.expires_at) and self.expires_at > timezone.now()


class ComicLabel(models.Model):
    name = models.CharField(max_length=60, verbose_name='نام برچسب')
    slug = models.SlugField(unique=True, allow_unicode=True, verbose_name='اسلاگ')
    color = models.CharField(max_length=7, default='#8b5cf6', verbose_name='رنگ پس‌زمینه')
    text_color = models.CharField(max_length=7, default='#ffffff', verbose_name='رنگ متن')
    order = models.PositiveIntegerField(default=0, verbose_name='ترتیب نمایش')
    is_active = models.BooleanField(default=True, verbose_name='فعال')

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'برچسب کامیک'
        verbose_name_plural = 'برچسب‌های کامیک'

    def __str__(self):
        return self.name


class HomeSection(models.Model):
    key = models.SlugField(max_length=60, unique=True, verbose_name='کلید')
    title = models.CharField(max_length=150, blank=True, verbose_name='عنوان سفارشی')
    order = models.PositiveIntegerField(default=0, verbose_name='ترتیب نمایش')
    is_active = models.BooleanField(default=True, verbose_name='فعال')

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'سکشن صفحه اصلی'
        verbose_name_plural = 'سکشن‌های صفحه اصلی'

    def __str__(self):
        return self.title or self.key


class SeoSetting(models.Model):
    site_name = models.CharField(max_length=120, blank=True, default='کمیک امپایر', verbose_name='نام سایت')
    default_title = models.CharField(max_length=200, blank=True, verbose_name='عنوان پیش‌فرض')
    title_template = models.CharField(
        max_length=200, blank=True, default='{title} | {site}',
        verbose_name='قالب عنوان', help_text='از {title} و {site} استفاده کنید.'
    )
    default_description = models.TextField(blank=True, verbose_name='توضیح متا پیش‌فرض')
    default_keywords = models.TextField(blank=True, verbose_name='کلمات کلیدی پیش‌فرض')
    canonical_base = models.URLField(blank=True, verbose_name='دامنه اصلی (canonical)')
    robots_index = models.BooleanField(default=True, verbose_name='اجازه ایندکس شدن')
    robots_follow = models.BooleanField(default=True, verbose_name='دنبال کردن لینک‌ها')
    robots_txt = models.TextField(blank=True, verbose_name='محتوای robots.txt')
    og_title = models.CharField(max_length=200, blank=True, verbose_name='عنوان Open Graph')
    og_description = models.TextField(blank=True, verbose_name='توضیح Open Graph')
    og_image = models.ImageField(upload_to='seo/', blank=True, verbose_name='تصویر Open Graph')
    twitter_card = models.CharField(
        max_length=30, default='summary_large_image', verbose_name='نوع Twitter Card',
        choices=[('summary', 'خلاصه'), ('summary_large_image', 'تصویر بزرگ')],
    )
    twitter_site = models.CharField(max_length=80, blank=True, verbose_name='اکانت توییتر (با @)')
    google_verification = models.CharField(max_length=200, blank=True, verbose_name='کد تأیید گوگل')
    bing_verification = models.CharField(max_length=200, blank=True, verbose_name='کد تأیید بینگ')
    ga_measurement_id = models.CharField(max_length=40, blank=True, verbose_name='شناسه GA4')
    gtm_id = models.CharField(max_length=40, blank=True, verbose_name='شناسه Google Tag Manager')
    custom_head = models.TextField(blank=True, verbose_name='کد سفارشی در <head>')
    structured_data = models.BooleanField(default=True, verbose_name='افزودن داده ساختاریافته')
    sitemap_enabled = models.BooleanField(default=True, verbose_name='فعال بودن sitemap.xml')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='آخرین ویرایش')

    class Meta:
        verbose_name = 'تنظیمات سئو'
        verbose_name_plural = 'تنظیمات سئو'

    def __str__(self):
        return 'تنظیمات سئو'

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def build_title(self, title):
        template = self.title_template or '{title} | {site}'
        return template.replace('{title}', title or '').replace('{site}', self.site_name or '').strip(' |')


class SeoOverride(models.Model):
    path = models.CharField(
        max_length=200, unique=True, verbose_name='مسیر صفحه',
        help_text='مثال: /about/ یا /comic/my-comic/',
    )
    title = models.CharField(max_length=200, blank=True, verbose_name='عنوان')
    description = models.TextField(blank=True, verbose_name='توضیح متا')
    keywords = models.TextField(blank=True, verbose_name='کلمات کلیدی')
    og_image = models.ImageField(upload_to='seo/', blank=True, verbose_name='تصویر اشتراک‌گذاری')
    noindex = models.BooleanField(default=False, verbose_name='noindex')
    is_active = models.BooleanField(default=True, verbose_name='فعال')

    class Meta:
        ordering = ['path']
        verbose_name = 'تنظیم سئوی صفحه'
        verbose_name_plural = 'تنظیمات سئوی صفحات'

    def __str__(self):
        return self.path

