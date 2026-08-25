"""Role-based permissions shared across the API."""

from rest_framework.permissions import BasePermission

from .models import User


class IsSeeker(BasePermission):
    message = 'Only job seekers can perform this action.'

    def has_permission(self, request, view):
        return bool(request.user.is_authenticated and request.user.is_seeker)


class IsEmployer(BasePermission):
    message = 'Only employers can perform this action.'

    def has_permission(self, request, view):
        return bool(request.user.is_authenticated and request.user.is_employer)


class IsAdminRole(BasePermission):
    """
    Allows platform administrators through.

    Django superusers are included so the account created by `createsuperuser`
    can moderate without extra setup.
    """

    message = 'Only administrators can perform this action.'

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user.is_authenticated
            and (user.role == User.Role.ADMIN or user.is_superuser)
        )
