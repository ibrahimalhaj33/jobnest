from rest_framework.permissions import BasePermission


class IsJobOwner(BasePermission):
    """Only the employer who created a posting may change or delete it."""

    message = 'You can only manage your own job postings.'

    def has_object_permission(self, request, view, obj):
        return obj.employer_id == request.user.id
