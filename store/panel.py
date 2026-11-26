from datetime import timedelta

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Count, Prefetch, Q
from django.db.models.deletion import ProtectedError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import NoReverseMatch, path, reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .content import CONTENT_SECTIONS, build_content_form, get_site_content
from .forms import (
    AppReleaseForm, CharacterForm, ComicCreditForm,
    ComicForm, ComicGroupForm, ComicLabelForm, CreatorForm, EpisodeForm, PanelUserForm,
    PublisherForm, SeasonForm, SeoOverrideForm, SeoSettingForm, SubscriptionForm,
    SubscriptionPlanForm,
)
from .models import (
    AppRelease, Character, Comic, ComicCredit, ComicGroup,
    ComicLabel, ContactMessage, Creator, Episode, HomeSection, Publisher, Season,
    SeoOverride, SeoSetting, SiteContent, Subscription, SubscriptionPlan,
)


TOGGLE_SECTIONS = {
    'show_hero': 'hero',
    'show_quick': 'quick',
    'show_featured_section': 'featured',
    'show_characters_section': 'characters',
    'show_deals_section': 'deals',
    'show_latest_section': 'latest',
    'show_cta': 'cta',
    'show_footer': 'footer',
}


@staff_member_required
def dashboard(request):
    now = timezone.now()
    active_subscriptions = Subscription.objects.filter(status='active', expires_at__gt=now)
    stats = [
        ('کامیک‌ها', Comic.objects.count(), 'panel_comics', 'c-purple', 'comics'),
        ('عوامل', Creator.objects.count(), 'panel_creators', 'c-cyan', 'creators'),
        ('اشتراک‌های فعال', active_subscriptions.count(), 'panel_subscriptions', 'c-green', 'subscriptions'),
        ('کاربران', User.objects.count(), 'panel_users', 'c-orange', 'users'),
        ('گروه‌های کامیک', ComicGroup.objects.count(), 'panel_groups', 'c-pink', 'groups'),
    ]
    recent_subscriptions = Subscription.objects.select_related('user', 'plan')[:6]
    top_groups = ComicGroup.objects.annotate(n=Count('comics')).order_by('-n', 'name')[:5]
    return render(request, 'panel/dashboard.html', {
        'stats': stats,
        'recent_subscriptions': recent_subscriptions,
        'top_groups': top_groups,
    })


def _entity_list(request, queryset, title, columns):
    q = request.GET.get('q', '').strip()
    if q and columns.get('search_fields'):
        from django.db.models import Q
        condition = Q()
        for f in columns['search_fields']:
            condition |= Q(**{f'{f}__icontains': q})
        queryset = queryset.filter(condition)
    page_obj = Paginator(queryset, 10).get_page(request.GET.get('page', '1'))
    context = {
        'items': page_obj,
        'paginator': page_obj.paginator,
        'title': title,
        'q': q,
        'columns': columns,
    }
    return render(request, 'panel/list.html', context)


@staff_member_required
def panel_users(request):
    return _entity_list(
        request,
        User.objects.order_by('-date_joined'),
        'کاربران',
        {
            'search_fields': ['username', 'email'],
            'head': ['نام کاربری', 'ایمیل', 'وضعیت', 'تاریخ عضویت', 'اشتراک‌ها', 'عملیات'],
            'template': 'panel/partials/user_row.html',
            'add_url': None,
        },
    )


@staff_member_required
def panel_comics(request):
    return _entity_list(
        request,
        Comic.objects.annotate(
            season_count=Count('seasons', distinct=True),
            credit_count=Count('credits', distinct=True),
        ).select_related('publisher').order_by('-created_at'),
        'کامیک‌ها',
        {
            'search_fields': ['title', 'publisher__name', 'publisher_name'],
            'head': ['کاور', 'عنوان', 'ناشر', 'فصل‌ها', 'عوامل', 'عملیات'],
            'template': 'panel/partials/comic_row.html',
            'add_url': 'panel_comic_add',
        },
    )


