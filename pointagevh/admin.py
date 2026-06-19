from django.contrib import admin

from .models import (
    Activity,
    AttendanceSession,
    Department,
    Member,
    MemberDepartment,
    Presence,
    UserDepartment,
)


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    search_fields = ('name',)


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'sex', 'external_id')
    search_fields = ('full_name', 'external_id')
    list_filter = ('sex',)


@admin.register(MemberDepartment)
class MemberDepartmentAdmin(admin.ModelAdmin):
    list_display = ('member', 'department')
    search_fields = ('member__full_name', 'department__name')


@admin.register(UserDepartment)
class UserDepartmentAdmin(admin.ModelAdmin):
    list_display = ('user', 'department')
    search_fields = ('user__username', 'department__name')


@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    list_display = ('name', 'starts_at')
    search_fields = ('name',)


@admin.register(AttendanceSession)
class AttendanceSessionAdmin(admin.ModelAdmin):
    list_display = ('id', 'activity', 'label', 'created_at')
    list_filter = ('activity',)


@admin.register(Presence)
class PresenceAdmin(admin.ModelAdmin):
    list_display = ('attendance_session', 'member', 'service_1', 'service_2', 'created_at')
    list_filter = ('attendance_session', 'service_1', 'service_2')
    search_fields = ('member__full_name',)
