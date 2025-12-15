from django.contrib import admin
from django.contrib import admin
from .models import (
    Company,
    Job,
    Resume,
    Match,
    Application,
    SavedJob,
)


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'owner', 'location', 'founded_year')
    search_fields = ('name', 'location')
    list_filter = ('founded_year',)


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'company',
        'category',
        'experience_level',
        'status',
        'salary_min',
        'salary_max',
        'created_at'
    )
    
    list_filter = ('status', 'company', 'category', 'experience_level')
    search_fields = ('title', 'description', 'location')
    readonly_fields = ('created_at',)

    def display_skills(self, obj):
        return ", ".join(obj.required_skills)
    display_skills.short_description = "Required Skills"


@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'uploaded_at', 'total_words')
    search_fields = ('title', 'user__username')
    readonly_fields = ('uploaded_at',)
    list_filter = ('uploaded_at',)


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = ('resume', 'job', 'match_score', 'created_at')
    list_filter = ('job__company', 'match_score')
    search_fields = ('resume__title', 'job__title')
    readonly_fields = ('created_at',)

@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('applicant', 'job', 'status', 'applied_at')
    list_filter = ('status', 'job__company')
    search_fields = ('applicant__username', 'job__title')
    readonly_fields = ('applied_at',)


@admin.register(SavedJob)
class SavedJobAdmin(admin.ModelAdmin):
    list_display = ('user', 'job', 'saved_at')
    readonly_fields = ('saved_at',)