@staff_member_required
def panel_creators(request):
    return _entity_list(
        request,
        Creator.objects.annotate(n=Count('credits')).order_by('name'),
        'عوامل و دست‌اندرکاران',
        {
            'search_fields': ['name', 'bio'],
            'head': ['عامل', 'نقش اصلی', 'کامیک‌ها', 'وضعیت', 'عملیات'],
            'template': 'panel/partials/creator_row.html',
            'add_url': 'panel_creator_add',
        },
    )


@staff_member_required
def creator_edit(request, pk=None):
    return _save_model_view(
        request, CreatorForm, Creator, pk, 'عامل', 'panel_creators', is_multipart=True,
    )


@staff_member_required
def panel_characters(request):
    q = request.GET.get('q', '').strip()
    characters_qs = Character.objects.annotate(n=Count('comics')).order_by('id')
    if q:
        characters_qs = characters_qs.filter(name__icontains=q)
    return render(request, 'panel/characters.html', {
        'characters_items': Paginator(characters_qs, 10).get_page(request.GET.get('page', '1')),
        'q': q,
        'characters_columns': {
            'search_fields': ['name'],
            'head': ['شخصیت', 'نقش', 'کامیک‌ها', 'عملیات'],
            'template': 'panel/partials/character_row.html',
        },
    })


@staff_member_required
def panel_messages(request):
    return _entity_list(
        request,
        ContactMessage.objects.all(),
        'پیام‌های تماس',
        {
            'search_fields': ['name', 'email', 'message'],
            'head': ['فرستنده', 'ایمیل', 'متن پیام', 'تاریخ', 'عملیات'],
            'template': 'panel/partials/message_row.html',
            'add_url': None,
        },
    )


@staff_member_required
def message_detail(request, pk):
    msg = get_object_or_404(ContactMessage, pk=pk)
    return render(request, 'panel/message_detail.html', {'message': msg})


def _save_model_view(request, form_cls, model, pk, title, redirect_name, is_multipart=False):
    obj = get_object_or_404(model, pk=pk) if pk else model()
    form = form_cls(request.POST or None, request.FILES or None, instance=obj) if is_multipart else \
        form_cls(request.POST or None, instance=obj)
    if request.method == 'POST' and form.is_valid():
        obj = form.save()
        messages.success(request, f'«{obj}» با موفقیت ذخیره شد.')
        return redirect(redirect_name)
    try:
        cancel_url = reverse(redirect_name)
    except NoReverseMatch:
        cancel_url = redirect_name
    return render(request, 'panel/form.html', {
        'form': form,
        'title': title,
        'multipart': is_multipart,
        'object': obj,
        'cancel_url': cancel_url,
    })


@staff_member_required
def character_edit(request, pk=None):
    return _save_model_view(
        request, CharacterForm, Character, pk, 'شخصیت',
        reverse('panel_characters'), is_multipart=True,
    )


@staff_member_required
def comic_edit(request, pk=None):
    comic = get_object_or_404(Comic.objects.select_related('publisher'), pk=pk) if pk else None
    if request.method == 'POST':
        form = ComicForm(request.POST, request.FILES, instance=comic or Comic())
        if form.is_valid():
            comic = form.save()
            messages.success(request, f'«{comic.title}» با موفقیت ذخیره شد.')
            return redirect('panel_comics')
    else:
        form = ComicForm(instance=comic)

    tab = request.GET.get('tab', 'info')
    if tab not in ('info', 'seasons', 'credits'):
        tab = 'info'

    context = {
        'form': form,
        'comic': comic,
        'title': f'ویرایش کامیک — {comic.title}' if comic else 'افزودن کامیک',
        'active_tab': tab,
    }
    if comic:
        context.update({
            'seasons': comic.seasons.prefetch_related('episodes').order_by('number', 'id'),
            'credits': comic.credits.select_related('creator').order_by('order', 'id'),
            'season_form': SeasonForm(),
            'credit_form': ComicCreditForm(),
        })
    return render(request, 'panel/comic_edit.html', context)


def _comic_manage_url(comic, tab='seasons'):
    return f"{reverse('panel_comic_edit', args=[comic.pk])}?tab={tab}"


