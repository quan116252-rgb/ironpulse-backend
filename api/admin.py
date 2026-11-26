
from django.contrib import admin
from .models import (
    ContactMessage,
    MemberPackage,
    CheckInLog,
    Trainer,
    GymPackage,
    ClassRegistration,
    PackageChangeRequest,
)


# ==================================================
# ĐĂNG KÝ LỚP HỌC
# ==================================================

@admin.register(ClassRegistration)
class ClassRegistrationAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'member_name',
        'phone',
        'class_name',
        'schedule',
        'status',
        'created_at',
    )

    list_filter = ('status', 'created_at')

    search_fields = (
        'member_name',
        'phone',
        'class_name',
    )

    list_editable = ('status',)


# ==================================================
# ĐĂNG KÝ GÓI TẬP
# ==================================================

@admin.register(GymPackage)
class GymPackageAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'name',
        'price',
        'duration_months',
    )

    search_fields = ('name',)


# ==================================================
# ĐĂNG KÝ HUẤN LUYỆN VIÊN
# ==================================================

@admin.register(Trainer)
class TrainerAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'name',
        'specialty',
        'experience_years',
        'phone',
    )

    search_fields = (
        'name',
        'specialty',
        'phone',
    )


# ==================================================
# ĐĂNG KÝ LỊCH SỬ CHECK-IN
# ==================================================

@admin.register(CheckInLog)
class CheckInLogAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'member_name',
        'phone',
        'check_in_time',
    )

    search_fields = (
        'member_name',
        'phone',
    )

    list_filter = ('check_in_time',)


# ==================================================
# ĐĂNG KÝ TIN NHẮN LIÊN HỆ
# ==================================================

@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = (
        'full_name',
        'email',
        'created_at',
    )

    search_fields = (
        'full_name',
        'email',
        'message',
    )

    list_filter = ('created_at',)

    readonly_fields = ('created_at',)


# ==================================================
# ĐĂNG KÝ HỘI VIÊN
# ==================================================

@admin.register(MemberPackage)
class MemberPackageAdmin(admin.ModelAdmin):
    list_display = (
        'full_name',
        'email',
        'phone',
        'package_name',
        'start_date',
        'end_date',
    )

    search_fields = (
        'full_name',
        'email',
        'phone',
    )

    list_filter = (
        'package_name',
        'start_date',
        'end_date',
    )


# ==================================================
# QUẢN LÝ YÊU CẦU CHUYỂN ĐỔI GÓI TẬP
# ==================================================

@admin.register(PackageChangeRequest)
class PackageChangeRequestAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'member_name',
        'member_email',
        'old_package',
        'new_package',
        'amount_difference',
        'status',
        'created_at',
    )

    list_filter = (
        'status',
        'created_at',
        'old_package',
        'new_package',
    )

    search_fields = (
        'user__username',
        'user__email',
        'member_package__full_name',
        'member_package__email',
        'member_package__phone',
        'old_package__name',
        'new_package__name',
    )

    readonly_fields = (
        'user',
        'member_package',
        'old_package',
        'new_package',
        'old_package_price',
        'new_package_price',
        'total_days',
        'used_days',
        'remaining_days',
        'remaining_value',
        'amount_difference',
        'reason',
        'bank_name',
        'bank_account_name',
        'bank_account_number',
        'status',
        'reviewed_by',
        'created_at',
        'reviewed_at',
    )

    fieldsets = (
        (
            'Thông tin hội viên',
            {
                'fields': (
                    'user',
                    'member_package',
                )
            }
        ),
        (
            'Thông tin chuyển đổi',
            {
                'fields': (
                    'old_package',
                    'new_package',
                    'reason',
                )
            }
        ),
        (
            'Chi tiết tính toán',
            {
                'fields': (
                    'old_package_price',
                    'new_package_price',
                    'total_days',
                    'used_days',
                    'remaining_days',
                    'remaining_value',
                    'amount_difference',
                )
            }
        ),
        (
            'Thông tin ngân hàng hoàn tiền',
            {
                'fields': (
                    'bank_name',
                    'bank_account_name',
                    'bank_account_number',
                )
            }
        ),
        (
            'Trạng thái xử lý',
            {
                'fields': (
                    'status',
                    'admin_note',
                    'reviewed_by',
                    'created_at',
                    'reviewed_at',
                )
            }
        ),
    )

    def member_name(self, obj):
        return obj.member_package.full_name

    member_name.short_description = 'Hội viên'

    def member_email(self, obj):
        return obj.member_package.email

    member_email.short_description = 'Email hội viên'

    def has_delete_permission(self, request, obj=None):
        # Không cho xóa yêu cầu chuyển đổi để giữ lịch sử
        return False
