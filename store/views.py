import mimetypes
from datetime import timedelta
from urllib.parse import quote, urlparse

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Prefetch, Q
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import ContactForm, RegisterForm
from .models import (
    AppRelease, Character, Comic,
    ComicCredit, ComicGroup,
    ContactMessage, Creator, Episode, Favorite, HomeSection, Publisher, Season, SeoSetting,
    Subscription, SubscriptionPlan,
)
from .payments import ZibalError, gateway_url, request_payment, verify_payment
from .reader import ReaderError, prepare_source
from .subscriptions import current_subscription, has_active_subscription


def _paginate(request, queryset, per_page=12, param='page'):
    return Paginator(queryset, per_page).get_page(request.GET.get(param, '1'))


def _cards(queryset):
    ordering = queryset.query.order_by or ('-created_at',)
    return queryset.select_related('publisher').prefetch_related('labels').annotate(
        season_count=Count('seasons', distinct=True)
    ).order_by(*ordering)


def about(request):
    return render(request, 'store/about.html')


APP_FILES = {
    'android': 'app/comic-empire-android.apk',
    'windows': 'app/comic-empire-windows.exe',
}


def _latest_release(platform):
    return AppRelease.objects.filter(platform=platform, is_active=True).first()


def app_page(request):
    android_release = _latest_release('android')
    windows_release = _latest_release('windows')
    releases = AppRelease.objects.filter(is_active=True)
    return render(request, 'store/app.html', {
        'android_release': android_release,
        'windows_release': windows_release,
        'releases': releases,
    })


def app_download(request, platform):
    if platform not in APP_FILES:
        raise Http404
    release = _latest_release(platform)
    if release and release.file:
        try:
            return FileResponse(
                open(release.file.path, 'rb'), as_attachment=True, filename=release.download_name,
            )
        except (FileNotFoundError, ValueError, NotImplementedError):
            pass
    path = settings.MEDIA_ROOT / APP_FILES[platform]
    if not path.exists():
        raise Http404
    return FileResponse(open(path, 'rb'), as_attachment=True, filename=path.name)


def app_release_download(request, pk):
    release = get_object_or_404(AppRelease, pk=pk)
    if not release.file:
        raise Http404
    try:
        return FileResponse(
            open(release.file.path, 'rb'), as_attachment=True, filename=release.download_name,
        )
    except (FileNotFoundError, ValueError, NotImplementedError):
        raise Http404


def contact(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            ContactMessage.objects.create(
                user=request.user if request.user.is_authenticated else None,
                **form.cleaned_data,
            )
            messages.success(request, 'پیام شما ثبت شد؛ به زودی پاسخ می‌دهیم!')
            return redirect('contact')
    else:
        form = ContactForm.from_user(request.user)
    return render(request, 'store/contact.html', {'form': form})


def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'خوش آمدی، {user.username}! حساب کاربری شما ساخته شد.')
            return redirect('home')
    else:
        form = RegisterForm()
    return render(request, 'auth/register.html', {'form': form})


def home(request):
    featured = _cards(Comic.objects.filter(is_featured=True))[:8]
    latest = _cards(Comic.objects.all())[:8]
    deals = _cards(Comic.objects.filter(discount__gt=0))[:8]
    free = _cards(Comic.objects.filter(price=0))[:8]
    characters = Character.objects.all()[:10]
    publishers = Publisher.objects.filter(is_active=True).annotate(n=Count('comics'))[:10]
    groups = ComicGroup.objects.filter(is_active=True).annotate(n=Count('comics'))[:12]
    home_sections = HomeSection.objects.all()
    context = {
        'featured': featured,
        'latest': latest,
        'deals': deals,
        'free_comics': free,
        'characters': characters,
        'publishers': publishers,
        'groups': groups,
        'home_sections': home_sections,
    }
    return render(request, 'store/home.html', context)