@staff_member_required
def panel_comic_manage(request, pk):
    comic = get_object_or_404(Comic, pk=pk)
    tab = request.GET.get('tab', 'seasons')
    if tab not in ('seasons', 'credits'):
        tab = 'seasons'
    return redirect(_comic_manage_url(comic, tab))


@staff_member_required
def season_add(request, comic_id):
    comic = get_object_or_404(Comic, pk=comic_id)
    season = Season(comic=comic)
    form = SeasonForm(request.POST or None, instance=season)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'فصل «{season.display_title}» برای «{comic.title}» ساخته شد.')
        return redirect(_comic_manage_url(comic, 'seasons'))
    return render(request, 'panel/form.html', {
        'form': form,
        'title': f'افزودن فصل — {comic.title}',
        'object': season,
        'cancel_url': _comic_manage_url(comic, 'seasons'),
    })


@staff_member_required
def season_edit(request, pk):
    season = get_object_or_404(Season.objects.select_related('comic'), pk=pk)
    form = SeasonForm(request.POST or None, instance=season)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'فصل «{season.display_title}» ذخیره شد.')
        return redirect(_comic_manage_url(season.comic, 'seasons'))
    return render(request, 'panel/form.html', {
        'form': form,
        'title': f'ویرایش فصل — {season.comic.title}',
        'object': season,
        'cancel_url': _comic_manage_url(season.comic, 'seasons'),
    })


@staff_member_required
@require_POST
def season_delete(request, pk):
    season = get_object_or_404(Season.objects.select_related('comic'), pk=pk)
    comic = season.comic
    title = season.display_title
    season.delete()
    messages.success(request, f'فصل «{title}» حذف شد.')
    return redirect(_comic_manage_url(comic, 'seasons'))


@staff_member_required
@require_POST
def season_toggle(request, pk):
    season = get_object_or_404(Season.objects.select_related('comic'), pk=pk)
    season.is_published = not season.is_published
    season.save(update_fields=['is_published'])
    state = 'منتشر شد' if season.is_published else 'از انتشار خارج شد'
    messages.success(request, f'فصل «{season.display_title}» {state}.')
    return redirect(_comic_manage_url(season.comic, 'seasons'))


@staff_member_required
def episode_add(request, season_id):
    season = get_object_or_404(Season.objects.select_related('comic'), pk=season_id)
    episode = Episode(season=season)
    form = EpisodeForm(request.POST or None, request.FILES or None, instance=episode)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'اپیزود «{episode.title}» ساخته شد.')
        return redirect(_comic_manage_url(season.comic, 'seasons'))
    return render(request, 'panel/form.html', {
        'form': form,
        'title': f'افزودن اپیزود — {season.display_title}',
        'multipart': True,
        'object': episode,
        'cancel_url': _comic_manage_url(season.comic, 'seasons'),
    })


@staff_member_required
def episode_edit(request, pk):
    episode = get_object_or_404(Episode.objects.select_related('season__comic'), pk=pk)
    form = EpisodeForm(request.POST or None, request.FILES or None, instance=episode)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'اپیزود «{episode.title}» ذخیره شد.')
        return redirect(_comic_manage_url(episode.season.comic, 'seasons'))
    return render(request, 'panel/form.html', {
        'form': form,
        'title': f'ویرایش اپیزود — {episode.season.comic.title}',
        'multipart': True,
        'object': episode,
        'cancel_url': _comic_manage_url(episode.season.comic, 'seasons'),
    })


@staff_member_required
@require_POST
def episode_delete(request, pk):
    episode = get_object_or_404(Episode.objects.select_related('season__comic'), pk=pk)
    comic = episode.season.comic
    title = episode.title
    episode.delete()
    messages.success(request, f'اپیزود «{title}» حذف شد.')
    return redirect(_comic_manage_url(comic, 'seasons'))


@staff_member_required
@require_POST
def episode_toggle(request, pk):
    episode = get_object_or_404(Episode.objects.select_related('season__comic'), pk=pk)
    episode.is_published = not episode.is_published
    episode.save(update_fields=['is_published'])
    state = 'منتشر شد' if episode.is_published else 'از انتشار خارج شد'
    messages.success(request, f'اپیزود «{episode.title}» {state}.')
    return redirect(_comic_manage_url(episode.season.comic, 'seasons'))


