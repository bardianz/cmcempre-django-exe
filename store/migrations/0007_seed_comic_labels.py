from django.db import migrations

LABELS = [
    ('new', 'جدید', '#22c55e', '#06210f', 10),
    ('editor-choice', 'پیشنهاد سردبیر', '#8b5cf6', '#ffffff', 20),
    ('limited', 'محدود', '#f59e0b', '#1f1300', 30),
    ('free', 'رایگان', '#06b6d4', '#002027', 40),
]


def seed(apps, schema_editor):
    ComicLabel = apps.get_model('store', 'ComicLabel')
    for slug, name, color, text_color, order in LABELS:
        ComicLabel.objects.get_or_create(
            slug=slug,
            defaults={
                'name': name,
                'color': color,
                'text_color': text_color,
                'order': order,
                'is_active': True,
            },
        )


def unseed(apps, schema_editor):
    ComicLabel = apps.get_model('store', 'ComicLabel')
    ComicLabel.objects.filter(slug__in=[slug for slug, *_rest in LABELS]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('store', '0006_seed_home_sections'),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
