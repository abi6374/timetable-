from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView
from . import api_views

router = DefaultRouter()
router.register(r'departments', api_views.DepartmentViewSet)
router.register(r'faculty', api_views.FacultyViewSet)
router.register(r'subjects', api_views.SubjectViewSet)
router.register(r'rooms', api_views.RoomViewSet)

urlpatterns = [
    path('auth/login/', api_views.CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('dashboard/', api_views.api_dashboard_stats, name='api_dashboard'),
    path('', include(router.urls)),
]