def comic_detail(request, slug):
    comic = get_object_or_404(
        Comic.objects.select_related('publisher').prefetch_related('labels', 'characters', 'groups'),
        slug=slug,
    )
    seasons = list(
        Season.objects.filter(comic=comic, is_published=True).prefetch_related(
            Prefetch('episodes', queryset=Episode.objects.filter(is_published=True))
        )
    )
    first_episode = None
    for season in seasons:
        episodes = list(season.episodes.all())
        if episodes:
            first_episode = episodes[0]
            break
    related_qs = Comic.objects.exclude(pk=comic.pk)
    group_ids = list(comic.groups.values_list('pk', flat=True))
    if group_ids:
        related_qs = related_qs.filter(groups__in=group_ids).distinct()
    related = _cards(related_qs)[:4]
    is_favorite = bool(
        request.user.is_authenticated and Favorite.objects.filter(user=request.user, comic=comic).exists()
    )
    return render(request, 'store/comic_detail.html', {
        'comic': comic,
        'seasons': seasons,
        'first_episode': first_episode,
        'credits': comic.credits.select_related('creator').filter(creator__is_active=True),
        'related': related,
        'has_access': has_active_subscription(request.user),
        'is_favorite': is_favorite,
        'single_issue': comic.has_reader_source,
    })


@login_required
@require_POST
def favorite_toggle(request, slug):
    comic = get_object_or_404(Comic, slug=slug)
    favorite, created = Favorite.objects.get_or_create(user=request.user, comic=comic)
    if created:
        messages.success(request, f'«{comic.title}» به علاقه‌مندی‌ها اضافه شد.')
    else:
        favorite.delete()
        messages.info(request, f'«{comic.title}» از علاقه‌مندی‌ها حذف شد.')
    referer = _safe_referer(request)
    if referer:
        return redirect(referer)
    return redirect('comic_detail', slug=comic.slug)


def creator_detail(request, slug):
    creator = get_object_or_404(Creator, slug=slug, is_active=True)
    credits = creator.credits.select_related('comic').order_by('comic__title')
    return render(request, 'store/creator_detail.html', {'creator': creator, 'credits': credits})


def character_detail(request, slug):
    character = get_object_or_404(Character, slug=slug)
    return render(
        request,
        'store/character_detail.html',
        {'character': character, 'comics': _paginate(request, _cards(character.comics.all()))},
    )


def publisher_list(request):
    publishers = Publisher.objects.filter(is_active=True).annotate(n=Count('comics')).order_by('order', 'name')
    return render(request, 'store/entity_list.html', {
        'items': publishers,
        'title': 'انتشارات',
        'subtitle': 'همه ناشرانی که در کمیک امپایر حضور دارند.',
        'kind': 'publisher',
        'detail_url_name': 'publisher_detail',
        'item_image_attr': 'logo',
        'empty_message': 'هنوز ناشری ثبت نشده است.',
    })


def publisher_detail(request, slug):
    publisher = get_object_or_404(Publisher, slug=slug, is_active=True)
    comics = _cards(publisher.comics.all())
    return render(request, 'store/comic_grid.html', {
        'comics': _paginate(request, comics),
        'title': publisher.name,
        'subtitle': publisher.description,
        'entity': publisher,
        'entity_kind': 'publisher',
    })


def group_list(request):
    groups = ComicGroup.objects.filter(is_active=True).annotate(n=Count('comics')).order_by('order', 'name')
    return render(request, 'store/entity_list.html', {
        'items': groups,
        'title': 'گروه‌های کامیک',
        'subtitle': 'مجموعه‌های داستانی مثل مردان ایکس، لیگ عدالت و انتقام‌جویان.',
        'kind': 'group',
        'detail_url_name': 'group_detail',
        'item_image_attr': 'image',
        'empty_message': 'هنوز گروهی ثبت نشده است.',
    })


def group_detail(request, slug):
    group = get_object_or_404(ComicGroup, slug=slug, is_active=True)
    comics = _cards(group.comics.all())
    return render(request, 'store/comic_grid.html', {
        'comics': _paginate(request, comics),
        'title': group.name,
        'subtitle': group.description,
        'entity': group,
        'entity_kind': 'group',
    })


