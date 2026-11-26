from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def fix_team_name(apps, schema_editor):
    SiteContent = apps.get_model('store', 'SiteContent')
    for row in SiteContent.objects.filter(key='team2_bio'):
        if 'نیکبخش' in row.value:
            row.value = row.value.replace('نیکبخش', 'نیک بخش')
            row.save(update_fields=['value'])


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('store', '0007_seed_comic_labels'),
    ]

    operations = [
        migrations.AddField(
            model_name='contactmessage',
            name='subject',
            field=models.CharField(blank=True, max_length=160, verbose_name='موضوع'),
        ),
        migrations.AddField(
            model_name='contactmessage',
            name='user',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='contact_messages',
                to=settings.AUTH_USER_MODEL,
                verbose_name='کاربر',
            ),
        ),
        migrations.CreateModel(
            name='AppRelease',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('platform', models.CharField(choices=[('android', 'اندروید'), ('windows', 'ویندوز')], max_length=20, verbose_name='پلتفرم')),
                ('version', models.CharField(max_length=40, verbose_name='نسخه')),
                ('file', models.FileField(upload_to='app/', verbose_name='فایل نصبی')),
                ('size', models.CharField(blank=True, max_length=40, verbose_name='حجم فایل')),
                ('changelog', models.TextField(blank=True, verbose_name='تغییرات این نسخه')),
                ('is_active', models.BooleanField(default=True, verbose_name='فعال')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاریخ انتشار')),
            ],
            options={
                'verbose_name': 'نسخه اپلیکیشن',
                'verbose_name_plural': 'نسخه‌های اپلیکیشن',
                'ordering': ['-created_at', '-id'],
            },
        ),
        migrations.AddConstraint(
            model_name='apprelease',
            constraint=models.UniqueConstraint(fields=('platform', 'version'), name='unique_app_platform_version'),
        ),
        migrations.RunPython(fix_team_name, migrations.RunPython.noop),
    ]
