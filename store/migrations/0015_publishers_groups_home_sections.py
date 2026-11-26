from django.db import migrations
from django.utils.text import slugify


DEFAULT_PUBLISHERS = [
    'کمیک دی سی',
    'کمیک مارول',
    'انتشارات ایمیج کامیکس',
    'انتشارات دارک هورس کمیک',
    'انتشارات idw',
    'انتشارات Boom Studios',
    'انتشارات Archie',
    'انتشارات vertigo',
    'انتشارات valiant',
    'انتشارات Dynamite',
]

DEFAULT_GROUPS = [
    'دانلود کمیک مردان ایکس',
    'دانلود کمیک لیگ عدالت',
    'دانلود کمیک انتقام جویان',
    'دانلود کمیک جوخه انتحاری',
    'دانلود کمیک چهار شگفت انگیز',
    'دانلود کمیک تایتان های نوجوان',
    'دانلود کمیک جاودانه ها',
    'دانلود کمیک بی عدالتی',
    'دانلود کمیک لاکپشت های نینجا',
    'دانلود کمیک آواتار',
]

HOME_SECTIONS = [
    ('publishers', 'انتشارات', 35),
    ('groups', 'گروه‌ها', 45),
]


def _unique_slug(model, name, used):
    base = slugify(name, allow_unicode=True) or 'item'
    slug = base
    counter = 2
    while slug in used or model.objects.filter(slug=slug).exists():
        slug = f'{base}-{counter}'
        counter += 1
    used.add(slug)
    return slug


def seed(apps, schema_editor):
    Publisher = apps.get_model('store', 'Publisher')
    ComicGroup = apps.get_model('store', 'ComicGroup')
    Comic = apps.get_model('store', 'Comic')
    HomeSection = apps.get_model('store', 'HomeSection')

    used_publisher_slugs = set()
    for name in Publisher.objects.values_list('name', flat=True):
        used_publisher_slugs.add(slugify(name, allow_unicode=True))

    # هر نام ناشر قدیمی روی کامیک‌ها به یک رکورد ناشر تبدیل می‌شود.
    legacy_names = (
        Comic.objects.exclude(publisher_name='')
        .values_list('publisher_name', flat=True)
        .distinct()
    )
    for name in legacy_names:
        publisher = Publisher.objects.filter(name=name).first()
        if publisher is None:
            publisher = Publisher.objects.create(
                name=name,
                slug=_unique_slug(Publisher, name, used_publisher_slugs),
                order=(Publisher.objects.count() + 1) * 10,
            )
        Comic.objects.filter(publisher_name=name, publisher__isnull=True).update(publisher=publisher)

    # ناشران پیش‌فرض درخواست‌شده
    for index, name in enumerate(DEFAULT_PUBLISHERS, start=1):
        if Publisher.objects.filter(name=name).exists():
            continue
        Publisher.objects.create(
            name=name,
            slug=_unique_slug(Publisher, name, used_publisher_slugs),
            order=index * 10,
        )

    # گروه‌های پیش‌فرض
    used_group_slugs = set()
    for index, name in enumerate(DEFAULT_GROUPS, start=1):
        if ComicGroup.objects.filter(name=name).exists():
            continue
        ComicGroup.objects.create(
            name=name,
            slug=_unique_slug(ComicGroup, name, used_group_slugs),
            order=index * 10,
        )

    # سکشن‌های صفحه اصلی
    for key, title, order in HOME_SECTIONS:
        HomeSection.objects.get_or_create(
            key=key, defaults={'title': title, 'order': order, 'is_active': True},
        )


class Migration(migrations.Migration):

    dependencies = [
        ('store', '0014_publishers_groups_media_and_comic_meta'),
    ]

    operations = [
        migrations.RunPython(seed, migrations.RunPython.noop),
    ]