@staff_member_required
def credit_add(request, comic_id):
    comic = get_object_or_404(Comic, pk=comic_id)
    credit = ComicCredit(comic=comic)
    form = ComicCreditForm(request.POST or None, instance=credit)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'عامل «{credit.creator.name}» به «{comic.title}» اضافه شد.')
        return redirect(_comic_manage_url(comic, 'credits'))
    return render(request, 'panel/form.html', {
        'form': form,
        'title': f'افزودن عامل — {comic.title}',
        'object': credit,
        'cancel_url': _comic_manage_url(comic, 'credits'),
    })


@staff_member_required
def credit_edit(request, pk):
    credit = get_object_or_404(ComicCredit.objects.select_related('comic', 'creator'), pk=pk)
    form = ComicCreditForm(request.POST or None, instance=credit)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'عامل کامیک ذخیره شد.')
        return redirect(_comic_manage_url(credit.comic, 'credits'))
    return render(request, 'panel/form.html', {
        'form': form,
        'title': f'ویرایش عامل — {credit.comic.title}',
        'object': credit,
        'cancel_url': _comic_manage_url(credit.comic, 'credits'),
    })


@staff_member_required
@require_POST
def credit_delete(request, pk):
    credit = get_object_or_404(ComicCredit.objects.select_related('comic', 'creator'), pk=pk)
    comic = credit.comic
    name = credit.creator.name
    credit.delete()
    messages.success(request, f'عامل «{name}» حذف شد.')
    return redirect(_comic_manage_url(comic, 'credits'))


@staff_member_required
def user_edit(request, pk):
    user = get_object_or_404(User, pk=pk)
    form = PanelUserForm(request.POST or None, instance=user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'اطلاعات «{user.username}» ذخیره شد.')
        return redirect('panel_users')
    return render(request, 'panel/form.html', {
        'form': form,
        'title': f'ویرایش کاربر: {user.username}',
        'cancel_url': reverse('panel_users'),
    })


def _make_delete(model, redirect_target, protected_message):
    @staff_member_required
    @require_POST
    def view(request, pk):
        obj = get_object_or_404(model, pk=pk)
        try:
            obj.delete()
            messages.success(request, f'«{obj}» حذف شد.')
        except ProtectedError:
            messages.error(request, f'«{obj}» حذف نشد؛ {protected_message}')
        target = redirect_target() if callable(redirect_target) else redirect_target
        return redirect(target)
    return view


comic_delete = _make_delete(Comic, lambda: reverse('panel_comics'), 'به داده‌های وابسته است.')
character_delete = _make_delete(Character, lambda: reverse('panel_characters'), 'به کامیک‌هایی وابسته است.')
creator_delete = _make_delete(Creator, lambda: reverse('panel_creators'), 'به کامیک‌هایی وابسته است.')
user_delete = _make_delete(User, lambda: reverse('panel_users'), 'به اشتراک‌ها وابسته است.')
message_delete = _make_delete(ContactMessage, lambda: reverse('panel_messages'), '')


@staff_member_required
def panel_publishers(request):
    return _entity_list(
        request,
        Publisher.objects.annotate(n=Count('comics')).order_by('order', 'name'),
        'ناشران',
        {
            'search_fields': ['name'],
            'head': ['ناشر', 'تعداد کامیک', 'ترتیب', 'وضعیت', 'عملیات'],
            'template': 'panel/partials/publisher_row.html',
            'add_url': 'panel_publisher_add',
        },
    )


@staff_member_required
def publisher_edit(request, pk=None):
    return _save_model_view(
        request, PublisherForm, Publisher, pk, 'ناشر', 'panel_publishers', is_multipart=True,
    )


publisher_delete = _make_delete(
    Publisher, lambda: reverse('panel_publishers'), 'به کامیک‌های ثبت‌شده وابسته است.',
)


@staff_member_required
@require_POST
def publisher_toggle(request, pk):
    publisher = get_object_or_404(Publisher, pk=pk)
    publisher.is_active = not publisher.is_active
    publisher.save(update_fields=['is_active'])
    state = 'فعال' if publisher.is_active else 'غیرفعال'
    messages.success(request, f'ناشر «{publisher.name}» {state} شد.')
    return redirect('panel_publishers')


