from django.contrib import admin

from .models import Report


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ['target_label', 'kind', 'reason', 'reporter', 'status', 'created_at']
    list_filter = ['status', 'kind', 'reason', 'created_at']
    search_fields = ['target_label', 'details', 'reporter__email']
    readonly_fields = ['reporter', 'kind', 'target_id', 'target_label', 'created_at']
    actions = ['mark_actioned', 'mark_dismissed']

    @admin.action(description='Mark selected reports as actioned')
    def mark_actioned(self, request, queryset):
        updated = queryset.update(status=Report.Status.ACTIONED, reviewed_by=request.user)
        self.message_user(request, f'{updated} report(s) marked as actioned.')

    @admin.action(description='Dismiss selected reports')
    def mark_dismissed(self, request, queryset):
        updated = queryset.update(status=Report.Status.DISMISSED, reviewed_by=request.user)
        self.message_user(request, f'{updated} report(s) dismissed.')
