from django.db import migrations
from django.utils.text import slugify

PREFIXES = ('دانلود کمیک ', 'دانلود کامیک ')


def clean_group_names(apps, schema_editor):
    ComicGroup = apps.get_model('store', 'ComicGroup')

    used_slugs = set()
    for group in ComicGroup.objects.order_by('id'):
        name = group.name.strip()
        for prefix in PREFIXES:
            if name.startswith(prefix):
                name = name[len(prefix):].strip()
                break

        if name and name != group.name:
            group.name = name
            base = slugify(name, allow_unicode=True) or f'group-{group.pk}'
            slug = base
            counter = 2
            while slug in used_slugs or ComicGroup.objects.filter(slug=slug).exclude(pk=group.pk).exists():
                slug = f'{base}-{counter}'
                counter += 1
            group.slug = slug
            group.save(update_fields=['name', 'slug'])

        used_slugs.add(group.slug)


class Migration(migrations.Migration):

    dependencies = [
        ('store', '0017_category_image_alt_character_image_alt_and_more'),
    ]

    operations = [
        migrations.RunPython(clean_group_names, migrations.RunPython.noop),
    ]
