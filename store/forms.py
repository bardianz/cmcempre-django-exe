from urllib.parse import urlparse

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from .models import (
    AppRelease, Character, Comic,
    ComicCredit, ComicGroup, ComicLabel, Creator, Episode, Publisher, Season, SeoOverride,
    SeoSetting, Subscription, SubscriptionPlan, file_extension,
)


SOURCE_URL_EXTENSIONS = ('cbr', 'cbz', 'zip', 'pdf')


def validate_source_url(value):
    """Validate an admin-entered direct comic file URL."""
    url = (value or '').strip()
    if not url:
        return url
    parsed = urlparse(url)
    if parsed.scheme not in ('http', 'https') or not parsed.netloc:
        raise forms.ValidationError('لینک باید یک آدرس معتبر با http:// یا https:// باشد.')
    if file_extension(url) not in SOURCE_URL_EXTENSIONS:
        raise forms.ValidationError('لینک باید به فایل CBR، CBZ، ZIP یا PDF اشاره کند.')
    return url


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label='نام کاربری',
        widget=forms.TextInput(attrs={'class': 'field', 'placeholder': 'نام کاربری'}),
    )
    password = forms.CharField(
        label='رمز عبور',
        widget=forms.PasswordInput(attrs={'class': 'field', 'placeholder': 'رمز عبور'}),
    )


class RegisterForm(UserCreationForm):
    username = forms.CharField(
        label='نام کاربری',
        widget=forms.TextInput(attrs={'class': 'field', 'placeholder': 'نام کاربری'}),
    )
    email = forms.EmailField(
        label='ایمیل',
        required=False,
        widget=forms.EmailInput(attrs={'class': 'field', 'placeholder': 'ایمیل (اختیاری)'}),
    )
    password1 = forms.CharField(
        label='رمز عبور',
        widget=forms.PasswordInput(attrs={'class': 'field', 'placeholder': 'رمز عبور'}),
    )
    password2 = forms.CharField(
        label='تکرار رمز عبور',
        widget=forms.PasswordInput(attrs={'class': 'field', 'placeholder': 'تکرار رمز عبور'}),
    )


class PanelStyledFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault('class', 'check-input')
            elif isinstance(widget, (forms.ClearableFileInput, forms.FileInput)):
                widget.attrs.setdefault('class', 'field file-field')
            else:
                widget.attrs.setdefault('class', 'field')


class CharacterForm(PanelStyledFormMixin, forms.ModelForm):
    class Meta:
        model = Character
        fields = ['name', 'slug', 'role', 'description', 'image', 'image_alt', 'color']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'field'}),
            'slug': forms.TextInput(attrs={'class': 'field'}),
            'description': forms.Textarea(attrs={'class': 'field', 'rows': 3}),
            'image_alt': forms.TextInput(attrs={'class': 'field', 'placeholder': 'در صورت خالی بودن، نام شخصیت استفاده می‌شود.'}),
        }


class PublisherForm(PanelStyledFormMixin, forms.ModelForm):
    class Meta:
        model = Publisher
        fields = ['name', 'slug', 'description', 'logo', 'logo_alt', 'order', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'field'}),
            'slug': forms.TextInput(attrs={'class': 'field'}),
            'description': forms.Textarea(attrs={'class': 'field', 'rows': 3}),
            'logo_alt': forms.TextInput(attrs={'class': 'field', 'placeholder': 'در صورت خالی بودن، نام ناشر استفاده می‌شود.'}),
        }


class ComicGroupForm(PanelStyledFormMixin, forms.ModelForm):
    class Meta:
        model = ComicGroup
        fields = ['name', 'slug', 'description', 'image', 'image_alt', 'order', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'field'}),
            'slug': forms.TextInput(attrs={'class': 'field'}),
            'description': forms.Textarea(attrs={'class': 'field', 'rows': 3}),
            'image_alt': forms.TextInput(attrs={'class': 'field', 'placeholder': 'در صورت خالی بودن، نام گروه استفاده می‌شود.'}),
        }