def browse(request, kind):
    kinds = {
        'new': Comic.objects.all().order_by('-created_at'),
        'deals': Comic.objects.filter(discount__gt=0),
        'free': Comic.objects.filter(price=0),
        'featured': Comic.objects.filter(is_featured=True),
    }
    if kind not in kinds:
        raise Http404
    titles = {'new': 'جدیدترین کامیک‌ها', 'deals': 'کامیک‌های تخفیف‌دار', 'free': 'کامیک‌های رایگان', 'featured': 'ویژه‌ها'}
    return render(request, 'store/comic_grid.html', {'comics': _paginate(request, _cards(kinds[kind])), 'title': titles[kind]})


def search(request):
    q = request.GET.get('q', '').strip()
    comics = Comic.objects.none()
    if q:
        comics = _cards(Comic.objects.filter(
            Q(title__icontains=q)
            | Q(description__icontains=q)
            | Q(characters__name__icontains=q)
            | Q(publisher__name__icontains=q)
            | Q(publisher_name__icontains=q)
            | Q(groups__name__icontains=q)
        ).distinct())
    return render(request, 'store/comic_grid.html', {'comics': _paginate(request, comics), 'title': f'جستجو: {q}', 'q': q})


def _safe_referer(request):
    referer = request.META.get('HTTP_REFERER', '')
    if not referer:
        return None
    parsed = urlparse(referer)
    if parsed.scheme in ('http', 'https') and parsed.netloc == request.get_host():
        return referer
    return None


@login_required
def library(request):
    return redirect('favorites')


@login_required
def favorites(request):
    comics = _cards(
        Comic.objects.filter(favorites__user=request.user).order_by('-favorites__created_at')
    )
    return render(request, 'store/favorites.html', {
        'comics': _paginate(request, comics),
        'favorites_count': comics.count(),
    })


@login_required
def profile(request):
    subscription = current_subscription(request.user)
    return render(request, 'store/profile.html', {
        'favorites_count': Favorite.objects.filter(user=request.user).count(),
        'subscription': subscription,
    })


def subscription_plans(request):
    plans = SubscriptionPlan.objects.filter(is_active=True)
    subscription = current_subscription(request.user)
    return render(request, 'store/subscription.html', {
        'plans': plans,
        'subscription': subscription,
    })


@login_required
@require_POST
def subscribe(request, plan_id):
    plan = get_object_or_404(SubscriptionPlan, pk=plan_id, is_active=True)
    pending = Subscription.objects.filter(
        user=request.user, plan=plan, status='pending'
    ).order_by('-created_at').first()
    if pending is None:
        pending = Subscription.objects.create(
            user=request.user, plan=plan, price=plan.price, status='pending',
        )
    return redirect('subscription_payment', pk=pending.pk)


def _activate_subscription(subscription):
    now = timezone.now()
    base = now
    existing = Subscription.objects.filter(
        user=subscription.user, status='active', expires_at__gt=now
    ).exclude(pk=subscription.pk).order_by('-expires_at').first()
    if existing and existing.expires_at:
        base = existing.expires_at
    subscription.starts_at = base
    subscription.expires_at = base + timedelta(days=subscription.plan.duration_days)
    subscription.status = 'active'
    subscription.paid_at = now
    subscription.price = subscription.plan.price
    subscription.save()
    return subscription


@login_required
def subscription_payment(request, pk):
    subscription = get_object_or_404(
        Subscription.objects.select_related('plan'), pk=pk, user=request.user
    )
    if subscription.status == 'active' and subscription.is_active:
        messages.info(request, 'این اشتراک قبلاً فعال شده است.')
        return redirect('subscription_plans')
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'cancel':
            subscription.status = 'cancelled'
            subscription.save(update_fields=['status'])
            messages.info(request, 'پرداخت اشتراک لغو شد.')
            return redirect('subscription_plans')
        if action == 'pay':
            if subscription.plan.price <= 0:
                _activate_subscription(subscription)
                messages.success(
                    request,
                    f'اشتراک «{subscription.plan.name}» فعال شد؛ تا '
                    f'{subscription.expires_at:%Y/%m/%d} می‌توانی مطالعه کنی.',
                )
                return redirect('subscription_plans')
            try:
                callback_url = settings.ZIBAL_CALLBACK_URL or request.build_absolute_uri(
                    reverse('subscription_callback')
                )
                track_id = request_payment(
                    amount_rial=int(subscription.plan.price) * 10,
                    callback_url=callback_url,
                    description=f'خرید اشتراک {subscription.plan.name}',
                    order_id=subscription.pk,
                )
            except ZibalError as exc:
                messages.error(request, str(exc))
                return redirect('subscription_payment', pk=subscription.pk)
            subscription.payment_track_id = track_id
            subscription.save(update_fields=['payment_track_id'])
            return redirect(gateway_url(track_id))
    return render(request, 'store/subscription_payment.html', {'subscription': subscription})


