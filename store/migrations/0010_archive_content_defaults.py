from django.db import migrations


CONTACT_UPDATES = {
    'contact_phone': '011-44712345',
    'contact_address': 'محمودآباد، خیابان آزادی، پلاک 1234',
}

VALUE_REPLACEMENTS = {
    'contact_intro': (
        'سوالی داری یا پیشنهادی برای فروشگاه؟ از طریق فرم زیر یا راه‌های ارتباطی برایمان پیام بفرست.',
        'سوالی داری یا پیشنهادی برای مرجع کامیک؟ از طریق فرم زیر یا راه‌های ارتباطی برایمان پیام بفرست.',
    ),
    'footer_about': (
        'فروشگاه کامیک دیجیتال؛ بدون هیچ محدودیتی کامیک‌های مورد علاقه‌ات را بخر، دانلود کن و بخوان.',
        'مرجع کامیک فارسی؛ کامیک‌های مورد علاقه‌ات را آنلاین بخوان، ذخیره کن و هر وقت خواستی به آن‌ها برگرد.',
    ),
    'about_intro': (
        'کمیک امپایر فروشگاه دیجیتال کامیک است؛ جایی که دنیاهای دی‌سی، مارول و کامیک‌های اورجینال ایرانی در آن کنار هم جمع شده‌اند.',
        'کمیک امپایر مرجع کامیک فارسی است؛ جایی که دنیاهای دی‌سی، مارول و کامیک‌های اورجینال ایرانی در آن کنار هم جمع شده‌اند.',
    ),
    'about_story_text': (
        'کمیک امپایر از عشق به دنیای کامیک متولد شد. هدف ما ساده است: دسترسی آسان، خرید راحت و دانلود همیشگی برای هر کسی که کامیک دوست دارد. ما باور داریم داستان‌های مصور فقط سرگرمی نیستند؛ یک فرهنگ‌اند و باید برای همه در دسترس باشند.',
        'کمیک امپایر از عشق به دنیای کامیک متولد شد. هدف ما ساده است: دسترسی آسان، مطالعه راحت و آرشیوی همیشگی برای هر کسی که کامیک دوست دارد. ما باور داریم داستان‌های مصور فقط سرگرمی نیستند؛ یک فرهنگ‌اند و باید برای همه در دسترس باشند.',
    ),
    'section_featured_title': ('ویژه‌های فروشگاه', 'ویژه‌ها'),
    'section_deals_title': ('تخفیف‌های داغ', 'پیشنهادهای سردبیر'),
    'team1_role': ('سردبیر و مدیر فروشگاه', 'سردبیر و مدیر آرشیو'),
}


def archive_defaults(apps, schema_editor):
    SiteContent = apps.get_model('store', 'SiteContent')
    for key, value in CONTACT_UPDATES.items():
        SiteContent.objects.filter(key=key).update(value=value)
    for key, (old, new) in VALUE_REPLACEMENTS.items():
        SiteContent.objects.filter(key=key, value=old).update(value=new)
    for row in SiteContent.objects.filter(key='team1_bio'):
        if 'مدیر فروشگاه' in row.value:
            row.value = row.value.replace('مدیر فروشگاه', 'مدیر آرشیو')
            row.save(update_fields=['value'])


class Migration(migrations.Migration):

    dependencies = [
        ('store', '0009_creator_subscriptionplan_season_episode_subscription_and_more'),
    ]

    operations = [
        migrations.RunPython(archive_defaults, migrations.RunPython.noop),
    ]
