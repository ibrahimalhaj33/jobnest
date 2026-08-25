from django.contrib import admin

from .models import (
    Assessment,
    AssessmentAttempt,
    Choice,
    Course,
    CourseRegistration,
    Question,
)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ['title', 'provider', 'location', 'duration', 'start_date', 'is_active']
    list_filter = ['is_active', 'location', 'start_date']
    search_fields = ['title', 'provider']


@admin.register(CourseRegistration)
class CourseRegistrationAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'course', 'email', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['full_name', 'email', 'course__title']
    actions = ['confirm_selected']

    @admin.action(description='Confirm selected registrations')
    def confirm_selected(self, request, queryset):
        updated = queryset.update(status=CourseRegistration.Status.CONFIRMED)
        self.message_user(request, f'{updated} registration(s) confirmed.')


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 4


class QuestionInline(admin.StackedInline):
    model = Question
    extra = 1
    show_change_link = True


@admin.register(Assessment)
class AssessmentAdmin(admin.ModelAdmin):
    list_display = ['title', 'skill_area', 'question_count', 'is_active']
    list_filter = ['is_active', 'skill_area']
    search_fields = ['title', 'skill_area']
    inlines = [QuestionInline]


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['text', 'assessment', 'order']
    list_filter = ['assessment']
    search_fields = ['text']
    # Choices are edited alongside their question, marking the correct one.
    inlines = [ChoiceInline]


@admin.register(AssessmentAttempt)
class AssessmentAttemptAdmin(admin.ModelAdmin):
    list_display = ['user', 'assessment', 'score', 'correct_count', 'total_questions', 'created_at']
    list_filter = ['assessment', 'created_at']
    search_fields = ['user__email', 'user__full_name']
    readonly_fields = ['created_at']
