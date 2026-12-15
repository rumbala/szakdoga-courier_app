from django.db import transaction
from django.shortcuts import render

# Create your views here.
from django.http import HttpResponse
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated

from database.service.courier_matching_service import CourierMatchingService

def index(request):
    return HttpResponse("Hello, world. You're at the polls index.")

# #for image handling
# from rest_framework import viewsets
# from .models import Image
# from .serializers import ImageSerializer
#  class ImageViewSet(viewsets.ModelViewSet):
#     queryset = Image.objects.all()
#     serializer_class = ImageSerializer
    
# init api_view 07.29
from rest_framework.decorators import api_view
from .serializers import AdminCourierStatusSerializer, CourierLogoutSerializer, CourierRegistrationSerializer, CourierStatusActionSerializer

#----------------------------------------
#------Courier registration--------------
#----------------------------------------
from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.contrib.auth.models import User
from .serializers import (
    CourierRegistrationSerializer,
    CourierLoginSerializer,
    CourierSelect2FASerializer,
    CourierLoginWith2FASerializer,
    CourierPositionSerializer,
)
from .service.auth_service import CourierAuthService, CourierRegistrationService
#----------------------------------------
#------Courier login--------------
#----------------------------------------
from .service.permission_service import HasValidPreAuthToken 
class CourierRegistrationView(APIView):
    
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = CourierRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = CourierRegistrationService.register_courier(
            serializer.validated_data
        )
        return Response(
            {
                "message": "Sikeres futárregisztráció.",
                "courier_id": result.id
            },
            status=status.HTTP_201_CREATED
        )

class CourierLoginView(APIView):
    authentication_classes = [] 
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = CourierLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = CourierAuthService.login_start(
            username=serializer.validated_data["username"],
            password=serializer.validated_data["password"],
        )
        # Tesztelés végett
        courier = Courier.objects.filter(
            user__username=serializer.validated_data["username"]
        ).first()

        if courier:
            TaskAssignmentService.close_courier_active_tasks(courier)
        return Response(result, status=status.HTTP_200_OK)
#--------------------
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
class CourierLogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = CourierLogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            CourierAuthService.logout(
                user=request.user,
                refresh_token=serializer.validated_data["refresh"]
            )

            return Response(
                {"detail": "Sikeres kijelentkezés."},
                status=status.HTTP_200_OK
            )

        except TokenError:
            return Response(
                {"detail": "Invalid or expired refresh token."},
                status=status.HTTP_401_UNAUTHORIZED
            )


class CourierSelect2FAView(APIView):
    authentication_classes = [] 
    permission_classes = [HasValidPreAuthToken]

    def post(self, request):
        serializer = CourierSelect2FASerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        otp=CourierAuthService.send_and_cache_otp(
            pre_auth_token=request.pre_auth_token,
            two_fa_type=serializer.validated_data["two_fa_type"],
        )
        return Response({"status": "OTP elküldve.", "otp": otp}, status=status.HTTP_200_OK)


class CourierLoginWith2FAView(APIView):
    authentication_classes = [] 
    permission_classes = [HasValidPreAuthToken]

    def post(self, request):
        serializer = CourierLoginWith2FASerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        tokens = CourierAuthService.verify_otp_and_generate_jwt(
            pre_auth_token=request.pre_auth_token,
            user_code=serializer.validated_data["otp_code"],
        )
        return Response(tokens, status=status.HTTP_200_OK)
#----------------------------------------
#-------------Courier position--------------
#----------------------------------------
from django.shortcuts import get_object_or_404
from .service.courier_service import CourierPositionService, CourierStatusService, CourierPushService
from .service.task_service import TaskAssignmentService, TaskService
from .models import Courier, CourierStatus, Task, TaskAssignment

