from django.contrib import admin

from .models import Job, SavedJob


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ['title', 'company', 'location', 'salary_display', 'status', 'created_at']
    list_filter = ['status', 'salary_period', 'created_at']
    search_fields = ['title', 'description', 'location', 'employer__email']
    readonly_fields = ['created_at', 'updated_at']
    actions = ['approve_selected', 'reject_selected']

    @admin.action(description='Approve selected postings')
    def approve_selected(self, request, queryset):
        updated = queryset.filter(status=Job.Status.PENDING).update(
            status=Job.Status.APPROVED, reviewed_by=request.user
        )
        self.message_user(request, f'{updated} posting(s) approved.')

    @admin.action(description='Reject selected postings')
    def reject_selected(self, request, queryset):
        updated = queryset.filter(status=Job.Status.PENDING).update(
            status=Job.Status.REJECTED, reviewed_by=request.user
        )
        self.message_user(request, f'{updated} posting(s) rejected.')


@admin.register(SavedJob)
class SavedJobAdmin(admin.ModelAdmin):
    list_display = ['user', 'job', 'created_at']
    search_fields = ['user__email', 'job__title']
