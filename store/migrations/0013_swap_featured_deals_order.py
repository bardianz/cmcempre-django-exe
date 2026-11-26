from django.db import migrations


def swap_order(apps, schema_editor):
    HomeSection = apps.get_model('store', 'HomeSection')
    sections = {
        section.key: section
        for section in HomeSection.objects.filter(key__in=['featured', 'deals'])
    }
    featured = sections.get('featured')
    deals = sections.get('deals')
    if not featured or not deals or featured.order == deals.order:
        return
    featured.order, deals.order = deals.order, featured.order
    featured.save(update_fields=['order'])
    deals.save(update_fields=['order'])


class Migration(migrations.Migration):

    dependencies = [
        ('store', '0012_comic_download_url_episode_download_url_and_more'),
    ]

    operations = [
        migrations.RunPython(swap_order, swap_order),
    ]
