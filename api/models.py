
from django.db import models
from django.contrib.auth.models import User
from django.db.models import Q
from django.utils import timezone


# ==================================================
# LỚP HỌC
# ==================================================

class GymClass(models.Model):
    name = models.CharField(max_length=255)
    trainer = models.CharField(max_length=255)
    schedule = models.CharField(max_length=255)

    def __str__(self):
        return self.name


# ==================================================
# ĐĂNG KÝ LỚP HỌC
# ==================================================

class ClassRegistration(models.Model):

    STATUS_CHOICES = [
        ('PENDING', 'Chờ phê duyệt'),
        ('APPROVED', 'Đã duyệt'),
        ('REJECTED', 'Từ chối'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='class_registrations'
    )

    member_name = models.CharField(
        max_length=255,
        verbose_name="Tên hội viên"
    )

    phone = models.CharField(
        max_length=20,
        verbose_name="Số điện thoại"
    )

    class_name = models.CharField(
        max_length=255,
        verbose_name="Tên lớp học"
    )

    trainer = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name="Huấn luyện viên"
    )

    schedule = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name="Lịch học"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='PENDING',
        verbose_name="Trạng thái"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Ngày đăng ký"
    )

    def __str__(self):
        return f"{self.member_name} - {self.class_name}"


# ==================================================
# GÓI TẬP
# ==================================================

class GymPackage(models.Model):

    name = models.CharField(
        max_length=255,
        verbose_name="Tên gói tập"
    )

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Giá gói tập"
    )

    duration_months = models.IntegerField(
        default=1,
        verbose_name="Thời hạn (tháng)"
    )

    description = models.TextField(
        blank=True,
        null=True,
        verbose_name="Mô tả"
    )

    def __str__(self):
        return self.name


# ==================================================
# HUẤN LUYỆN VIÊN
# ==================================================

class Trainer(models.Model):

    name = models.CharField(max_length=255)

    specialty = models.CharField(max_length=255)

    experience_years = models.IntegerField(default=1)

    phone = models.CharField(max_length=20)

    bio = models.TextField(
        blank=True,
        null=True
    )

    avatar_url = models.URLField(
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.name


# ==================================================
# LỊCH SỬ CHECK-IN
# ==================================================

class CheckInLog(models.Model):

    member_name = models.CharField(max_length=255)

    phone = models.CharField(max_length=20)

    check_in_time = models.DateTimeField(
        default=timezone.now
    )

    def __str__(self):
        return f"{self.member_name} - {self.check_in_time}"


# ==================================================
# TIN NHẮN LIÊN HỆ
# ==================================================

class ContactMessage(models.Model):

    full_name = models.CharField(max_length=100)

    email = models.EmailField()

    message = models.TextField()

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.full_name} - {self.email}"


# ==================================================
# THÔNG TIN GÓI TẬP CỦA HỘI VIÊN
# ==================================================

class MemberPackage(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    full_name = models.CharField(
        max_length=150
    )

    email = models.EmailField()

    phone = models.CharField(
        max_length=20
    )

    package_name = models.CharField(
        max_length=100,
        default="Gói Chuẩn"
    )

    start_date = models.DateField()

    end_date = models.DateField()

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.full_name} - {self.package_name}"


# ==================================================
# YÊU CẦU CHUYỂN ĐỔI GÓI TẬP
# ==================================================

class PackageChangeRequest(models.Model):

    STATUS_CHOICES = [
        ('PENDING', 'Chờ phê duyệt'),
        ('APPROVED', 'Đã duyệt'),
        ('REJECTED', 'Từ chối'),
    ]

    # ----------------------------------------------
    # THÔNG TIN HỘI VIÊN
    # ----------------------------------------------

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='package_change_requests',
        verbose_name="Tài khoản hội viên"
    )

    member_package = models.ForeignKey(
        MemberPackage,
        on_delete=models.PROTECT,
        related_name='change_requests',
        verbose_name="Gói tập hiện tại"
    )

    # ----------------------------------------------
    # THÔNG TIN GÓI CŨ VÀ GÓI MỚI
    # ----------------------------------------------

    old_package = models.ForeignKey(
        GymPackage,
        on_delete=models.PROTECT,
        related_name='old_package_requests',
        verbose_name="Gói tập cũ"
    )

    new_package = models.ForeignKey(
        GymPackage,
        on_delete=models.PROTECT,
        related_name='new_package_requests',
        verbose_name="Gói tập mới"
    )

    # ----------------------------------------------
    # LƯU GIÁ TẠI THỜI ĐIỂM GỬI YÊU CẦU
    # ----------------------------------------------

    old_package_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Giá gói cũ"
    )

    new_package_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Giá gói mới"
    )

    # ----------------------------------------------
    # THÔNG TIN THỜI GIAN SỬ DỤNG
    # ----------------------------------------------

    total_days = models.PositiveIntegerField(
        verbose_name="Tổng số ngày của gói cũ"
    )

    used_days = models.PositiveIntegerField(
        verbose_name="Số ngày đã sử dụng"
    )

    remaining_days = models.PositiveIntegerField(
        verbose_name="Số ngày còn lại"
    )

    # ----------------------------------------------
    # GIÁ TRỊ GÓI CŨ CÒN LẠI
    # ----------------------------------------------

    remaining_value = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Giá trị còn lại của gói cũ"
    )

    # ----------------------------------------------
    # SỐ TIỀN CHÊNH LỆCH
    #
    # Dương: Hội viên cần thanh toán thêm
    # Âm: Hội viên dự kiến được hoàn tiền
    # Bằng 0: Không cần thanh toán thêm
    # ----------------------------------------------

    amount_difference = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Số tiền chênh lệch"
    )

    # ----------------------------------------------
    # LÝ DO CHUYỂN ĐỔI
    # ----------------------------------------------

    reason = models.TextField(
        verbose_name="Lý do chuyển đổi"
    )

    # ----------------------------------------------
    # THÔNG TIN TÀI KHOẢN NGÂN HÀNG
    # DÙNG KHI HỘI VIÊN ĐƯỢC HOÀN TIỀN
    # ----------------------------------------------

    bank_name = models.CharField(
        max_length=150,
        blank=True,
        null=True,
        verbose_name="Tên ngân hàng"
    )

    bank_account_name = models.CharField(
        max_length=150,
        blank=True,
        null=True,
        verbose_name="Tên chủ tài khoản"
    )

    bank_account_number = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name="Số tài khoản ngân hàng"
    )

    # ----------------------------------------------
    # TRẠNG THÁI YÊU CẦU
    # ----------------------------------------------

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='PENDING',
        verbose_name="Trạng thái yêu cầu"
    )

    # ----------------------------------------------
    # THÔNG TIN QUẢN TRỊ VIÊN XỬ LÝ
    # ----------------------------------------------

    admin_note = models.TextField(
        blank=True,
        null=True,
        verbose_name="Ghi chú của quản trị viên"
    )

    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_package_requests',
        verbose_name="Người phê duyệt"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Ngày gửi yêu cầu"
    )

    reviewed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Ngày xử lý"
    )

    # ----------------------------------------------
    # RÀNG BUỘC DỮ LIỆU
    # ----------------------------------------------

    class Meta:

        ordering = ['-created_at']

        constraints = [
            models.UniqueConstraint(
                fields=['user'],
                condition=Q(status='PENDING'),
                name='unique_pending_package_change_per_user'
            )
        ]

    def __str__(self):
        return (
            f"{self.user.username}: "
            f"{self.old_package.name} -> {self.new_package.name}"
        )