@staff_member_required
def panel_groups(request):
    return _entity_list(
        request,
        ComicGroup.objects.annotate(n=Count('comics')).order_by('order', 'name'),
        'گروه‌های کامیک',
        {
            'search_fields': ['name'],
            'head': ['گروه', 'تعداد کامیک', 'ترتیب', 'وضعیت', 'عملیات'],
            'template': 'panel/partials/group_row.html',
            'add_url': 'panel_group_add',
        },
    )


@staff_member_required
def group_edit(request, pk=None):
    return _save_model_view(
        request, ComicGroupForm, ComicGroup, pk, 'گروه کامیک', 'panel_groups', is_multipart=True,
    )


group_delete = _make_delete(
    ComicGroup, lambda: reverse('panel_groups'), 'به کامیک‌های ثبت‌شده وابسته است.',
)


@staff_member_required
@require_POST
def group_toggle(request, pk):
    group = get_object_or_404(ComicGroup, pk=pk)
    group.is_active = not group.is_active
    group.save(update_fields=['is_active'])
    state = 'فعال' if group.is_active else 'غیرفعال'
    messages.success(request, f'گروه «{group.name}» {state} شد.')
    return redirect('panel_groups')


@staff_member_required
def panel_content(request):
    content_form = build_content_form()
    if request.method == 'POST':
        form = content_form(request.POST)
        if form.is_valid():
            for key, field in form.fields.items():
                if key not in request.POST:
                    continue
                value = form.cleaned_data.get(key)
                SiteContent.objects.update_or_create(
                    key=key,
                    defaults={'value': '1' if value is True else ('0' if value is False else (value or ''))},
                )
            for toggle_key, section_key in TOGGLE_SECTIONS.items():
                if toggle_key in request.POST:
                    HomeSection.objects.filter(key=section_key).update(is_active=bool(form.cleaned_data[toggle_key]))
            messages.success(request, 'محتوای سایت ذخیره شد.')
            tab = request.POST.get('tab')
            if tab not in ('home', 'pages'):
                tab = 'home'
            return redirect(reverse('panel_content') + f'?tab={tab}')
    else:
        initial = get_site_content()
        for toggle_key, section_key in TOGGLE_SECTIONS.items():
            section = HomeSection.objects.filter(key=section_key).first()
            if section is not None:
                initial[toggle_key] = section.is_active
        form = content_form(initial=initial)
    home_sections_list = []
    page_sections_list = []
    for section in CONTENT_SECTIONS:
        entry = {
            'title': section['title'],
            'toggle': form[section['toggle'][0]] if section.get('toggle') else None,
            'pairs': [(label, form[key]) for key, label, _long, _default in section['fields']],
        }
        if section.get('toggle'):
            home_sections_list.append(entry)
        else:
            page_sections_list.append(entry)
    return render(request, 'panel/content.html', {
        'form': form,
        'home_sections': home_sections_list,
        'page_sections': page_sections_list,
        'custom_sections': HomeSection.objects.all(),
        'app_releases': AppRelease.objects.all(),
        'app_release_form': AppReleaseForm(),
        'latest_android': AppRelease.objects.filter(platform='android').first(),
        'latest_windows': AppRelease.objects.filter(platform='windows').first(),
    })


@staff_member_required
@require_POST
def app_release_upload(request):
    form = AppReleaseForm(request.POST, request.FILES)
    if form.is_valid():
        release = form.save()
        messages.success(
            request,
            f'نسخه {release.version} برای {release.get_platform_display()} آپلود و منتشر شد.',
        )
    else:
        errors = '؛ '.join(
            f'{field}: {", ".join(messages_)}' for field, messages_ in form.errors.items()
        )
        messages.error(request, f'آپلود نسخه انجام نشد. {errors}')
    return redirect(reverse('panel_content') + '?tab=pages#app-download')


