import datetime

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand

from store.models import Character, Comic, Publisher


def make_pdf(title: str) -> bytes:
    text = f"Comic Empire - {title} - Sample File"
    content = f"BT /F1 20 Tf 72 770 Td ({text}) Tj ET".encode('ascii', 'replace')
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(content), content),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b'%PDF-1.4\n')
    offsets = []
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f'{i} 0 obj\n'.encode() + obj + b'\nendobj\n'
    xref_pos = len(out)
    out += f'xref\n0 {len(objects) + 1}\n'.encode()
    out += b'0000000000 65535 f \n'
    for off in offsets:
        out += f'{off:010d} 00000 n \n'.encode()
    out += f'trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF'.encode()
    return bytes(out)


class Command(BaseCommand):
    help = 'ساخت داده‌های نمونه برای فروشگاه'

    def handle(self, *args, **options):
        characters = [
            ('بتمن', 'batman', 'hero', 'شوالیه‌ی تاریکی گاتهام؛ کارآگاهی که در سایه‌ها با جنایت می‌جنگد.', 'purple'),
            ('جوکر', 'joker', 'villain', 'دشمن قسم‌خورده‌ی بتمن؛ مظهر هرج‌ومرج و جنون.', 'green'),
            ('رابین', 'robin', 'side', 'همراه و شاگرد جوان بتمن در نبرد با جرم و جنایت.', 'red'),
            ('سوپرمن', 'superman', 'hero', 'آخرین پسر کریپتون؛ نماد امید و عدالت.', 'cyan'),
            ('لوئیس لین', 'lois-lane', 'side', 'خبرنگار جسور دیلی پلنت و همراه همیشگی سوپرمن.', 'pink'),
            ('لکس لوتر', 'lex-luthor', 'villain', 'نابغه‌ی شرور متروپلیس و دشمن اصلی سوپرمن.', 'purple'),
            ('مرد عنکبوتی', 'spider-man', 'hero', 'پیتر پارکر؛ قهرمان محله‌ی کوئینز با قدرت‌های عنکبوتی.', 'red'),
            ('گرین گابلین', 'green-goblin', 'villain', 'دشمن دیرینه‌ی مرد عنکبوتی بر فراز گلایدر شیطانی‌اش.', 'green'),
            ('پانیشر', 'punisher', 'antihero', 'فرانک کسل؛ انتقام‌جویی بی‌رحم که جنایت را با خشونت پاسخ می‌دهد.', 'orange'),
            ('کینگ‌پین', 'kingpin', 'villain', 'سلطان جنایت‌های شهر؛ قدرتی پنهان پشت نقاب یک تاجر.', 'purple'),
            ('مرد آهنی', 'iron-man', 'hero', 'تونی استارک؛ نابغه‌ای در زره‌ای پیشرفته.', 'orange'),
            ('پپر پاتز', 'pepper-potts', 'side', 'مدیر اجرایی استارک اینداستریز و حامی مرد آهنی.', 'pink'),
            ('قهرمان کویر', 'desert-hero', 'hero', 'نگهبان مرموز شهرهای کویری؛ افسانه‌ای که در شب‌ها بیدار می‌شود.', 'orange'),
            ('بانوی شب', 'night-lady', 'side', 'همراه مرموز قهرمان کویر با شنل فیروزه‌ای.', 'cyan'),
        ]
        char_map = {}
        for name, slug, role, desc, color in characters:
            obj, _ = Character.objects.update_or_create(
                slug=slug, defaults={'name': name, 'role': role, 'description': desc, 'color': color}
            )
            char_map[slug] = obj

        today = datetime.date.today()
        comics = [
            {
                'title': 'بتمن: شوالیه تاریکی',
                'slug': 'batman-dark-knight',
                'cover': 'batman.png',
                'characters': ['batman', 'joker', 'robin'],
                'description': 'گاتهام در آستانه‌ی سقوط است و تنها یک نفر می‌تواند شهر را نجات دهد. '
                               'بتمن در برابر نقشه‌ی شوم جوکر می‌ایستد تا نظم را به خیابان‌ها بازگرداند؛ '
                               'نبردی که مرز میان قهرمان و ضدقهرمان را محو می‌کند.',
                'publisher': 'کمیک دی سی',
                'page_count': 27,
                'price': 120000,
                'discount': 0,
                'featured': True,
                'days_ago': 3,
            },
            {
                'title': 'سوپرمن: آخرین پسر کریپتون',
                'slug': 'superman-last-son',
                'cover': 'superman.png',
                'characters': ['superman', 'lois-lane', 'lex-luthor'],
                'description': 'سوپرمن باید میان دو جهان یکی را انتخاب کند؛ لکس لوتر سلاحی ساخته که '
                               'می‌تواند آخرین پسر کریپتون را برای همیشه نابود کند.',
                'publisher': 'کمیک دی سی',
                'page_count': 24,
                'price': 95000,
                'discount': 20,
                'featured': False,
                'days_ago': 6,
            },
            {
                'title': 'مرد عنکبوتی: بازگشت به خانه',
                'slug': 'spider-man-homecoming',
                'cover': 'spiderman.png',
                'characters': ['spider-man', 'green-goblin'],
                'description': 'پیتر پارکر بین زندگی دانش‌آموزی و مسئولیت‌های قهرمانی گیر افتاده است؛ '
                               'گرین گابلین بازگشته و این بار نقشه‌اش شخصی‌تر از همیشه است.',
                'publisher': 'کمیک مارول',
                'page_count': 30,
                'price': 110000,
                'discount': 0,
                'featured': True,
                'days_ago': 1,
            },
            {
                'title': 'پانیشر شماره ۱',
                'slug': 'punisher-1',
                'cover': 'punisher.png',
                'characters': ['punisher', 'kingpin'],
                'description': 'جنگ فرانک کسل با جنایت وارد فاز جدیدی می‌شود؛ کینگ‌پین تمام نیروهایش را '
                               'برای از میان برداشتن پانیشر به کار گرفته است.',
                'publisher': 'کمیک مارول',
                'page_count': 22,
                'price': 85000,
                'discount': 15,
                'featured': False,
                'days_ago': 9,
            },
            {
                'title': 'مرد آهنی: زره شکسته',
                'slug': 'iron-man-broken-armor',
                'cover': 'ironman.png',
                'characters': ['iron-man', 'pepper-potts'],
                'description': 'زره‌ی تونی استارک از کار افتاده و شهر زیر حمله است؛ او باید بدون '
                               'تکنولوژی‌اش ثابت کند که قهرمان واقعی، خودِ اوست نه زره‌اش.',
                'publisher': 'کمیک مارول',
                'page_count': 26,
                'price': 130000,
                'discount': 10,
                'featured': True,
                'days_ago': 5,
            },
            {
                'title': 'قهرمان کویر: طلوع دو ماه',
                'slug': 'desert-hero-two-moons',
                'cover': 'desert-hero.png',
                'characters': ['desert-hero', 'night-lady'],
                'description': 'در شهری که زیر دو ماه می‌خوابد، قهرمان کویر با شنل فیروزه‌ای‌اش '
                               'در برابر ارواح شنزار می‌ایستد؛ ماجرایی اورجینال از کمیک امپایر.',
                'publisher': 'کمیک امپایر',
                'page_count': 32,
                'price': 0,
                'discount': 0,
                'featured': False,
                'days_ago': 12,
            },
        ]

        for data in comics:
            comic, created = Comic.objects.update_or_create(
                slug=data['slug'],
                defaults={
                    'title': data['title'],
                    'description': data['description'],
                    'publisher_name': data['publisher'],
                    'page_count': data['page_count'],
                    'price': data['price'],
                    'discount': data['discount'],
                    'is_featured': data['featured'],
                    'release_date': today - datetime.timedelta(days=data['days_ago']),
                },
            )
            comic.characters.set([char_map[s] for s in data['characters']])
            comic.publisher = Publisher.objects.filter(name=data['publisher']).first()
            comic.save(update_fields=['publisher'])
            if created or not comic.cover:
                with open(f'media/covers/{data["cover"]}', 'rb') as f:
                    comic.cover.save(data['cover'], ContentFile(f.read()), save=True)
            if not comic.file:
                comic.file.save(f'{data["slug"]}.pdf', ContentFile(make_pdf(data['title'])), save=True)

        if not User.objects.filter(username='demo').exists():
            User.objects.create_superuser('demo', 'demo@example.com', 'demo1234')
            self.stdout.write(self.style.SUCCESS('Demo user created: demo / demo1234'))

        self.stdout.write(self.style.SUCCESS('Seed completed: 14 characters, 6 comics'))
