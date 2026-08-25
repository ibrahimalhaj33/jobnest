from django.contrib import admin

from .models import Conversation, Interview, Message, SupportTicket


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    readonly_fields = ['sender', 'body', 'is_read', 'created_at']
    can_delete = False


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ['seeker', 'employer', 'job', 'updated_at']
    search_fields = ['seeker__email', 'employer__email']
    inlines = [MessageInline]


@admin.register(Interview)
class InterviewAdmin(admin.ModelAdmin):
    list_display = ['application', 'scheduled_for', 'duration_minutes', 'status']
    list_filter = ['status', 'scheduled_for']
    search_fields = ['application__applicant__email', 'application__job__title']


@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    list_display = ['subject', 'user', 'category', 'status', 'created_at']
    list_filter = ['status', 'category', 'created_at']
    search_fields = ['subject', 'message', 'user__email']
    actions = ['mark_resolved']

    @admin.action(description='Mark selected tickets as resolved')
    def mark_resolved(self, request, queryset):
        updated = queryset.update(status=SupportTicket.Status.RESOLVED)
        self.message_user(request, f'{updated} ticket(s) resolved.')