class CourierPositionView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request, courier_id): 
        courier = get_object_or_404(Courier, pk=courier_id)

        if request.user.is_staff:
            position = CourierPositionService.get_live_position_for_admin(courier)
        else:
            customer = getattr(request.user, "customer", None)
            if not customer:
                return Response({"detail": "Csak vásárló vagy admin kérdezheti le a pozíciót."}, status=403)
            position = CourierPositionService.get_live_position_for_customer(
                    customer=customer, courier=courier
                )

        if not position:
            return Response(None, status=status.HTTP_200_OK)

        return Response(
            CourierPositionSerializer(position).data,
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        courier = getattr(request.user, "courier", None)
        if not courier:
            return Response({"detail": "Csak futár küldhet pozíciót."}, status=status.HTTP_403_FORBIDDEN)

        serializer = CourierPositionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        coordinates = serializer.validated_data["location"]["coordinates"]

        longitude, latitude = coordinates
        CourierPositionService.update_live_position(
            courier=courier,
            longitude=longitude,
            latitude=latitude,
            timestamp=serializer.validated_data["recorded_at"]
        )
        return Response(status=status.HTTP_202_ACCEPTED)

from .service.courier_service import CourierDeliveryAreasService,CourierZonesService

class CourierDeliveryAreasView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        courier = getattr(request.user, "courier", None)
        if courier is None:
            return Response({"detail": "Csak futár kérheti le a szállítási zónát."}, status=status.HTTP_403_FORBIDDEN)

        data = CourierDeliveryAreasService.get_delivery_areas(courier)

        return Response(data, status=status.HTTP_200_OK)
    
class CourierZoneView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        courier = getattr(request.user, "courier", None)
        if courier is None:
            return Response({"detail": "Csak futár kérheti le a szállítási zóna térképét."}, status=status.HTTP_403_FORBIDDEN)

        data = CourierZonesService.get_zones(courier)

        return Response({"zones": data}, status=status.HTTP_200_OK)      
#----------------------------------------
#-------------Courier status-------------
#----------------------------------------
class CourierStatusView(APIView):
    permission_classes = [IsAuthenticated]
    #permission_classes = [IsAuthenticated]
    #authentication_classes = [] 
    #permission_classes = [HasValidPreAuthToken]

    def get(self, request):
        courier = getattr(request.user, "courier", None)
        if courier is None:
            return Response({"detail": "Csak futár kérdezheti le a saját státuszát."}, status=status.HTTP_403_FORBIDDEN)

        return Response({"status": courier.status}, status=status.HTTP_200_OK)
    
    def patch(self, request):
        courier = getattr(request.user, "courier", None)
        if courier is None:
            return Response({"detail": "Csak futár módosíthatja a saját státuszát."}, status=status.HTTP_403_FORBIDDEN)

        serializer = CourierStatusActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        action = serializer.validated_data["action"]

        if action == CourierStatus.AVAILABLE:
            courier = CourierStatusService.set_online(courier)
        elif action == CourierStatus.OFFLINE:
            courier = CourierStatusService.set_offline(courier)

        return Response({"status": courier.status}, status=status.HTTP_200_OK)

from rest_framework.permissions import IsAdminUser

class AdminCourierStatusView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request, courier_id):
        courier = get_object_or_404(Courier, pk=courier_id)
        return Response({"status": courier.status}, status=status.HTTP_200_OK)
    
    def post(self, request, courier_id):
        courier = get_object_or_404(Courier, pk=courier_id)

        serializer = AdminCourierStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        courier = CourierStatusService.admin_set_status(
            courier=courier,
            new_status=serializer.validated_data["status"],
            #admin_user=request.user, TODO audit log miatt
            reason=serializer.validated_data.get("reason"), # Opcionális, ezért get
        )
        return Response({"status": courier.status}, status=status.HTTP_200_OK)
#----------------------------------------
#-------------Courier profile-------------
#----------------------------------------
from .service.courier_service import CourierProfileService

class CourierProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        courier = getattr(request.user, "courier", None)
        if not courier:
            return Response({"detail": "Missing Courier object."}, status=status.HTTP_403_FORBIDDEN)

        profile = CourierProfileService.get_profile(courier)

        return Response(profile, status=status.HTTP_200_OK)

