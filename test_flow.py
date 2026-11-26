import base64
import io
import shutil
import tempfile
import zipfile
from datetime import timedelta
from pathlib import Path
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import NoReverseMatch, reverse
from django.utils import timezone

from store.forms import EpisodeForm, validate_source_url
from store.models import (
    Comic, ComicCollection, ComicCredit, Creator, Episode, Favorite,
    Season, Subscription, SubscriptionPlan,
)

User = get_user_model()

TEST_MEDIA_ROOT = tempfile.mkdtemp(prefix='comic-empire-test-')

PNG_BYTES = base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=='
)


def png_upload(name='cover.png'):
    return SimpleUploadedFile(name, PNG_BYTES, content_type='image/png')


def zip_upload(name='pages.zip'):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as archive:
        archive.writestr('001.png', PNG_BYTES)
        archive.writestr('002.png', PNG_BYTES)
    return SimpleUploadedFile(name, buffer.getvalue(), content_type='application/zip')


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class ArchiveFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.comic = Comic.objects.create(
            title='کامیک تست', slug='test-comic', cover=png_upload(),
            description='توضیح تست', file=zip_upload(),
        )
        cls.creator = Creator.objects.create(name='نویسنده تست', slug='test-creator', role='writer')
        ComicCredit.objects.create(comic=cls.comic, creator=cls.creator, role='writer')
        cls.season = Season.objects.create(comic=cls.comic, number=1, title='فصل تست')
        cls.episode = Episode.objects.create(
            season=cls.season, number=1, title='اپیزود تست',
            file=zip_upload('episode.zip'), page_count=2,
        )
        cls.collection = ComicCollection.objects.create(title='کالکشن تست', slug='test-collection')
        cls.collection.comics.add(cls.comic)
        cls.plan = SubscriptionPlan.objects.create(name='پلن تست', duration_days=30, price=50000)
        cls.user = User.objects.create_user(username='reader', password='ReaderPass123!')
        cls.staff = User.objects.create_user(username='manager', password='ManagerPass123!', is_staff=True)

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)

    def test_public_pages_render(self):
        for url in ['/', '/search/?q=کامیک', '/browse/new/',
                    '/groups/', '/publishers/', '/subscription/']:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, url)

        response = self.client.get(reverse('comic_detail', args=[self.comic.slug]))
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        self.assertIn('عوامل این کامیک', body)
        self.assertIn('فصل‌ها و اپیزودها', body)

    def test_reader_requires_login_and_subscription(self):
        reader_url = reverse('reader_episode', args=[self.comic.slug, self.episode.pk])
        response = self.client.get(reader_url)
        self.assertEqual(response.status_code, 302)

        self.client.force_login(self.user)
        response = self.client.get(reader_url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('subscription_plans'), response['Location'])

    @mock.patch('store.views.verify_payment')
    @mock.patch('store.views.request_payment', return_value='123456')
    def test_subscription_unlocks_reader(self, request_payment, verify_payment):
        verify_payment.return_value = {
            'result': 100, 'amount': int(self.plan.price) * 10, 'refNumber': '987654',
        }
        self.client.force_login(self.user)
        response = self.client.post(reverse('subscribe', args=[self.plan.pk]))
        subscription = Subscription.objects.get(user=self.user, plan=self.plan)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(subscription.status, 'pending')

        response = self.client.post(reverse('subscription_payment', args=[subscription.pk]), {'action': 'pay'})
        subscription.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertIn('gateway.zibal.ir/start/123456', response['Location'])
        self.assertEqual(subscription.status, 'pending')
        self.assertEqual(subscription.payment_track_id, '123456')

        response = self.client.get(
            reverse('subscription_callback'),
            {'trackId': '123456', 'success': '1', 'orderId': subscription.pk},
        )
        subscription.refresh_from_db()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(subscription.status, 'active')
        self.assertTrue(subscription.is_active)
        self.assertEqual(subscription.payment_ref_id, '987654')

        reader_url = reverse('reader_episode', args=[self.comic.slug, self.episode.pk])
        response = self.client.get(reader_url)
        self.assertEqual(response.status_code, 200)
        self.assertIn('reader-shell', response.content.decode())

        page_response = self.client.get(
            reverse('reader_episode_page', args=[self.comic.slug, self.episode.pk, 1])
        )
        self.assertEqual(page_response.status_code, 200)
        self.assertIn('image', page_response['Content-Type'])

    @mock.patch('store.views.request_payment')
    def test_subscription_payment_gateway_error(self, request_payment):
        from store.payments import ZibalError
        request_payment.side_effect = ZibalError('درگاه در دسترس نیست.')
        self.client.force_login(self.user)
        self.client.post(reverse('subscribe', args=[self.plan.pk]))
        subscription = Subscription.objects.get(user=self.user, plan=self.plan)
        response = self.client.post(
            reverse('subscription_payment', args=[subscription.pk]), {'action': 'pay'}, follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'درگاه در دسترس نیست.')
        subscription.refresh_from_db()
        self.assertEqual(subscription.status, 'pending')

    def test_favorites_replace_library(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('favorite_toggle', args=[self.comic.slug]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Favorite.objects.filter(user=self.user, comic=self.comic).exists())

        response = self.client.get(reverse('favorites'))
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.comic.title, response.content.decode())

        self.client.post(reverse('favorite_toggle', args=[self.comic.slug]))
        self.assertFalse(Favorite.objects.filter(user=self.user, comic=self.comic).exists())

    def test_panel_manages_seasons_and_credits(self):
        self.client.force_login(self.staff)
        manage_url = reverse('panel_comic_edit', args=[self.comic.pk])
        self.assertEqual(self.client.get(manage_url).status_code, 200)
        self.assertEqual(self.client.get(manage_url + '?tab=seasons').status_code, 200)
        self.assertEqual(self.client.get(manage_url + '?tab=credits').status_code, 200)
        self.assertEqual(self.client.get(reverse('panel_creators')).status_code, 200)
        self.assertEqual(self.client.get(reverse('panel_subscriptions')).status_code, 200)

        response = self.client.post(reverse('panel_season_toggle', args=[self.season.pk]))
        self.assertEqual(response.status_code, 302)
        self.season.refresh_from_db()
        self.assertFalse(self.season.is_published)

    def test_source_url_validation(self):
        self.assertEqual(
            validate_source_url('https://dl.example.com/part%201/The%20Flash%20001.cbz'),
            'https://dl.example.com/part%201/The%20Flash%20001.cbz',
        )
        with self.assertRaisesMessage(Exception, 'CBR'):
            validate_source_url('https://dl.example.com/archive.exe')
        with self.assertRaisesMessage(Exception, 'http'):
            validate_source_url('ftp://dl.example.com/archive.cbz')

    def test_episode_form_requires_source_url(self):
        base = {
            'number': 2, 'title': 'اپیزود تازه', 'description': '',
            'page_count': 0, 'is_published': 'on',
        }
        form = EpisodeForm(data=dict(base, download_url=''))
        self.assertFalse(form.is_valid())
        self.assertIn('download_url', form.errors)

        form = EpisodeForm(data=dict(
            base, download_url='https://dl.example.com/part%201/episode-002.cbz',
        ))
        self.assertTrue(form.is_valid(), form.errors)

    def test_remote_url_is_read_but_never_exposed(self):
        remote_url = 'https://dl.example.com/part%201/The%20Flash%20-%20Iron%20Heights%20001%20(2001).cbz'
        self.comic.download_url = remote_url
        self.comic.save(update_fields=['download_url'])
        self.episode.download_url = remote_url
        self.episode.save(update_fields=['download_url'])

        remote_file = Path(TEST_MEDIA_ROOT) / 'remote-source.cbz'
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w') as archive:
            archive.writestr('001.png', PNG_BYTES)
            archive.writestr('002.png', PNG_BYTES)
        remote_file.write_bytes(buffer.getvalue())

        self.client.force_login(self.user)
        Subscription.objects.create(
            user=self.user, plan=self.plan, status='active', price=self.plan.price,
            starts_at=timezone.now(), expires_at=timezone.now() + timedelta(days=30),
        )

        with mock.patch('store.reader._download_remote', return_value=remote_file):
            detail = self.client.get(reverse('comic_detail', args=[self.comic.slug]))
            self.assertEqual(detail.status_code, 200)
            detail_body = detail.content.decode()
            self.assertNotIn(remote_url, detail_body)
            self.assertNotIn('comic_download', detail_body)

            reader = self.client.get(reverse('reader', args=[self.comic.slug]))
            self.assertEqual(reader.status_code, 200)
            reader_body = reader.content.decode()
            self.assertNotIn(remote_url, reader_body)
            self.assertNotIn('دانلود فایل', reader_body)

            page = self.client.get(reverse('reader_page', args=[self.comic.slug, 1]))
            self.assertEqual(page.status_code, 200)
            self.assertIn('image', page['Content-Type'])

            episode_reader = self.client.get(
                reverse('reader_episode', args=[self.comic.slug, self.episode.pk])
            )
            self.assertEqual(episode_reader.status_code, 200)
            self.assertNotIn(remote_url, episode_reader.content.decode())

    def test_download_routes_are_removed(self):
        for name in ('comic_download', 'episode_download'):
            with self.assertRaises(NoReverseMatch):
                reverse(name, args=[self.comic.slug, self.episode.pk] if name == 'episode_download' else [self.comic.slug])

    def test_panel_shows_source_link_only_to_staff(self):
        remote_url = 'https://dl.example.com/The%20Flash%20001.cbz'
        self.comic.download_url = remote_url
        self.comic.save(update_fields=['download_url'])

        public = self.client.get(reverse('comic_detail', args=[self.comic.slug]))
        self.assertNotIn(remote_url, public.content.decode())

        self.client.force_login(self.staff)
        manage = self.client.get(reverse('panel_comic_edit', args=[self.comic.pk]))
        self.assertIn(remote_url, manage.content.decode())
