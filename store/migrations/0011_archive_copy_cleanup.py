from django.db import migrations


# Values that were seeded before the store was converted into an archive.
# Only rows still holding these exact strings are rewritten, so custom copy is preserved.
OLD_VALUES = {
    'about_intro': (
        'کمیک امپایر فروشگاه دیجیتال کامیک است؛ جایی که دنیاهای دی\u200cسی، مارول و کمیک\u200cهای اورجینال ایرانی در آن کنار هم جمع شده\u200cاند.',
        'کمیک امپایر مرجع کامیک فارسی است؛ جایی که دنیاهای دی\u200cسی، مارول و کمیک\u200cهای اورجینال ایرانی در آن کنار هم جمع شده\u200cاند.',
    ),
    'cta_text': (
        'خرید کن، دانلود کن و هر جا که خواستی کامیک بخوان — بدون هیچ محدودیتی.',
        'با یک اشتراک به همه کامیک‌ها و خواننده آنلاین دسترسی داشته باش — بدون خرید تک‌کامیک.',
    ),
    'cta_title': (
        'کتابخانه\u200cی شخصی خودت را بساز',
        'آرشیو کامیک فارسی، همیشه در دسترس',
    ),
    'cta_button': ('شروع کن', 'مشاهده اشتراک‌ها'),
    'hero_cta_primary': ('شروع خرید', 'شروع اشتراک'),
    'hero_subtitle': (
        'بدون هیچ محدودیتی کامیک\u200cهای مورد علاقه\u200cات را بخر، دانلود کن و بخون. هزاران کامیک از دنیای دی\u200cسی، مارول و بیشتر.',
        'مرجع کامیک فارسی؛ کامیک‌های مورد علاقه‌ات را آنلاین بخوان، ذخیره کن و هر وقت خواستی به آن‌ها برگرد. از دی‌سی و مارول تا کامیک‌های ایرانی.',
    ),
    'quick_deals_sub': ('کامیک\u200cهای تخفیف\u200cدار', 'پیشنهاد سردبیر'),
    'quick_deals_title': ('تخفیف\u200cها', 'ویژه‌ها'),
    'quick_free_sub': ('بدون پرداخت بخون', 'دسترسی به کل آرشیو'),
    'quick_free_title': ('رایگان\u200cها', 'اشتراک'),
    'quick_new_sub': ('تازه\u200cهای فروشگاه', 'تازه‌های مرجع'),
}


def update_copy(apps, schema_editor):
    SiteContent = apps.get_model('store', 'SiteContent')
    for key, (old, new) in OLD_VALUES.items():
        SiteContent.objects.filter(key=key, value=old).update(value=new)


class Migration(migrations.Migration):

    dependencies = [
        ('store', '0010_archive_content_defaults'),
    ]

    operations = [
        migrations.RunPython(update_copy, migrations.RunPython.noop),
    ]