@login_required
def subscription_callback(request):
    track_id = request.GET.get('trackId') or request.GET.get('track_id')
    success = request.GET.get('success')
    order_id = request.GET.get('orderId')

    subscription = None
    if track_id:
        subscription = Subscription.objects.select_related('plan').filter(
            user=request.user, payment_track_id=str(track_id)
        ).first()
    if subscription is None and order_id and str(order_id).isdigit():
        subscription = Subscription.objects.select_related('plan').filter(
            user=request.user, pk=order_id
        ).first()

    if subscription is None:
        messages.error(request, 'تراکنش پرداخت پیدا نشد.')
        return redirect('subscription_plans')

    if subscription.is_active:
        messages.info(request, 'این اشتراک قبلاً فعال شده است.')
        return redirect('subscription_plans')

    if success != '1' or not track_id:
        messages.error(request, 'پرداخت لغو شد یا ناموفق بود.')
        return redirect('subscription_payment', pk=subscription.pk)

    try:
        result = verify_payment(track_id)
    except ZibalError as exc:
        messages.error(request, str(exc))
        return redirect('subscription_payment', pk=subscription.pk)

    expected_amount = int(subscription.plan.price) * 10
    paid_amount = result.get('amount')
    if paid_amount is not None and int(paid_amount) != expected_amount:
        messages.error(request, 'مبلغ تأییدشده با مبلغ اشتراک هم‌خوانی ندارد.')
        return redirect('subscription_payment', pk=subscription.pk)

    subscription.payment_track_id = str(track_id)
    subscription.payment_ref_id = str(result.get('refNumber') or '')
    _activate_subscription(subscription)
    messages.success(
        request,
        f'پرداخت با موفقیت انجام شد. اشتراک «{subscription.plan.name}» تا '
        f'{subscription.expires_at:%Y/%m/%d} فعال است.',
    )
    return redirect('subscription_plans')


def _reader_episode(comic, episode_id):
    if not episode_id:
        return None
    return get_object_or_404(
        Episode.objects.select_related('season'),
        pk=episode_id,
        season__comic=comic,
        season__is_published=True,
        is_published=True,
    )


def _reader_file_url(comic, episode):
    if episode:
        return reverse('reader_episode_file', args=[comic.slug, episode.pk])
    return reverse('reader_file', args=[comic.slug])


def _reader_page_url(comic, episode, index):
    if episode:
        return reverse('reader_episode_page', args=[comic.slug, episode.pk, index])
    return reverse('reader_page', args=[comic.slug, index])


def _require_subscription(request):
    if has_active_subscription(request.user):
        return None
    messages.warning(request, 'برای مطالعه آنلاین کامیک‌ها ابتدا اشتراک تهیه کنید.')
    return redirect('subscription_plans')


def _reader_source(comic, episode):
    if episode:
        return episode.file, episode.download_url
    return comic.file, comic.download_url