class ScrollCheckboxSelectMultiple(forms.CheckboxSelectMultiple):
    template_name = 'panel/forms/scroll_checkbox_select.html'


class ComicForm(PanelStyledFormMixin, forms.ModelForm):
    class Meta:
        model = Comic
        fields = [
            'title', 'slug', 'cover', 'cover_alt', 'description', 'characters', 'labels',
            'publisher', 'groups', 'page_count', 'release_date', 'download_url', 'is_featured',
            'translator', 'cleaner', 'typist', 'cover_artist',
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': 'field'}),
            'slug': forms.TextInput(attrs={'class': 'field'}),
            'description': forms.Textarea(attrs={'class': 'field', 'rows': 4}),
            'release_date': forms.DateInput(attrs={'class': 'field', 'type': 'date'}),
            'cover_alt': forms.TextInput(attrs={'class': 'field', 'placeholder': 'در صورت خالی بودن، عنوان کامیک استفاده می‌شود.'}),
            'characters': ScrollCheckboxSelectMultiple(attrs={'class': 'field'}),
            'labels': ScrollCheckboxSelectMultiple(attrs={'class': 'field'}),
            'groups': ScrollCheckboxSelectMultiple(attrs={'class': 'field'}),
            'translator': forms.TextInput(attrs={'class': 'field', 'placeholder': 'مثلاً its_efxx و مهدی بهرامی'}),
            'cleaner': forms.TextInput(attrs={'class': 'field', 'placeholder': 'مثلاً محمدحسین'}),
            'typist': forms.TextInput(attrs={'class': 'field', 'placeholder': 'مثلاً john doe'}),
            'cover_artist': forms.TextInput(attrs={'class': 'field', 'placeholder': 'مثلاً john doe'}),
            'download_url': forms.URLInput(attrs={
                'class': 'field', 'dir': 'ltr',
                'placeholder': 'https://dl.example.com/comic-001.cbz',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['publisher'].empty_label = '— بدون ناشر —'
        self.fields['publisher'].help_text = (
            'برای آپلود لوگو و ساخت ناشران جدید از بخش «ناشران» در پنل استفاده کنید.'
        )
        self.fields['groups'].help_text = (
            'گروه‌هایی مثل مردان ایکس، لیگ عدالت یا انتقام‌جویان را از بخش «گروه‌ها» بسازید.'
        )
        self.fields['download_url'].help_text = (
            'لینک مستقیم فایل CBR، CBZ، ZIP یا PDF. فایل در سرور دانلود و کش می‌شود و '
            'کاربر فقط به‌صورت آنلاین آن را می‌خواند؛ لینک یا فایل به کاربر نمایش داده نمی‌شود.'
        )

    def clean_download_url(self):
        return validate_source_url(self.cleaned_data.get('download_url'))


class ComicLabelForm(PanelStyledFormMixin, forms.ModelForm):
    class Meta:
        model = ComicLabel
        fields = ['name', 'slug', 'color', 'text_color', 'order', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'field'}),
            'slug': forms.TextInput(attrs={'class': 'field'}),
            'color': forms.TextInput(attrs={'class': 'field', 'type': 'color'}),
            'text_color': forms.TextInput(attrs={'class': 'field', 'type': 'color'}),
        }


class SeoSettingForm(PanelStyledFormMixin, forms.ModelForm):
    class Meta:
        model = SeoSetting
        exclude = ['updated_at']
        widgets = {
            'default_description': forms.Textarea(attrs={'class': 'field', 'rows': 3}),
            'default_keywords': forms.Textarea(attrs={'class': 'field', 'rows': 2}),
            'robots_txt': forms.Textarea(attrs={'class': 'field', 'rows': 6}),
            'og_description': forms.Textarea(attrs={'class': 'field', 'rows': 3}),
            'custom_head': forms.Textarea(attrs={'class': 'field', 'rows': 6}),
        }


class SeoOverrideForm(PanelStyledFormMixin, forms.ModelForm):
    class Meta:
        model = SeoOverride
        fields = ['path', 'title', 'description', 'keywords', 'og_image', 'noindex', 'is_active']
        widgets = {
            'path': forms.TextInput(attrs={'class': 'field', 'placeholder': '/about/'}),
            'title': forms.TextInput(attrs={'class': 'field'}),
            'description': forms.Textarea(attrs={'class': 'field', 'rows': 3}),
            'keywords': forms.Textarea(attrs={'class': 'field', 'rows': 2}),
        }

    def clean_path(self):
        path = (self.cleaned_data.get('path') or '').strip()
        if path and not path.startswith('/'):
            path = '/' + path
        return path



class PanelUserForm(PanelStyledFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'is_active', 'is_staff']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'field'}),
            'email': forms.EmailInput(attrs={'class': 'field'}),
            'first_name': forms.TextInput(attrs={'class': 'field'}),
        }


