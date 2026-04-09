from rest_framework import viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import (
    Department, Program, AcademicYear, Room, TimeSlot, Faculty,
    Subject, Section, CourseOffering, Timetable, TimetableEntry, UserProfile
)
from .serializers import (
    DepartmentSerializer, FacultySerializer, SubjectSerializer, RoomSerializer
)
from rest_framework_simplejwt.views import TokenObtainPairView
from .serializers import CustomTokenObtainPairSerializer

class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_dashboard_stats(request):
    """Return dashboard summary stats."""
    
    # Simple count stats matching the previous dashboard context
    stats = {
        'departments': Department.objects.count(),
        'programs': Program.objects.count(),
        'faculty': Faculty.objects.count(),
        'subjects': Subject.objects.count(),
        'sections': Section.objects.count(),
        'rooms': Room.objects.count(),
        'timetables': Timetable.objects.count(),
        'offerings': CourseOffering.objects.count(),
    }
    
    return Response({
        'stats': stats,
        'user': {
            'username': request.user.username,
            'role': request.user.profile.role if hasattr(request.user, 'profile') else 'STUDENT'
        }
    })

# Generic Viewsets for CRUD
class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [IsAuthenticated]

class FacultyViewSet(viewsets.ModelViewSet):
    queryset = Faculty.objects.all()
    serializer_class = FacultySerializer
    permission_classes = [IsAuthenticated]

class SubjectViewSet(viewsets.ModelViewSet):
    queryset = Subject.objects.all()
    serializer_class = SubjectSerializer
    permission_classes = [IsAuthenticated]

class RoomViewSet(viewsets.ModelViewSet):
    queryset = Room.objects.all()
    serializer_class = RoomSerializer
    permission_classes = [IsAuthenticated]
