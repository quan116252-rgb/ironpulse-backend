
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from django.db.models import Count, Q
from django.db import transaction, IntegrityError
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from django.utils import timezone

from rest_framework.decorators import (
    api_view,
    permission_classes
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.authtoken.models import Token
from rest_framework.response import Response
from rest_framework import viewsets, status

from .models import (
    ContactMessage,
    MemberPackage,
    CheckInLog,
    GymPackage,
    Trainer,
    ClassRegistration,
    GymClass,
    PackageChangeRequest
)

from .serializers import (
    ContactMessageSerializer,
    GymPackageSerializer,
    TrainerSerializer,
    GymClassSerializer,
    PackageChangeRequestSerializer
)


# =====================================================
# HÀM HỖ TRỢ
# =====================================================

def _to_date(val):
    if not val:
        return None

    if isinstance(val, datetime):
        return val.date()

    if isinstance(val, date):
        return val

    if isinstance(val, str):
        try:
            return date.fromisoformat(val.strip()[:10])
        except ValueError:
            return None

    return None


def _is_admin(user):
    return user.is_authenticated and (
        user.is_superuser or user.is_staff
    )


def _member_to_dict(member):
    today = timezone.localdate()

    end_dt = _to_date(member.end_date)
    start_dt = _to_date(member.start_date)

    is_active = (
        start_dt is not None
        and end_dt is not None
        and start_dt <= today < end_dt
    )

    return {
        "id": f"M00{member.id}",
        "realId": member.id,
        "fullName": member.full_name or "Chưa cập nhật",
        "email": member.email or "",
        "phone": member.phone or "Chưa cập nhật",
        "packageName": member.package_name or "Gói Chuẩn",
        "startDate": start_dt.isoformat() if start_dt else today.isoformat(),
        "endDate": end_dt.isoformat() if end_dt else today.isoformat(),
        "status": "Active" if is_active else "Expired"
    }


# =====================================================
# CẬP NHẬT THÔNG TIN HỘI VIÊN
# =====================================================

@api_view(['PUT', 'PATCH'])
@permission_classes([IsAuthenticated])
def update_member_profile(request):

    data = request.data
    password = data.get('password')
    user_obj = request.user

    if not password:
        return Response(
            {"error": "Vui lòng nhập mật khẩu tài khoản để xác nhận thay đổi!"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if not user_obj.check_password(password):
        return Response(
            {"error": "Mật khẩu xác nhận không chính xác!"},
            status=status.HTTP_400_BAD_REQUEST
        )

    member = MemberPackage.objects.filter(user=user_obj).first()

    if not member and user_obj.email:
        member = MemberPackage.objects.filter(
            email__iexact=user_obj.email,
            user__isnull=True
        ).first()

        if member:
            member.user = user_obj

    if not member:
        return Response(
            {"error": "Không tìm thấy thông tin hội viên trong CSDL!"},
            status=status.HTTP_404_NOT_FOUND
        )

    new_full_name = data.get('fullName')
    new_phone = data.get('phone')
    new_email = data.get('email')

    if new_email:
        new_email = new_email.strip().lower()

    if new_email and new_email != user_obj.email:
        if User.objects.filter(
            email__iexact=new_email
        ).exclude(id=user_obj.id).exists():
            return Response(
                {"error": "Email này đã được sử dụng bởi tài khoản khác!"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if User.objects.filter(
            username__iexact=new_email
        ).exclude(id=user_obj.id).exists():
            return Response(
                {"error": "Tên đăng nhập này đã tồn tại!"},
                status=status.HTTP_400_BAD_REQUEST
            )

    try:
        if new_full_name:
            member.full_name = new_full_name.strip()
            user_obj.first_name = new_full_name.strip()

        if new_phone:
            member.phone = new_phone.strip()

        if new_email:
            member.email = new_email
            user_obj.email = new_email
            user_obj.username = new_email

        member.user = user_obj

        member.save()
        user_obj.save()

        return Response({
            "message": "Cập nhật thông tin thành công!",
            "data": {
                "realId": member.id,
                "fullName": member.full_name,
                "phone": member.phone,
                "email": member.email
            }
        }, status=status.HTTP_200_OK)

    except Exception as e:
        return Response(
            {"error": f"Lỗi lưu Database: {str(e)}"},
            status=status.HTTP_400_BAD_REQUEST
        )


# =====================================================
# QUẢN LÝ LỚP HỌC
# =====================================================

class GymClassViewSet(viewsets.ModelViewSet):
    queryset = GymClass.objects.all().order_by('-id')
    serializer_class = GymClassSerializer


# =====================================================
# ĐĂNG KÝ LỚP TẬP
# =====================================================

@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def class_registrations_api(request):

    if request.method == 'GET':

        if _is_admin(request.user):
            regs = ClassRegistration.objects.all().order_by('-created_at')
        else:
            regs = ClassRegistration.objects.filter(
                user=request.user
            ).order_by('-created_at')

        data = [{
            'id': r.id,
            'memberName': r.member_name,
            'phone': r.phone,
            'className': r.class_name,
            'trainer': r.trainer,
            'schedule': r.schedule,
            'status': r.status,
            'createdAt': r.created_at.strftime('%Y-%m-%d %H:%M')
        } for r in regs]

        return Response(data)

    elif request.method == 'POST':

        data = request.data

        member = MemberPackage.objects.filter(
            user=request.user
        ).first()

        if not member:
            return Response(
                {"error": "Bạn cần đăng ký thông tin hội viên trước khi đặt lớp!"},
                status=status.HTTP_400_BAD_REQUEST
            )

        class_name = data.get('className')

        if not class_name:
            return Response(
                {"error": "Vui lòng chọn lớp học!"},
                status=status.HTTP_400_BAD_REQUEST
            )

        reg = ClassRegistration.objects.create(
            user=request.user,
            member_name=member.full_name,
            phone=member.phone,
            class_name=class_name,
            trainer=data.get('trainer', ''),
            schedule=data.get('schedule', ''),
            status='PENDING'
        )

        return Response({
            'message': 'Đã gửi yêu cầu đăng ký!',
            'id': reg.id
        }, status=status.HTTP_201_CREATED)


# =====================================================
# ADMIN DUYỆT ĐĂNG KÝ LỚP
# =====================================================

@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def update_registration_status(request, pk):

    if not _is_admin(request.user):
        return Response(
            {"error": "Bạn không có quyền thực hiện thao tác này!"},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        reg = ClassRegistration.objects.get(pk=pk)

        new_status = request.data.get('status')

        if new_status not in ['APPROVED', 'REJECTED', 'PENDING']:
            return Response(
                {"error": "Trạng thái không hợp lệ!"},
                status=status.HTTP_400_BAD_REQUEST
            )

        reg.status = new_status
        reg.save()

        return Response({
            'message': f'Đã cập nhật trạng thái thành {new_status}'
        })

    except ClassRegistration.DoesNotExist:
        return Response(
            {'error': 'Không tìm thấy yêu cầu!'},
            status=status.HTTP_404_NOT_FOUND
        )


# =====================================================
# QUẢN LÝ GÓI TẬP
# =====================================================

class GymPackageViewSet(viewsets.ModelViewSet):
    queryset = GymPackage.objects.all()
    serializer_class = GymPackageSerializer


# =====================================================
# QUẢN LÝ HUẤN LUYỆN VIÊN
# =====================================================

class TrainerViewSet(viewsets.ModelViewSet):
    queryset = Trainer.objects.all().order_by('-created_at')
    serializer_class = TrainerSerializer


# =====================================================
# THỐNG KÊ HỘI VIÊN SẮP HẾT HẠN
# =====================================================

@api_view(['GET'])
def expiring_soon_statistics(request):

    try:
        today = timezone.localdate()
        seven_days_later = today + timedelta(days=7)

        count = MemberPackage.objects.filter(
            end_date__gte=today,
            end_date__lte=seven_days_later
        ).count()

        return Response({"expiring_count": count})

    except Exception:
        return Response({"expiring_count": 0})


# =====================================================
# THỐNG KÊ LƯỢT TẬP THEO TUẦN
# =====================================================

@api_view(['GET'])
def weekly_visits_statistics(request):

    try:
        today = timezone.localdate()
        start_of_week = today - timedelta(days=today.weekday())

        days_map = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]
        visits_data = []

        for i in range(7):
            current_day = start_of_week + timedelta(days=i)

            count = CheckInLog.objects.filter(
                check_in_time__date=current_day
            ).count()

            visits_data.append({
                "day": days_map[i],
                "visits": count
            })

        return Response(visits_data)

    except Exception:
        default_weekly = [
            {"day": "T2", "visits": 120},
            {"day": "T3", "visits": 98},
            {"day": "T4", "visits": 135},
            {"day": "T5", "visits": 110},
            {"day": "T6", "visits": 142},
            {"day": "T7", "visits": 160},
            {"day": "CN", "visits": 90}
        ]

        return Response(default_weekly)


# =====================================================
# CHECK-IN HỘI VIÊN
# =====================================================

@api_view(['POST'])
def check_in_member(request):

    try:
        phone = request.data.get('phone')
        full_name = request.data.get('full_name', 'Hội viên')

        CheckInLog.objects.create(
            member_name=full_name,
            phone=phone
        )

        return Response({
            "message": "Check-in thành công!",
            "member": full_name
        })

    except Exception as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_400_BAD_REQUEST
        )


# =====================================================
# THỐNG KÊ LƯỢT TẬP HÔM NAY
# =====================================================

@api_view(['GET'])
def today_visits_statistics(request):

    try:
        today = timezone.localdate()

        count = CheckInLog.objects.filter(
            check_in_time__date=today
        ).count()

        return Response({"today_visits": count})

    except Exception:
        return Response({"today_visits": 0})


# =====================================================
# THỐNG KÊ DOANH THU
# =====================================================

@api_view(['GET'])
def revenue_statistics(request):

    try:
        package_stats = MemberPackage.objects.values(
            'package_name'
        ).annotate(
            total_count=Count('id')
        )

        monthly_revenue_list = []
        total_revenue = 0

        for item in package_stats:
            pkg_name = item['package_name'] or ""
            count = item['total_count']

            unit_price = 1200000 if "VIP" in pkg_name else 500000

            revenue_by_pkg = count * unit_price
            total_revenue += revenue_by_pkg

            monthly_revenue_list.append({
                "packageName": pkg_name,
                "revenue": revenue_by_pkg,
                "total_count": count
            })

        return Response({
            "total_revenue": total_revenue,
            "monthly_revenue": monthly_revenue_list,
        })

    except Exception as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# =====================================================
# QUẢN LÝ HỘI VIÊN
# =====================================================

@api_view(['GET', 'POST', 'PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def manage_members(request, member_id=None):

    if request.method == 'GET':

        try:
            if _is_admin(request.user):
                members = MemberPackage.objects.all().order_by('-created_at')

            else:
                members = MemberPackage.objects.filter(
                    Q(user=request.user) |
                    Q(email__iexact=request.user.email, user__isnull=True)
                ).order_by('-created_at')

                old_member = members.first()

                if old_member and old_member.user_id is None:
                    old_member.user = request.user
                    old_member.save(update_fields=['user'])

                    members = MemberPackage.objects.filter(
                        user=request.user
                    ).order_by('-created_at')

            data = [
                _member_to_dict(member)
                for member in members
            ]

            return Response(data, status=status.HTTP_200_OK)

        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    if not _is_admin(request.user):
        return Response(
            {"error": "Bạn không có quyền quản lý hội viên!"},
            status=status.HTTP_403_FORBIDDEN
        )

    elif request.method == 'POST':

        data = request.data

        try:
            start_dt = _to_date(data.get('startDate'))
            end_dt = _to_date(data.get('endDate'))

            if not start_dt or not end_dt:
                return Response(
                    {"error": "Ngày bắt đầu hoặc ngày kết thúc không hợp lệ!"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if end_dt <= start_dt:
                return Response(
                    {"error": "Ngày kết thúc phải sau ngày bắt đầu!"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            member = MemberPackage.objects.create(
                full_name=data.get('fullName'),
                email=data.get('email'),
                phone=data.get('phone'),
                package_name=data.get('packageName', 'Gói Chuẩn'),
                start_date=start_dt,
                end_date=end_dt
            )

            return Response({
                "message": "Thêm hội viên thành công!",
                "id": member.id
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    elif request.method in ['PUT', 'PATCH']:

        if not member_id:
            return Response(
                {"error": "Thiếu ID hội viên!"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            member = MemberPackage.objects.get(id=member_id)
            data = request.data

            if 'fullName' in data and data.get('fullName') is not None:
                member.full_name = data.get('fullName')

            if 'email' in data and data.get('email') is not None:
                member.email = data.get('email')

            if 'phone' in data and data.get('phone') is not None:
                member.phone = data.get('phone')

            if 'packageName' in data and data.get('packageName') is not None:
                member.package_name = data.get('packageName')

            if 'startDate' in data and data.get('startDate'):
                parsed_start = _to_date(data.get('startDate'))

                if parsed_start is None:
                    return Response(
                        {"error": "Định dạng ngày bắt đầu không hợp lệ (YYYY-MM-DD)!"},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                member.start_date = parsed_start

            if 'endDate' in data and data.get('endDate'):
                parsed_end = _to_date(data.get('endDate'))

                if parsed_end is None:
                    return Response(
                        {"error": "Định dạng ngày kết thúc không hợp lệ (YYYY-MM-DD)!"},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                member.end_date = parsed_end

            if (
                member.start_date
                and member.end_date
                and _to_date(member.end_date) <= _to_date(member.start_date)
            ):
                return Response(
                    {"error": "Ngày kết thúc phải sau ngày bắt đầu!"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            member.save()
            member.refresh_from_db()

            return Response({
                "message": "Cập nhật hội viên thành công!",
                "data": _member_to_dict(member)
            }, status=status.HTTP_200_OK)

        except MemberPackage.DoesNotExist:
            return Response(
                {"error": "Không tìm thấy hội viên!"},
                status=status.HTTP_404_NOT_FOUND
            )

        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    elif request.method == 'DELETE':

        if not member_id:
            return Response(
                {"error": "Thiếu ID hội viên!"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            member = MemberPackage.objects.get(id=member_id)
            member.delete()

            return Response({
                "message": "Xóa hội viên thành công!"
            }, status=status.HTTP_200_OK)

        except MemberPackage.DoesNotExist:
            return Response(
                {"error": "Không tìm thấy hội viên!"},
                status=status.HTTP_404_NOT_FOUND
            )


# =====================================================
# ĐĂNG KÝ TÀI KHOẢN
# =====================================================

@api_view(['POST'])
def register_user(request):

    username = (
        request.data.get('username')
        or request.data.get('email')
        or ''
    ).strip().lower()

    email = (
        request.data.get('email')
        or username
    ).strip().lower()

    password = request.data.get('password')
    full_name = (request.data.get('fullName') or '').strip()

    if not username or not email or not password:
        return Response(
            {"error": "Vui lòng nhập đầy đủ thông tin!"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if User.objects.filter(username__iexact=username).exists():
        return Response(
            {"error": "Tên đăng nhập này đã tồn tại!"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if User.objects.filter(email__iexact=email).exists():
        return Response(
            {"error": "Email này đã được sử dụng!"},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=full_name
        )

        token, created = Token.objects.get_or_create(user=user)

        return Response({
            "message": "Đăng ký thành công!",
            "token": token.key,
            "user": {
                "username": user.username,
                "email": user.email,
                "fullName": user.first_name,
                "role": "Member"
            }
        }, status=status.HTTP_201_CREATED)

    except Exception as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_400_BAD_REQUEST
        )


# =====================================================
# ĐĂNG NHẬP
# =====================================================

@api_view(['POST'])
def login_user(request):

    login_input = (
        request.data.get('username')
        or request.data.get('email')
        or ''
    ).strip().lower()

    password = request.data.get('password')

    if not login_input or not password:
        return Response(
            {"error": "Vui lòng nhập đầy đủ email và mật khẩu!"},
            status=status.HTTP_400_BAD_REQUEST
        )

    user_obj = (
        User.objects.filter(username__iexact=login_input).first()
        or User.objects.filter(email__iexact=login_input).first()
    )

    if not user_obj:
        return Response(
            {"error": "Sai tên đăng nhập/email hoặc mật khẩu!"},
            status=status.HTTP_400_BAD_REQUEST
        )

    user = authenticate(
        request,
        username=user_obj.username,
        password=password
    )

    if user is None:
        return Response(
            {"error": "Sai tên đăng nhập/email hoặc mật khẩu!"},
            status=status.HTTP_400_BAD_REQUEST
        )

    token, created = Token.objects.get_or_create(user=user)

    role = "Admin" if _is_admin(user) else "Member"

    member = MemberPackage.objects.filter(
        user=user
    ).first()

    if not member and user.email:
        member = MemberPackage.objects.filter(
            email__iexact=user.email,
            user__isnull=True
        ).first()

        if member:
            member.user = user
            member.save(update_fields=['user'])

    return Response({
        "message": "Đăng nhập thành công!",
        "token": token.key,
        "username": user.username,
        "email": user.email,
        "fullName": f"{user.first_name} {user.last_name}".strip(),
        "phone": member.phone if member else "",
        "role": role
    }, status=status.HTTP_200_OK)


# =====================================================
# QUẢN LÝ TIN NHẮN LIÊN HỆ
# =====================================================

class ContactMessageViewSet(viewsets.ModelViewSet):
    queryset = ContactMessage.objects.all().order_by('-created_at')
    serializer_class = ContactMessageSerializer


# =====================================================
# ĐĂNG KÝ GÓI TẬP THÔNG THƯỜNG
# =====================================================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def register_package_api(request):

    data = request.data
    user = request.user

    phone = data.get('phone')
    pkg_name = data.get('packageName')

    try:
        duration_months = int(data.get('durationMonths', 1))
    except (TypeError, ValueError):
        return Response(
            {"error": "Thời hạn gói tập không hợp lệ!"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if duration_months < 1:
        return Response(
            {"error": "Thời hạn gói tập phải lớn hơn 0!"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if not phone:
        return Response(
            {"error": "Vui lòng nhập số điện thoại!"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if not pkg_name:
        return Response(
            {"error": "Vui lòng chọn gói tập!"},
            status=status.HTTP_400_BAD_REQUEST
        )

    existing_package = MemberPackage.objects.filter(
        user=user
    ).first()

    if not existing_package and user.email:
        existing_package = MemberPackage.objects.filter(
            email__iexact=user.email,
            user__isnull=True
        ).first()

        if existing_package:
            existing_package.user = user

    today = timezone.localdate()

    if existing_package:
        existing_end = _to_date(existing_package.end_date)

        # Chỉ coi là còn hạn nếu hôm nay nhỏ hơn ngày hết hạn
        if existing_end and existing_end > today:
            return Response(
                {
                    "error": (
                        f"Bạn đang sử dụng gói "
                        f"'{existing_package.package_name}' đến hết ngày "
                        f"{existing_end.isoformat()}. "
                        f"Không thể đăng ký gói mới!"
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        existing_package.full_name = data.get(
            'fullName',
            existing_package.full_name
        )
        existing_package.email = user.email
        existing_package.phone = phone
        existing_package.package_name = pkg_name
        existing_package.start_date = today
        existing_package.end_date = today + timedelta(
            days=duration_months * 30
        )
        existing_package.user = user

        existing_package.save()

        return Response({
            "message": "Gia hạn/đăng ký gói thành công!",
            "id": existing_package.id
        }, status=status.HTTP_200_OK)

    try:
        new_package = MemberPackage.objects.create(
            user=user,
            full_name=data.get('fullName') or user.first_name or 'Hội viên',
            email=user.email,
            phone=phone,
            package_name=pkg_name,
            start_date=today,
            end_date=today + timedelta(days=duration_months * 30)
        )

        return Response({
            "message": "Đăng ký gói thành công!",
            "id": new_package.id
        }, status=status.HTTP_201_CREATED)

    except Exception as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_400_BAD_REQUEST
        )


# =====================================================
# CHUYỂN ĐỔI GÓI TẬP - HỘI VIÊN GỬI YÊU CẦU / XEM LỊCH SỬ
# =====================================================

@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def package_change_requests_api(request):

    user = request.user

    # GET: Hội viên xem yêu cầu của mình, admin xem tất cả
    if request.method == 'GET':

        if _is_admin(user):
            requests = PackageChangeRequest.objects.all().order_by('-created_at')
        else:
            requests = PackageChangeRequest.objects.filter(
                user=user
            ).order_by('-created_at')

        serializer = PackageChangeRequestSerializer(
            requests,
            many=True
        )

        return Response(serializer.data)

    # POST: Gửi yêu cầu chuyển đổi
    data = request.data

    reason = (data.get('reason') or '').strip()
    new_package_id = data.get('new_package')

    if not reason:
        return Response(
            {"error": "Vui lòng nhập lý do muốn chuyển đổi gói tập!"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if len(reason) < 5:
        return Response(
            {"error": "Lý do chuyển đổi phải có ít nhất 5 ký tự!"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if not new_package_id:
        return Response(
            {"error": "Vui lòng chọn gói tập muốn chuyển đổi!"},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        with transaction.atomic():

            member = MemberPackage.objects.select_for_update().filter(
                user=user
            ).first()

            if not member and user.email:
                member = MemberPackage.objects.select_for_update().filter(
                    email__iexact=user.email,
                    user__isnull=True
                ).first()

                if member:
                    member.user = user
                    member.save(update_fields=['user'])

            if not member:
                return Response(
                    {"error": "Không tìm thấy thông tin hội viên!"},
                    status=status.HTTP_404_NOT_FOUND
                )

            today = timezone.localdate()

            start_date = _to_date(member.start_date)
            end_date = _to_date(member.end_date)

            if not start_date or not end_date:
                return Response(
                    {"error": "Thông tin thời hạn gói tập không hợp lệ!"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if not (start_date <= today < end_date):
                return Response(
                    {
                        "error": (
                            "Gói tập hiện tại không còn thời hạn "
                            "sử dụng để chuyển đổi!"
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            old_package = GymPackage.objects.filter(
                name__iexact=member.package_name
            ).first()

            if not old_package:
                return Response(
                    {
                        "error": (
                            "Không tìm thấy thông tin giá của gói hiện tại. "
                            "Vui lòng liên hệ quản trị viên!"
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            try:
                new_package = GymPackage.objects.get(pk=new_package_id)
            except (
                GymPackage.DoesNotExist,
                ValueError,
                TypeError
            ):
                return Response(
                    {"error": "Gói tập muốn chuyển đổi không tồn tại!"},
                    status=status.HTTP_404_NOT_FOUND
                )

            if old_package.pk == new_package.pk:
                return Response(
                    {"error": "Bạn đang sử dụng gói này rồi!"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Kiểm tra đã có yêu cầu chờ duyệt chưa
            pending_exists = PackageChangeRequest.objects.filter(
                user=user,
                status='PENDING'
            ).exists()

            if pending_exists:
                return Response(
                    {
                        "error": (
                            "Bạn đang có một yêu cầu chuyển đổi gói "
                            "chờ duyệt. Vui lòng chờ kết quả!"
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Tính số ngày sử dụng
            # Ngày kết thúc không được tính là ngày còn hạn
            total_days = (end_date - start_date).days
            remaining_days = (end_date - today).days

            if total_days <= 0 or remaining_days <= 0:
                return Response(
                    {"error": "Thời hạn gói tập không hợp lệ!"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            used_days = total_days - remaining_days

            old_price = Decimal(str(old_package.price))
            new_price = Decimal(str(new_package.price))

            # Công thức A:
            # Giá trị còn lại = Giá gói cũ / Tổng ngày * Ngày còn lại
            remaining_value = (
                old_price * Decimal(remaining_days) / Decimal(total_days)
            ).quantize(
                Decimal('0.01'),
                rounding=ROUND_HALF_UP
            )

            # Dương: cần thanh toán thêm
            # Bằng 0: không cần thanh toán
            # Âm: dự kiến hoàn tiền
            amount_difference = (
                new_price - remaining_value
            ).quantize(
                Decimal('0.01'),
                rounding=ROUND_HALF_UP
            )

            bank_name = (data.get('bank_name') or '').strip()
            bank_account_name = (
                data.get('bank_account_name') or ''
            ).strip()
            bank_account_number = (
                data.get('bank_account_number') or ''
            ).strip()

            # Nếu dự kiến hoàn tiền thì cần thông tin ngân hàng
            if amount_difference < 0:
                if (
                    not bank_name
                    or not bank_account_name
                    or not bank_account_number
                ):
                    return Response(
                        {
                            "error": (
                                "Vui lòng nhập đầy đủ ngân hàng, "
                                "tên chủ tài khoản và số tài khoản "
                                "để nhận tiền hoàn lại!"
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST
                    )

            change_request = PackageChangeRequest.objects.create(
                user=user,
                member_package=member,
                old_package=old_package,
                new_package=new_package,
                old_package_price=old_price,
                new_package_price=new_price,
                total_days=total_days,
                used_days=used_days,
                remaining_days=remaining_days,
                remaining_value=remaining_value,
                amount_difference=amount_difference,
                reason=reason,
                bank_name=bank_name,
                bank_account_name=bank_account_name,
                bank_account_number=bank_account_number,
                status='PENDING'
            )

            serializer = PackageChangeRequestSerializer(change_request)

            return Response(
                {
                    "message": (
                        "Đã gửi yêu cầu chuyển đổi gói tập. "
                        "Vui lòng chờ quản trị viên phê duyệt!"
                    ),
                    "data": serializer.data
                },
                status=status.HTTP_201_CREATED
            )

    except IntegrityError:
        # Bảo vệ trường hợp hai yêu cầu được gửi gần như đồng thời.
        # Cần có UniqueConstraint trong models.py để đảm bảo ở DB.
        return Response(
            {
                "error": (
                    "Bạn đang có một yêu cầu chuyển đổi gói "
                    "chờ duyệt. Vui lòng chờ kết quả!"
                )
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    except Exception as e:
        return Response(
            {"error": f"Lỗi gửi yêu cầu chuyển đổi: {str(e)}"},
            status=status.HTTP_400_BAD_REQUEST
        )


# =====================================================
# CHUYỂN ĐỔI GÓI TẬP - ADMIN DUYỆT / TỪ CHỐI
# =====================================================

@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def review_package_change_request(request, pk):

    if not _is_admin(request.user):
        return Response(
            {"error": "Bạn không có quyền thực hiện thao tác này!"},
            status=status.HTTP_403_FORBIDDEN
        )

    new_status = request.data.get('status')
    admin_note = (request.data.get('admin_note') or '').strip()

    if new_status not in ['APPROVED', 'REJECTED']:
        return Response(
            {"error": "Trạng thái duyệt không hợp lệ!"},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        with transaction.atomic():

            # Khóa yêu cầu trong lúc xử lý.
            change_request = (
                PackageChangeRequest.objects
                .select_for_update()
                .get(pk=pk)
            )

            if change_request.status != 'PENDING':
                return Response(
                    {"error": "Yêu cầu này đã được xử lý trước đó!"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Khóa hồ sơ hội viên trong lúc xử lý.
            member = (
                MemberPackage.objects
                .select_for_update()
                .get(pk=change_request.member_package_id)
            )

            today = timezone.localdate()
            reviewed_at = timezone.now()

            # Đảm bảo yêu cầu vẫn thuộc đúng hội viên
            if member.user_id != change_request.user_id:
                return Response(
                    {
                        "error": (
                            "Tài khoản hội viên không còn khớp "
                            "với yêu cầu chuyển đổi!"
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            if new_status == 'APPROVED':

                # Kiểm tra gói hiện tại vẫn là gói cũ
                current_package_name = (
                    member.package_name or ''
                ).strip().casefold()

                requested_old_package_name = (
                    change_request.old_package.name or ''
                ).strip().casefold()

                if current_package_name != requested_old_package_name:
                    return Response(
                        {
                            "error": (
                                "Gói hiện tại của hội viên đã thay đổi. "
                                "Không thể duyệt yêu cầu này!"
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Kiểm tra thời hạn gói cũ tại thời điểm duyệt
                current_start = _to_date(member.start_date)
                current_end = _to_date(member.end_date)

                if (
                    not current_start
                    or not current_end
                    or not (current_start <= today < current_end)
                ):
                    return Response(
                        {
                            "error": (
                                "Gói hiện tại đã hết hạn hoặc chưa đến "
                                "ngày sử dụng. Không thể duyệt yêu cầu!"
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST
                    )

                # Kiểm tra thời hạn gói mới
                duration_months = (
                    change_request.new_package.duration_months
                )

                if not duration_months or duration_months < 1:
                    return Response(
                        {"error": "Thời hạn gói mới không hợp lệ!"},
                        status=status.HTTP_400_BAD_REQUEST
                    )

            # Chỉ cập nhật nếu yêu cầu vẫn đang PENDING.
            # Điều kiện này ngăn xử lý lại yêu cầu đã được admin khác duyệt.
            updated_count = (
                PackageChangeRequest.objects
                .filter(
                    pk=pk,
                    status='PENDING'
                )
                .update(
                    status=new_status,
                    admin_note=admin_note,
                    reviewed_by=request.user,
                    reviewed_at=reviewed_at
                )
            )

            if updated_count != 1:
                return Response(
                    {
                        "error": (
                            "Yêu cầu đã được quản trị viên khác "
                            "xử lý. Vui lòng tải lại dữ liệu!"
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Chỉ thay đổi gói hội viên khi admin duyệt
            if new_status == 'APPROVED':

                member.package_name = change_request.new_package.name

                # Gói mới bắt đầu từ ngày admin duyệt
                member.start_date = today

                # Quy ước 1 tháng = 30 ngày
                member.end_date = today + timedelta(
                    days=duration_months * 30
                )

                member.save(
                    update_fields=[
                        'package_name',
                        'start_date',
                        'end_date'
                    ]
                )

            # Lấy lại dữ liệu mới nhất
            change_request.refresh_from_db()
            member.refresh_from_db()

            serializer = PackageChangeRequestSerializer(
                change_request
            )

            message = (
                "Đã duyệt yêu cầu chuyển đổi gói thành công!"
                if new_status == 'APPROVED'
                else "Đã từ chối yêu cầu chuyển đổi gói!"
            )

            return Response(
                {
                    "message": message,
                    "data": serializer.data,
                    "member": (
                        _member_to_dict(member)
                        if new_status == 'APPROVED'
                        else None
                    )
                },
                status=status.HTTP_200_OK
            )

    except PackageChangeRequest.DoesNotExist:
        return Response(
            {"error": "Không tìm thấy yêu cầu chuyển đổi!"},
            status=status.HTTP_404_NOT_FOUND
        )

    except MemberPackage.DoesNotExist:
        return Response(
            {"error": "Không tìm thấy hồ sơ hội viên!"},
            status=status.HTTP_404_NOT_FOUND
        )

    except Exception as e:
        return Response(
            {"error": f"Lỗi xử lý yêu cầu: {str(e)}"},
            status=status.HTTP_400_BAD_REQUEST
        )


# =====================================================
# TRẠNG THÁI CHECK-IN
# =====================================================

@api_view(['GET'])
def check_in_status_api(request):

    phone = request.GET.get('phone', '')

    return Response({
        "phone": phone,
        "hasCheckedIn": False,
        "message": "Chưa check-in hôm nay"
    }, status=status.HTTP_200_OK)
