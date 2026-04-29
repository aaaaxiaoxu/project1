from django.contrib import admin
from .models import User

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ['id', 'username', 'email', 'nickname', 'school', 'balance', 'is_active', 'date_joined']
    list_filter = ['is_active', 'is_staff', 'school']
    search_fields = ['username', 'email', 'nickname', 'student_id']
    readonly_fields = ['date_joined', 'last_login']
    list_per_page = 20