@staff_member_required
@require_POST
def app_release_delete(request, pk):
    release = get_object_or_404(AppRelease, pk=pk)
    version = release.version
    file_name = release.file.name if release.file else ''
    storage = release.file.storage if release.file else None
    release.delete()
    if file_name and storage and storage.exists(file_name):
        storage.delete(file_name)
    messages.success(request, f'نسخه {version} حذف شد.')
    return redirect(reverse('panel_content') + '?tab=pages#app-download')


@staff_member_required
@require_POST
def app_release_toggle(request, pk):
    release = get_object_or_404(AppRelease, pk=pk)
    release.is_active = not release.is_active
    release.save(update_fields=['is_active'])
    state = 'فعال' if release.is_active else 'غیرفعال'
    messages.success(request, f'نسخه {release.version} {state} شد.')
    return redirect(reverse('panel_content') + '?tab=pages#app-download')


@staff_member_required
def panel_labels(request):
    return _entity_list(
        request,
        ComicLabel.objects.all(),
        'برچسب‌های کامیک',
        {
            'search_fields': ['name'],
            'head': ['برچسب', 'کامیک‌ها', 'وضعیت', 'رنگ', 'عملیات'],
            'template': 'panel/partials/label_row.html',
            'add_url': 'panel_label_add',
        },
    )


@staff_member_required
def label_edit(request, pk=None):
    return _save_model_view(request, ComicLabelForm, ComicLabel, pk, 'برچسب کامیک', 'panel_labels')


label_delete = _make_delete(ComicLabel, 'panel_labels', 'به کامیک‌هایی وابسته است.')


@staff_member_required
@require_POST
def home_sections_order(request):
    import json
    try:
        ids = json.loads(request.body.decode('utf-8')).get('order', [])
    except (ValueError, AttributeError):
        ids = []
    for index, section_id in enumerate(ids):
        HomeSection.objects.filter(pk=section_id).update(order=index * 10)
    return JsonResponse({'ok': True})


@staff_member_required
@require_POST
def home_section_toggle(request, pk):
    section = get_object_or_404(HomeSection, pk=pk)
    section.is_active = not section.is_active
    section.save(update_fields=['is_active'])
    state = 'فعال' if section.is_active else 'غیرفعال'
    messages.success(request, f'سکشن «{section}» {state} شد.')
    return redirect(reverse('panel_content') + '?tab=home')


@staff_member_required
def panel_subscriptions(request):
    q = request.GET.get('q', '').strip()
    sq = request.GET.get('sq', '').strip()
    plans_qs = SubscriptionPlan.objects.annotate(n=Count('subscriptions')).order_by('order', 'id')
    if q:
        plans_qs = plans_qs.filter(name__icontains=q)
    subscriptions_qs = Subscription.objects.select_related('user', 'plan').order_by('-created_at')
    if sq:
        subscriptions_qs = subscriptions_qs.filter(
            Q(user__username__icontains=sq) | Q(plan__name__icontains=sq)
        )
    return render(request, 'panel/subscriptions.html', {
        'plans_items': Paginator(plans_qs, 10).get_page(request.GET.get('page', '1')),
        'subscriptions_items': Paginator(subscriptions_qs, 10).get_page(request.GET.get('spage', '1')),
        'q': q,
        'sq': sq,
        'plans_columns': {
            'search_fields': ['name'],
            'head': ['پلن', 'مدت', 'قیمت', 'اشتراک‌ها', 'وضعیت', 'عملیات'],
            'template': 'panel/partials/subscription_plan_row.html',
        },
        'subscriptions_columns': {
            'search_fields': ['user__username', 'plan__name'],
            'head': ['کاربر', 'پلن', 'وضعیت', 'شروع', 'پایان', 'پیگیری', 'عملیات'],
            'template': 'panel/partials/subscription_row.html',
        },
    })


@staff_member_required
def plan_edit(request, pk=None):
    return _save_model_view(
        request, SubscriptionPlanForm, SubscriptionPlan, pk, 'پلن اشتراک',
        reverse('panel_subscriptions') + '?tab=plans',
    )


plan_delete = _make_delete(
    SubscriptionPlan, lambda: reverse('panel_subscriptions') + '?tab=plans',
    'به اشتراک‌های ثبت‌شده وابسته است.',
)


