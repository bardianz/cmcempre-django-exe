from django.db import migrations

SECTIONS = [
    ('hero', 'هیرو — بنر اصلی', 10),
    ('quick', 'کارت‌های دسترسی سریع', 20),
    ('featured', 'ویژه‌های فروشگاه', 30),
    ('categories', 'دسته‌بندی‌ها', 40),
    ('characters', 'شخصیت‌های محبوب', 50),
    ('deals', 'تخفیف‌های داغ', 60),
    ('latest', 'جدیدترین کامیک‌ها', 70),
    ('cta', 'بنر دعوت پایانی', 80),
]


def seed(apps, schema_editor):
    HomeSection = apps.get_model('store', 'HomeSection')
    SeoSetting = apps.get_model('store', 'SeoSetting')
    for key, title, order in SECTIONS:
        HomeSection.objects.get_or_create(key=key, defaults={'title': title, 'order': order})
    SeoSetting.objects.get_or_create(pk=1)


def unseed(apps, schema_editor):
    HomeSection = apps.get_model('store', 'HomeSection')
    HomeSection.objects.filter(key__in=[key for key, _title, _order in SECTIONS]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('store', '0005_bundle_comiclabel_seooverride_seosetting_bundleitem_and_more'),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