#----------------------------------------
#-------------Task related---------------
#----------------------------------------
class CourierPushSubscribeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        courier = getattr(request.user, "courier", None)
        if not courier:
            return Response({"detail": "Missing Courier object."}, status=status.HTTP_403_FORBIDDEN)
        
        subscription = request.data.get("subscription")
        keys = subscription.get("keys")

        if (
            not subscription.get("endpoint")
            or not isinstance(keys, dict)
            or not keys.get("p256dh")
            or not keys.get("auth")
        ):
            return Response(
                {"detail": "Invalid subscription structure."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        CourierPushService.save_subscription(courier, subscription)

        return Response(
            {"detail": "Push subscription saved."},
            status=status.HTTP_200_OK
        )

class CourierTaskOfferedView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        courier = getattr(request.user, "courier", None)
        if not courier:
            return Response({"detail": "Missing Courier object."}, status=status.HTTP_403_FORBIDDEN)
        
        offered = TaskAssignmentService.get_offered_task(courier)

        if not offered:
            return Response(
                {"detail": "No offered task."},
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(offered, status=status.HTTP_200_OK)

class CourierTaskAcceptView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, assignment_id):
        courier = getattr(request.user, "courier", None)

        if not courier:
            return Response(
                {"detail": "Missing Courier object."},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            with transaction.atomic():

                assignment = (
                    TaskAssignment.objects
                    .select_for_update()
                    .filter(
                        pk=assignment_id,
                        courier=courier,
                        is_active=True,
                        status=TaskAssignment.Status.OFFERED,
                        # task__task_type=Task.TaskType.PICKUP,
                    )
                    .select_related("task")
                    .first()
                )

                if not assignment:
                    return Response(
                        {"detail": "Invalid or expired task offer."},
                        status=status.HTTP_404_NOT_FOUND,
                    )

                assignment = TaskAssignmentService.accept_assignment(
                    assignment
                )

                response_data = TaskAssignmentService.get_accepted_task(
                    assignment
                )

        except ValueError as error:
            return Response(
                {"detail": str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            response_data,
            status=status.HTTP_200_OK,
        )


class CourierTaskRejectView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, assignment_id):

        courier = getattr(request.user, "courier", None)

        if not courier:
            return Response(
                {"detail": "Missing Courier object."},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            with transaction.atomic():

                # Az ajánlat sorának zárolása
                assignment = (
                    TaskAssignment.objects
                    .select_for_update()
                    .filter(
                        pk=assignment_id,
                        courier=courier,
                        is_active=True,
                        status=TaskAssignment.Status.OFFERED,
                        task__task_type=Task.TaskType.PICKUP,
                    )
                    .select_related("task")
                    .first()
                )

                if not assignment:
                    return Response(
                        {"detail": "Invalid or expired task offer."},
                        status=status.HTTP_404_NOT_FOUND,
                    )

                # Elutasítás, futár leválasztása
                pickup_task = (
                    TaskAssignmentService.reject_assignment(
                        assignment
                    )
                )

                # Új futár keresése és hozzárendelése
                new_assignment = (
                    CourierMatchingService.assign_next_courier(
                        pickup_task=pickup_task,
                    )
                )

        except ValueError as error:
            return Response(
                {"detail": str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "detail": "Task rejected successfully.",
                "rematched": new_assignment is not None,
            },
            status=status.HTTP_200_OK,
        )

class CourierTaskCompleteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, assignment_id):

        courier = getattr(request.user, "courier", None)

        if not courier:
            return Response(
                {"detail": "Missing Courier object."},
                status=status.HTTP_403_FORBIDDEN,
            )

        try:
            with transaction.atomic():

                assignment = (
                    TaskAssignment.objects
                    .select_for_update()
                    .select_related("task", "task__order")
                    .filter(
                        pk=assignment_id,
                        courier=courier,
                        is_active=True,
                        status__in=[
                            TaskAssignment.Status.ACCEPTED,
                            TaskAssignment.Status.ACTIVE,
                        ],
                    )
                    .first()
                )

                if not assignment:
                    return Response(
                        {"detail": "Active assignment not found."},
                        status=status.HTTP_404_NOT_FOUND,
                    )

                task = assignment.task

                if task.status not in [Task.Status.ASSIGNED]:
                    return Response(
                        {"detail": "Task is not in progress."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                # Task lezárása
                TaskService.complete_task(task)

                # Assignment lezárása
                TaskAssignmentService.complete_assignment(assignment)

                # A lezárt tranzakció után lekérjük a következő feladatot.
                next_assignment = (
                    TaskAssignment.objects
                    .filter(
                        courier=courier,
                        is_active=True,
                        status__in=[
                            TaskAssignment.Status.ACCEPTED,
                            TaskAssignment.Status.ACTIVE,
                        ],
                        task__status__in=[
                            Task.Status.ASSIGNED,
                            Task.Status.ACCEPTED,
                            Task.Status.IN_PROGRESS,
                        ],
                    )
                    .select_related("task", "task__order")
                    .order_by("created_at")
                    .first()
                )

                next_task = None

                if next_assignment:
                    next_task = TaskAssignmentService.get_accepted_task(
                        next_assignment
                    )

        except ValueError as error:
            return Response(
                {"detail": str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "detail": "Task completed successfully.",
                "task_assignment_id": assignment.id,
                "task_type": task.task_type,
                "status": assignment.status,
                "next_task": next_task,
            },
            status=status.HTTP_200_OK,
        )
class ActiveTaskView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):
        courier = request.user.courier

        task = TaskAssignmentService.get_active_task(courier)

        if not task:
            return Response(status=204)

        return Response(task, status=200)