from rest_framework import permissions


def _is_in_group(user, *group_names):
    return user and user.groups.filter(name__in=group_names).exists()


class IsAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and (user.is_superuser or user.is_staff or _is_in_group(user, "Admin")))


class IsManager(permissions.BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and _is_in_group(user, "Manager"))


class IsDeliveryCrew(permissions.BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and _is_in_group(user, "Delivery Crew", "DeliveryCrew"))


class IsCustomer(permissions.BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        return not (_is_in_group(user, "Manager") or _is_in_group(user, "Delivery Crew", "DeliveryCrew"))