@staff_member_required
@require_POST
def plan_toggle(request, pk):
    plan = get_object_or_404(SubscriptionPlan, pk=pk)
    plan.is_active = not plan.is_active
    plan.save(update_fields=['is_active'])
    state = 'فعال' if plan.is_active else 'غیرفعال'
    messages.success(request, f'پلن «{plan.name}» {state} شد.')
    return redirect(reverse('panel_subscriptions') + '?tab=plans')


@staff_member_required
def subscription_edit(request, pk=None):
    return _save_model_view(
        request, SubscriptionForm, Subscription, pk, 'اشتراک',
        reverse('panel_subscriptions') + '?tab=subscriptions',
    )


subscription_delete = _make_delete(
    Subscription, lambda: reverse('panel_subscriptions') + '?tab=subscriptions',
    'خطایی در حذف رخ داد.',
)


@staff_member_required
@require_POST
def subscription_activate(request, pk):
    subscription = get_object_or_404(Subscription.objects.select_related('plan'), pk=pk)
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
    messages.success(
        request,
        f'اشتراک «{subscription.user.username}» فعال شد؛ تا {subscription.expires_at:%Y/%m/%d}.',
    )
    return redirect(reverse('panel_subscriptions') + '?tab=subscriptions')


@staff_member_required
def panel_seo(request):
    setting = SeoSetting.load()
    if request.method == 'POST':
        form = SeoSettingForm(request.POST, request.FILES, instance=setting)
        if form.is_valid():
            form.save()
            messages.success(request, 'تنظیمات سئو ذخیره شد.')
            return redirect('panel_seo')
    else:
        form = SeoSettingForm(instance=setting)
    return render(request, 'panel/seo.html', {
        'form': form,
        'setting': setting,
        'overrides': SeoOverride.objects.all(),
    })


@staff_member_required
def seo_override_edit(request, pk=None):
    return _save_model_view(
        request, SeoOverrideForm, SeoOverride, pk, 'تنظیم سئوی صفحه',
        reverse('panel_seo') + '?tab=pages', is_multipart=True,
    )


@staff_member_required
@require_POST
def seo_override_delete(request, pk):
    override = get_object_or_404(SeoOverride, pk=pk)
    override.delete()
    messages.success(request, 'تنظیم سئوی صفحه حذف شد.')
    return redirect(reverse('panel_seo') + '?tab=pages')


