from django.db import migrations


# ناشرانی که در نسخه‌های اولیه به‌صورت متن روی کامیک‌ها ذخیره شده بودند و
# حالا با ناشر رسمی و پیش‌فرض هم‌معنی هستند.
MERGE_MAP = {
    'دی\u200cسی کامیکس': 'کمیک دی سی',
    'مارول کامیکس': 'کمیک مارول',
}


def merge_publishers(apps, schema_editor):
    Publisher = apps.get_model('store', 'Publisher')
    Comic = apps.get_model('store', 'Comic')

    for legacy_name, canonical_name in MERGE_MAP.items():
        canonical = Publisher.objects.filter(name=canonical_name).first()
        if canonical is None:
            continue
        legacy = Publisher.objects.filter(name=legacy_name).exclude(pk=canonical.pk).first()
        if legacy is not None:
            Comic.objects.filter(publisher=legacy).update(publisher=canonical)
            Comic.objects.filter(publisher_name=legacy_name).update(publisher_name=canonical_name)
            legacy.delete()

    # ترتیب ناشران را یکدست می‌کنیم تا ترتیب‌های تکراری (مثل ۱۰ و ۱۰) باقی نماند.
    for index, publisher in enumerate(Publisher.objects.order_by('order', 'id'), start=1):
        new_order = index * 10
        if publisher.order != new_order:
            publisher.order = new_order
            publisher.save(update_fields=['order'])


class Migration(migrations.Migration):

    dependencies = [
        ('store', '0015_publishers_groups_home_sections'),
    ]

    operations = [
        migrations.RunPython(merge_publishers, migrations.RunPython.noop),
    ]
