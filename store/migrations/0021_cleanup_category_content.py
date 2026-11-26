from django.db import migrations


CATEGORY_CONTENT_KEYS = [
    'show_categories_section',
    'section_categories_title',
    'quick_cats_title',
    'quick_cats_sub',
]


def remove_category_content(apps, schema_editor):
    HomeSection = apps.get_model('store', 'HomeSection')
    SiteContent = apps.get_model('store', 'SiteContent')
    HomeSection.objects.filter(key='categories').delete()
    SiteContent.objects.filter(key__in=CATEGORY_CONTENT_KEYS).delete()


def restore_category_content(apps, schema_editor):
    HomeSection = apps.get_model('store', 'HomeSection')
    HomeSection.objects.get_or_create(
        key='categories', defaults={'title': 'دسته‌بندی‌ها', 'order': 30}
    )


class Migration(migrations.Migration):

    dependencies = [
        ('store', '0020_remove_comic_category_delete_category'),
    ]

    operations = [
        migrations.RunPython(remove_category_content, restore_category_content),
    ]
