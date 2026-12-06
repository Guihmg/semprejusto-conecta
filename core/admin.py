from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Activity, Assignment, Availability, User


@admin.register(User)
class AccountAdmin(UserAdmin):
    ordering = ["email"]
    list_display = ["email", "first_name", "role", "maior_de_16", "is_active"]
    search_fields = ["email", "first_name"]
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Identificação", {"fields": ("first_name", "role", "maior_de_16")}),
        ("Permissões", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Datas", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "first_name", "password1", "password2", "role", "maior_de_16")}),)
    readonly_fields = ("last_login", "date_joined")

    # Alterar contas inclui permissões e credenciais; esse acesso não é delegado
    # por permissões de modelo, para impedir elevação de privilégios por staff.
    def has_module_permission(self, request):
        return request.user.is_active and request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_active and request.user.is_superuser

    def has_add_permission(self, request):
        return request.user.is_active and request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_active and request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_active and request.user.is_superuser


class DomainReadOnlyAdmin(admin.ModelAdmin):
    """O fluxo operacional usa os serviços; o admin oferece inspeção dos registros."""
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Activity)
class ActivityAdmin(DomainReadOnlyAdmin):
    list_display = ["name", "date", "start_time", "status", "required_volunteers"]
    list_filter = ["status", "date"]


@admin.register(Availability)
class AvailabilityAdmin(DomainReadOnlyAdmin):
    list_display = ["volunteer", "date", "start_time", "end_time"]
    list_filter = ["date"]


@admin.register(Assignment)
class AssignmentAdmin(DomainReadOnlyAdmin):
    list_display = ["volunteer", "activity", "responsibility"]