class ContactForm(forms.Form):
    name = forms.CharField(
        label='نام شما',
        max_length=120,
        widget=forms.TextInput(attrs={'class': 'field', 'placeholder': 'نام شما'}),
    )
    email = forms.EmailField(
        label='ایمیل',
        widget=forms.EmailInput(attrs={'class': 'field', 'placeholder': 'you@example.com'}),
    )
    subject = forms.CharField(
        label='موضوع',
        max_length=160,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'field', 'placeholder': 'مثلاً مشکل در دانلود، پیشنهاد، سوال…',
        }),
    )
    message = forms.CharField(
        label='پیام',
        widget=forms.Textarea(attrs={
            'class': 'field', 'rows': 6, 'placeholder': 'پیامت را اینجا بنویس…',
        }),
    )

    @classmethod
    def from_user(cls, user):
        if not user or not user.is_authenticated:
            return cls()
        full_name = (user.get_full_name() or '').strip()
        name = full_name or user.first_name.strip() or user.username
        return cls(initial={
            'name': name,
            'email': user.email or '',
        })


class AppReleaseForm(PanelStyledFormMixin, forms.ModelForm):
    class Meta:
        model = AppRelease
        fields = ['platform', 'version', 'file', 'changelog', 'is_active']
        widgets = {
            'platform': forms.Select(attrs={'class': 'field'}),
            'version': forms.TextInput(attrs={'class': 'field', 'placeholder': 'مثلاً 1.2.0'}),
            'file': forms.ClearableFileInput(attrs={'class': 'field file-field'}),
            'changelog': forms.Textarea(attrs={'class': 'field', 'rows': 3, 'placeholder': 'تغییرات این نسخه (اختیاری)'}),
        }

    def clean_file(self):
        uploaded = self.cleaned_data.get('file')
        if uploaded and getattr(uploaded, 'size', 0) > 400 * 1024 * 1024:
            raise forms.ValidationError('حجم فایل نباید بیشتر از ۴۰۰ مگابایت باشد.')
        return uploaded


class SeasonForm(PanelStyledFormMixin, forms.ModelForm):
    class Meta:
        model = Season
        fields = ['number', 'title', 'description', 'is_published']
        widgets = {
            'number': forms.NumberInput(attrs={'class': 'field', 'min': 1}),
            'title': forms.TextInput(attrs={'class': 'field', 'placeholder': 'مثلاً فصل اول'}),
            'description': forms.Textarea(attrs={'class': 'field', 'rows': 2}),
        }