urlpatterns = [
    path('panel/', dashboard, name='panel_home'),
    path('panel/users/', panel_users, name='panel_users'),
    path('panel/users/<int:pk>/edit/', user_edit, name='panel_user_edit'),
    path('panel/users/<int:pk>/delete/', user_delete, name='panel_user_delete'),
    path('panel/comics/', panel_comics, name='panel_comics'),
    path('panel/comics/new/', comic_edit, name='panel_comic_add'),
    path('panel/comics/<int:pk>/edit/', comic_edit, name='panel_comic_edit'),
    path('panel/comics/<int:pk>/manage/', panel_comic_manage, name='panel_comic_manage'),
    path('panel/comics/<int:pk>/delete/', comic_delete, name='panel_comic_delete'),
    path('panel/publishers/', panel_publishers, name='panel_publishers'),
    path('panel/publishers/new/', publisher_edit, name='panel_publisher_add'),
    path('panel/publishers/<int:pk>/edit/', publisher_edit, name='panel_publisher_edit'),
    path('panel/publishers/<int:pk>/delete/', publisher_delete, name='panel_publisher_delete'),
    path('panel/publishers/<int:pk>/toggle/', publisher_toggle, name='panel_publisher_toggle'),
    path('panel/groups/', panel_groups, name='panel_groups'),
    path('panel/groups/new/', group_edit, name='panel_group_add'),
    path('panel/groups/<int:pk>/edit/', group_edit, name='panel_group_edit'),
    path('panel/groups/<int:pk>/delete/', group_delete, name='panel_group_delete'),
    path('panel/groups/<int:pk>/toggle/', group_toggle, name='panel_group_toggle'),
    path('panel/comics/<int:comic_id>/seasons/new/', season_add, name='panel_season_add'),
    path('panel/seasons/<int:pk>/edit/', season_edit, name='panel_season_edit'),
    path('panel/seasons/<int:pk>/delete/', season_delete, name='panel_season_delete'),
    path('panel/seasons/<int:pk>/toggle/', season_toggle, name='panel_season_toggle'),
    path('panel/seasons/<int:season_id>/episodes/new/', episode_add, name='panel_episode_add'),
    path('panel/episodes/<int:pk>/edit/', episode_edit, name='panel_episode_edit'),
    path('panel/episodes/<int:pk>/delete/', episode_delete, name='panel_episode_delete'),
    path('panel/episodes/<int:pk>/toggle/', episode_toggle, name='panel_episode_toggle'),
    path('panel/comics/<int:comic_id>/credits/new/', credit_add, name='panel_credit_add'),
    path('panel/credits/<int:pk>/edit/', credit_edit, name='panel_credit_edit'),
    path('panel/credits/<int:pk>/delete/', credit_delete, name='panel_credit_delete'),
    path('panel/creators/', panel_creators, name='panel_creators'),
    path('panel/creators/new/', creator_edit, name='panel_creator_add'),
    path('panel/creators/<int:pk>/edit/', creator_edit, name='panel_creator_edit'),
    path('panel/creators/<int:pk>/delete/', creator_delete, name='panel_creator_delete'),
    path('panel/subscriptions/', panel_subscriptions, name='panel_subscriptions'),
    path('panel/subscriptions/plans/new/', plan_edit, name='panel_plan_add'),
    path('panel/subscriptions/plans/<int:pk>/edit/', plan_edit, name='panel_plan_edit'),
    path('panel/subscriptions/plans/<int:pk>/delete/', plan_delete, name='panel_plan_delete'),
    path('panel/subscriptions/plans/<int:pk>/toggle/', plan_toggle, name='panel_plan_toggle'),
    path('panel/subscriptions/new/', subscription_edit, name='panel_subscription_add'),
    path('panel/subscriptions/<int:pk>/edit/', subscription_edit, name='panel_subscription_edit'),
    path('panel/subscriptions/<int:pk>/delete/', subscription_delete, name='panel_subscription_delete'),
    path('panel/subscriptions/<int:pk>/activate/', subscription_activate, name='panel_subscription_activate'),
    path('panel/characters/', panel_characters, name='panel_characters'),
    path('panel/characters/new/', character_edit, name='panel_character_add'),
    path('panel/characters/<int:pk>/edit/', character_edit, name='panel_character_edit'),
    path('panel/characters/<int:pk>/delete/', character_delete, name='panel_character_delete'),
    path('panel/messages/', panel_messages, name='panel_messages'),
    path('panel/messages/<int:pk>/', message_detail, name='panel_message_detail'),
    path('panel/messages/<int:pk>/delete/', message_delete, name='panel_message_delete'),
    path('panel/content/', panel_content, name='panel_content'),
    path('panel/content/app-releases/upload/', app_release_upload, name='panel_app_release_upload'),
    path('panel/content/app-releases/<int:pk>/toggle/', app_release_toggle, name='panel_app_release_toggle'),
    path('panel/content/app-releases/<int:pk>/delete/', app_release_delete, name='panel_app_release_delete'),
    path('panel/labels/', panel_labels, name='panel_labels'),
    path('panel/labels/new/', label_edit, name='panel_label_add'),
    path('panel/labels/<int:pk>/edit/', label_edit, name='panel_label_edit'),
    path('panel/labels/<int:pk>/delete/', label_delete, name='panel_label_delete'),
    path('panel/home-sections/order/', home_sections_order, name='panel_home_sections_order'),
    path('panel/home-sections/<int:pk>/toggle/', home_section_toggle, name='panel_home_section_toggle'),
    path('panel/seo/', panel_seo, name='panel_seo'),
    path('panel/seo/overrides/new/', seo_override_edit, name='panel_seo_override_add'),
    path('panel/seo/overrides/<int:pk>/edit/', seo_override_edit, name='panel_seo_override_edit'),
    path('panel/seo/overrides/<int:pk>/delete/', seo_override_delete, name='panel_seo_override_delete'),
]
