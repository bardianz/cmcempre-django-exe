from django.contrib import admin

from .models import (
    AppRelease, Character, Comic, ComicGroup, ContactMessage, Publisher,
)


@admin.register(AppRelease)
class AppReleaseAdmin(admin.ModelAdmin):
    list_display = ('platform', 'version', 'size', 'is_active', 'created_at')
    list_filter = ('platform', 'is_active')


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'subject', 'user', 'created_at')
    search_fields = ('name', 'email', 'subject', 'message')


@admin.register(Character)
class CharacterAdmin(admin.ModelAdmin):
    list_display = ('name', 'role', 'color')
    list_filter = ('role',)
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Publisher)
class PublisherAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'order', 'is_active')
    list_editable = ('order', 'is_active')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(ComicGroup)
class ComicGroupAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'order', 'is_active')
    list_editable = ('order', 'is_active')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Comic)
class ComicAdmin(admin.ModelAdmin):
    list_display = ('title', 'publisher', 'price', 'discount', 'is_featured', 'created_at')
    list_filter = ('is_featured', 'characters')
    search_fields = ('title', 'description')
    filter_horizontal = ('characters', 'groups')
    prepopulated_fields = {'slug': ('title',)}
    fieldsets = (
        (None, {'fields': ('title', 'slug', 'cover', 'cover_alt', 'description', 'characters', 'groups')}),
        ('مشخصات', {'fields': (
            'publisher', 'publisher_name', 'page_count', 'release_date',
            'translator', 'cleaner', 'typist', 'cover_artist',
        )}),
        ('مطالعه', {'fields': ('download_url', 'file', 'is_featured')}),
    )
