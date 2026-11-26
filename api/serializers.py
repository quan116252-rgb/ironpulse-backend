
from rest_framework import serializers

from .models import (
    ContactMessage,
    Trainer,
    GymPackage,
    GymClass,
    PackageChangeRequest,
)


# ==================================================
# LỚP HỌC
# ==================================================

class GymClassSerializer(serializers.ModelSerializer):

    class Meta:
        model = GymClass
        fields = '__all__'


# ==================================================
# GÓI TẬP
# ==================================================

class GymPackageSerializer(serializers.ModelSerializer):

    class Meta:
        model = GymPackage
        fields = '__all__'


# ==================================================
# HUẤN LUYỆN VIÊN
# ==================================================

class TrainerSerializer(serializers.ModelSerializer):

    class Meta:
        model = Trainer
        fields = '__all__'


# ==================================================
# TIN NHẮN LIÊN HỆ
# ==================================================

class ContactMessageSerializer(serializers.ModelSerializer):

    class Meta:
        model = ContactMessage

        fields = [
            'id',
            'full_name',
            'email',
            'message',
            'created_at'
        ]

        read_only_fields = [
            'id',
            'created_at'
        ]


# ==================================================
# YÊU CẦU CHUYỂN ĐỔI GÓI TẬP
# ==================================================

class PackageChangeRequestSerializer(serializers.ModelSerializer):

    # ----------------------------------------------
    # HIỂN THỊ TÊN GÓI CŨ
    # ----------------------------------------------

    old_package_name = serializers.CharField(
        source='old_package.name',
        read_only=True
    )

    # ----------------------------------------------
    # HIỂN THỊ TÊN GÓI MỚI
    # ----------------------------------------------

    new_package_name = serializers.CharField(
        source='new_package.name',
        read_only=True
    )

    # ----------------------------------------------
    # HIỂN THỊ TÊN HỘI VIÊN
    # ----------------------------------------------

    member_name = serializers.CharField(
        source='member_package.full_name',
        read_only=True
    )

    member_email = serializers.EmailField(
        source='member_package.email',
        read_only=True
    )

    member_phone = serializers.CharField(
        source='member_package.phone',
        read_only=True
    )

    # ----------------------------------------------
    # HIỂN THỊ NGƯỜI DUYỆT
    # ----------------------------------------------

    reviewed_by_name = serializers.SerializerMethodField()

    # ----------------------------------------------
    # HỘI VIÊN CHỈ ĐƯỢC CHỌN GÓI MỚI
    # ----------------------------------------------

    new_package = serializers.PrimaryKeyRelatedField(
        queryset=GymPackage.objects.all()
    )

    class Meta:

        model = PackageChangeRequest

        fields = [
            'id',

            # Hội viên
            'user',
            'member_package',
            'member_name',
            'member_email',
            'member_phone',

            # Gói cũ
            'old_package',
            'old_package_name',
            'old_package_price',

            # Gói mới
            'new_package',
            'new_package_name',
            'new_package_price',

            # Thời gian
            'total_days',
            'used_days',
            'remaining_days',

            # Giá trị còn lại và tiền chênh lệch
            'remaining_value',
            'amount_difference',

            # Lý do
            'reason',

            # Ngân hàng
            'bank_name',
            'bank_account_name',
            'bank_account_number',

            # Trạng thái
            'status',

            # Quản trị viên
            'admin_note',
            'reviewed_by',
            'reviewed_by_name',

            # Thời gian xử lý
            'created_at',
            'reviewed_at',
        ]

        read_only_fields = [
            'id',

            'user',
            'member_package',

            'old_package',
            'old_package_price',

            'new_package_price',

            'total_days',
            'used_days',
            'remaining_days',

            'remaining_value',
            'amount_difference',

            'status',

            'admin_note',
            'reviewed_by',

            'created_at',
            'reviewed_at',
        ]

    # ----------------------------------------------
    # LẤY TÊN QUẢN TRỊ VIÊN ĐÃ DUYỆT
    # ----------------------------------------------

    def get_reviewed_by_name(self, obj):

        if not obj.reviewed_by:
            return None

        full_name = (
            f"{obj.reviewed_by.first_name} "
            f"{obj.reviewed_by.last_name}"
        ).strip()

        return full_name or obj.reviewed_by.username

    # ----------------------------------------------
    # KIỂM TRA LÝ DO CHUYỂN ĐỔI
    # ----------------------------------------------

    def validate_reason(self, value):

        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Vui lòng nhập lý do muốn chuyển đổi gói tập."
            )

        if len(value) < 5:
            raise serializers.ValidationError(
                "Lý do chuyển đổi phải có ít nhất 5 ký tự."
            )

        return value

    # ----------------------------------------------
    # KIỂM TRA THÔNG TIN NGÂN HÀNG
    # ----------------------------------------------

    def validate_bank_name(self, value):

        if value:
            value = value.strip()

        return value

    def validate_bank_account_name(self, value):

        if value:
            value = value.strip()

        return value

    def validate_bank_account_number(self, value):

        if value:
            value = value.strip()

        return value
