from rest_framework import serializers

from .models import Report


class ReportSerializer(serializers.ModelSerializer):
    reporter_name = serializers.CharField(source='reporter.full_name', read_only=True)
    reporter_email = serializers.EmailField(source='reporter.email', read_only=True)
    kind_display = serializers.CharField(source='get_kind_display', read_only=True)
    reason_display = serializers.CharField(source='get_reason_display', read_only=True)

    class Meta:
        model = Report
        fields = [
            'id',
            'reporter_name',
            'reporter_email',
            'kind',
            'kind_display',
            'target_id',
            'target_label',
            'reason',
            'reason_display',
            'details',
            'status',
            'admin_note',
            'created_at',
        ]
        read_only_fields = ['status', 'admin_note', 'created_at', 'target_label']


class ReviewReportSerializer(serializers.Serializer):
    """An administrator's decision on a report."""

    status = serializers.ChoiceField(
        choices=[Report.Status.ACTIONED, Report.Status.DISMISSED]
    )
    admin_note = serializers.CharField(required=False, allow_blank=True)
    # Optional: take the reported job down at the same time.
    unpublish_job = serializers.BooleanField(default=False)
