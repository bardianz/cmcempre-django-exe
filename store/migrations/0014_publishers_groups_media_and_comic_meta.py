from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('store', '0013_swap_featured_deals_order'),
    ]

    operations = [
        migrations.CreateModel(
            name='Publisher',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=150, verbose_name='نام ناشر')),
                ('slug', models.SlugField(allow_unicode=True, unique=True, verbose_name='اسلاگ')),
                ('description', models.TextField(blank=True, verbose_name='توضیحات')),
                ('logo', models.ImageField(blank=True, upload_to='publishers/', verbose_name='لوگو / تصویر')),
                ('order', models.PositiveIntegerField(default=0, verbose_name='ترتیب نمایش')),
                ('is_active', models.BooleanField(default=True, verbose_name='فعال')),
            ],
            options={
                'verbose_name': 'ناشر',
                'verbose_name_plural': 'ناشران',
                'ordering': ['order', 'name'],
            },
        ),
        migrations.CreateModel(
            name='ComicGroup',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=160, verbose_name='نام گروه')),
                ('slug', models.SlugField(allow_unicode=True, unique=True, verbose_name='اسلاگ')),
                ('description', models.TextField(blank=True, verbose_name='توضیحات')),
                ('image', models.ImageField(blank=True, upload_to='groups/', verbose_name='تصویر')),
                ('order', models.PositiveIntegerField(default=0, verbose_name='ترتیب نمایش')),
                ('is_active', models.BooleanField(default=True, verbose_name='فعال')),
            ],
            options={
                'verbose_name': 'گروه کامیک',
                'verbose_name_plural': 'گروه‌های کامیک',
                'ordering': ['order', 'name'],
            },
        ),
        migrations.AddField(
            model_name='category',
            name='image',
            field=models.ImageField(blank=True, upload_to='categories/', verbose_name='تصویر'),
        ),
        migrations.AddField(
            model_name='character',
            name='image',
            field=models.ImageField(blank=True, upload_to='characters/', verbose_name='تصویر'),
        ),
        migrations.RenameField(
            model_name='comic',
            old_name='publisher',
            new_name='publisher_name',
        ),
        migrations.AlterField(
            model_name='comic',
            name='publisher_name',
            field=models.CharField(blank=True, max_length=120, verbose_name='نام ناشر (قدیمی)'),
        ),
        migrations.AddField(
            model_name='comic',
            name='publisher',
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name='comics', to='store.publisher', verbose_name='ناشر',
            ),
        ),
        migrations.AddField(
            model_name='comic',
            name='groups',
            field=models.ManyToManyField(
                blank=True, related_name='comics', to='store.comicgroup', verbose_name='گروه‌ها',
            ),
        ),
        migrations.AddField(
            model_name='comic',
            name='translator',
            field=models.CharField(blank=True, max_length=200, verbose_name='مترجم'),
        ),
        migrations.AddField(
            model_name='comic',
            name='cleaner',
            field=models.CharField(blank=True, max_length=200, verbose_name='کلینر'),
        ),
        migrations.AddField(
            model_name='comic',
            name='typist',
            field=models.CharField(blank=True, max_length=200, verbose_name='تایپیست'),
        ),
        migrations.AddField(
            model_name='comic',
            name='cover_artist',
            field=models.CharField(blank=True, max_length=200, verbose_name='کاور'),
        ),
    ]
