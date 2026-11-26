
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    ContactMessageViewSet,
    GymPackageViewSet,
    TrainerViewSet,
    GymClassViewSet,

    register_user,
    login_user,

    revenue_statistics,
    check_in_member,
    today_visits_statistics,
    weekly_visits_statistics,
    expiring_soon_statistics,

    register_package_api,
    check_in_status_api,
    update_member_profile,

    manage_members,
    class_registrations_api,
    update_registration_status,

    package_change_requests_api,
    review_package_change_request,
)


# =====================================================
# ROUTER
# =====================================================

router = DefaultRouter()

router.register(
    r'contacts',
    ContactMessageViewSet
)

router.register(
    r'trainers',
    TrainerViewSet
)

router.register(
    r'packages',
    GymPackageViewSet
)

router.register(
    r'classes',
    GymClassViewSet
)


# =====================================================
# URL PATTERNS
# =====================================================

urlpatterns = [

    # -------------------------------------------------
    # ROUTER API
    # -------------------------------------------------

    path('', include(router.urls)),

    # -------------------------------------------------
    # TÀI KHOẢN
    # -------------------------------------------------

    path(
        'register/',
        register_user,
        name='register'
    ),

    path(
        'login/',
        login_user,
        name='login'
    ),

    # -------------------------------------------------
    # QUẢN LÝ HỘI VIÊN
    # -------------------------------------------------

    path(
        'members/',
        manage_members,
        name='manage_members_list'
    ),

    path(
        'members/<int:member_id>/',
        manage_members,
        name='manage_member_detail'
    ),

    path(
        'members/update-profile/',
        update_member_profile,
        name='update_member_profile'
    ),

    path(
        'members/expiring-soon/',
        expiring_soon_statistics,
        name='expiring-soon'
    ),

    # -------------------------------------------------
    # DOANH THU
    # -------------------------------------------------

    path(
        'revenue/',
        revenue_statistics,
        name='revenue-statistics'
    ),

    # -------------------------------------------------
    # CHECK-IN
    # -------------------------------------------------

    path(
        'checkin/',
        check_in_member,
        name='check-in-member'
    ),

    path(
        'checkin/status/',
        check_in_status_api,
        name='check_in_status_api'
    ),

    # -------------------------------------------------
    # THỐNG KÊ LƯỢT TẬP
    # -------------------------------------------------

    path(
        'visits/today/',
        today_visits_statistics,
        name='today-visits'
    ),

    path(
        'visits/weekly/',
        weekly_visits_statistics,
        name='weekly-visits'
    ),

    # -------------------------------------------------
    # ĐĂNG KÝ GÓI TẬP THÔNG THƯỜNG
    # -------------------------------------------------

    path(
        'register-package/',
        register_package_api,
        name='register_package_api'
    ),

    # -------------------------------------------------
    # CHUYỂN ĐỔI GÓI TẬP
    # -------------------------------------------------

    # Hội viên gửi yêu cầu chuyển đổi (POST)
    # Hội viên xem lịch sử yêu cầu (GET)
    # Admin xem tất cả yêu cầu (GET)

    path(
        'package-change-requests/',
        package_change_requests_api,
        name='package_change_requests_api'
    ),

    # Admin duyệt hoặc từ chối yêu cầu chuyển đổi
    path(
        'package-change-requests/<int:pk>/review/',
        review_package_change_request,
        name='review_package_change_request'
    ),

    # -------------------------------------------------
    # ĐĂNG KÝ LỚP TẬP
    # -------------------------------------------------

    path(
        'class-registrations/',
        class_registrations_api,
        name='class_registrations_api'
    ),

    # Admin cập nhật trạng thái đăng ký lớp
    path(
        'class-registrations/<int:pk>/status/',
        update_registration_status,
        name='update_registration_status'
    ),

]