class EpisodeForm(PanelStyledFormMixin, forms.ModelForm):
    class Meta:
        model = Episode
        fields = ['number', 'title', 'description', 'download_url', 'page_count', 'is_published']
        widgets = {
            'number': forms.NumberInput(attrs={'class': 'field', 'min': 1}),
            'title': forms.TextInput(attrs={'class': 'field', 'placeholder': 'عنوان اپیزود'}),
            'description': forms.Textarea(attrs={'class': 'field', 'rows': 2}),
            'download_url': forms.URLInput(attrs={
                'class': 'field', 'dir': 'ltr',
                'placeholder': 'https://dl.example.com/episode-001.cbz',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['download_url'].help_text = (
            'لینک مستقیم فایل CBR، CBZ، ZIP یا PDF. فایل در سرور دانلود و کش می‌شود و '
            'کاربر فقط به‌صورت آنلاین آن را می‌خواند؛ لینک یا فایل به کاربر نمایش داده نمی‌شود.'
        )

    def clean_download_url(self):
        return validate_source_url(self.cleaned_data.get('download_url'))

    def clean(self):
        cleaned = super().clean()
        url = (cleaned.get('download_url') or '').strip()
        has_legacy_file = bool(self.instance and self.instance.pk and self.instance.file)
        if not url and not has_legacy_file and 'download_url' not in self.errors:
            self.add_error('download_url', 'برای هر اپیزود باید لینک مطالعه آنلاین ثبت شود.')
        return cleaned


class CreatorForm(PanelStyledFormMixin, forms.ModelForm):
    class Meta:
        model = Creator
        fields = ['name', 'slug', 'role', 'bio', 'photo', 'photo_alt', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'field'}),
            'slug': forms.TextInput(attrs={'class': 'field'}),
            'bio': forms.Textarea(attrs={'class': 'field', 'rows': 4}),
            'photo_alt': forms.TextInput(attrs={'class': 'field', 'placeholder': 'در صورت خالی بودن، نام عامل استفاده می‌شود.'}),
        }


class ComicCreditForm(PanelStyledFormMixin, forms.ModelForm):
    class Meta:
        model = ComicCredit
        fields = ['creator', 'role', 'order']
        widgets = {
            'creator': forms.Select(attrs={'class': 'field'}),
            'role': forms.Select(attrs={'class': 'field'}),
            'order': forms.NumberInput(attrs={'class': 'field', 'min': 0}),
        }


class SubscriptionPlanForm(PanelStyledFormMixin, forms.ModelForm):
    class Meta:
        model = SubscriptionPlan
        fields = ['name', 'duration_days', 'price', 'description', 'order', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'field'}),
            'duration_days': forms.NumberInput(attrs={'class': 'field', 'min': 1}),
            'price': forms.NumberInput(attrs={'class': 'field', 'min': 0}),
            'description': forms.Textarea(attrs={'class': 'field', 'rows': 2}),
            'order': forms.NumberInput(attrs={'class': 'field', 'min': 0}),
        }


class SubscriptionForm(PanelStyledFormMixin, forms.ModelForm):
    class Meta:
        model = Subscription
        fields = ['user', 'plan', 'status', 'price', 'starts_at', 'expires_at']
        widgets = {
            'user': forms.Select(attrs={'class': 'field'}),
            'plan': forms.Select(attrs={'class': 'field'}),
            'status': forms.Select(attrs={'class': 'field'}),
            'price': forms.NumberInput(attrs={'class': 'field', 'min': 0}),
            'starts_at': forms.DateTimeInput(attrs={'class': 'field', 'type': 'datetime-local'}),
            'expires_at': forms.DateTimeInput(attrs={'class': 'field', 'type': 'datetime-local'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['user'].queryset = User.objects.order_by('username')
        self.fields['plan'].queryset = SubscriptionPlan.objects.order_by('order', 'id')

    def save(self, commit=True):
        subscription = super().save(commit=False)
        if subscription.status == 'active' and subscription.expires_at is None:
            from django.utils import timezone
            from datetime import timedelta
            start = subscription.starts_at or timezone.now()
            subscription.starts_at = start
            subscription.expires_at = start + timedelta(days=subscription.plan.duration_days)
        if commit:
            subscription.save()
            self.save_m2m()
        return subscription