@login_required
def reader(request, slug, episode_id=None):
    comic = get_object_or_404(Comic, slug=slug)
    episode = _reader_episode(comic, episode_id)
    denied = _require_subscription(request)
    if denied:
        return denied
    file_field, download_url = _reader_source(comic, episode)
    try:
        source = prepare_source(file_field=file_field, download_url=download_url)
    except ReaderError as exc:
        messages.error(request, str(exc))
        return redirect('comic_detail', slug=comic.slug)

    pages = []
    if source['mode'] == 'archive':
        for index, item in enumerate(source['pages'], start=1):
            pages.append({
                'index': index,
                'url': _reader_page_url(comic, episode, index),
                'name': item['name'],
            })
        file_url = ''
    else:
        file_url = _reader_file_url(comic, episode)

    return render(request, 'store/reader.html', {
        'comic': comic,
        'episode': episode,
        'reader_mode': source['mode'],
        'pages': pages,
        'page_count': len(pages),
        'file_url': file_url,
    })


@login_required
def reader_page(request, slug, index, episode_id=None):
    comic = get_object_or_404(Comic, slug=slug)
    episode = _reader_episode(comic, episode_id)
    denied = _require_subscription(request)
    if denied:
        return denied
    file_field, download_url = _reader_source(comic, episode)
    try:
        source = prepare_source(file_field=file_field, download_url=download_url)
    except ReaderError:
        raise Http404
    if source['mode'] != 'archive' or index < 1 or index > len(source['pages']):
        raise Http404
    page = source['pages'][index - 1]
    page_path = source['cache_dir'] / 'pages' / page['file']
    if not page_path.exists():
        raise Http404
    return FileResponse(open(page_path, 'rb'), content_type=mimetypes.guess_type(page_path.name)[0] or 'image/jpeg')


def _inline_file_response(path):
    if not path.exists():
        raise Http404
    response = FileResponse(
        open(path, 'rb'),
        content_type=mimetypes.guess_type(path.name)[0] or 'application/octet-stream',
    )
    response['Content-Disposition'] = f"inline; filename*=UTF-8''{quote(path.name)}"
    return response


@login_required
def reader_file(request, slug, episode_id=None):
    comic = get_object_or_404(Comic, slug=slug)
    episode = _reader_episode(comic, episode_id)
    denied = _require_subscription(request)
    if denied:
        return denied
    file_field, download_url = _reader_source(comic, episode)
    try:
        source = prepare_source(file_field=file_field, download_url=download_url)
    except ReaderError:
        raise Http404
    if source['mode'] != 'pdf':
        raise Http404
    return _inline_file_response(source['path'])


def robots_txt(request):
    seo = SeoSetting.load()
    content = seo.robots_txt.strip()
    if not content:
        lines = ['User-agent: *']
        lines.append('Allow: /' if seo.robots_index else 'Disallow: /')
        if seo.sitemap_enabled:
            lines.append(f'Sitemap: {request.build_absolute_uri(reverse("sitemap_xml"))}')
        content = '\n'.join(lines)
    return HttpResponse(content, content_type='text/plain; charset=utf-8')


def sitemap_xml(request):
    seo = SeoSetting.load()
    if not seo.sitemap_enabled:
        raise Http404

    def absolute(url):
        return request.build_absolute_uri(url)

    urls = [
        (reverse('home'), None),
        (reverse('group_list'), None),
        (reverse('publisher_list'), None),
        (reverse('about'), None),
        (reverse('contact'), None),
        (reverse('app_page'), None),
    ]
    urls += [(reverse('comic_detail', args=[c.slug]), c.created_at) for c in Comic.objects.all()]
    urls += [(reverse('group_detail', args=[g.slug]), None) for g in ComicGroup.objects.filter(is_active=True)]
    urls += [(reverse('publisher_detail', args=[p.slug]), None) for p in Publisher.objects.filter(is_active=True)]
    urls += [(reverse('creator_detail', args=[c.slug]), None) for c in Creator.objects.filter(is_active=True)]
    urls += [(reverse('character_detail', args=[c.slug]), None) for c in Character.objects.all()]

    entries = []
    for url, lastmod in urls:
        entry = f'  <url><loc>{absolute(url)}</loc>'
        if lastmod:
            entry += f'<lastmod>{lastmod.date().isoformat()}</lastmod>'
        entry += '</url>'
        entries.append(entry)
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + '\n'.join(entries) +
        '\n</urlset>'
    )
    return HttpResponse(xml, content_type='application/xml')
