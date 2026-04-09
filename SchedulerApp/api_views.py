from rest_framework import viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import (
    Department, Program, AcademicYear, Room, TimeSlot, Faculty,
    Subject, Section, CourseOffering, Timetable, TimetableEntry, UserProfile
)
from .serializers import (
    DepartmentSerializer, FacultySerializer, SubjectSerializer, RoomSerializer,
    ProgramSerializer, SectionSerializer, CourseOfferingSerializer,
    TimetableSerializer, TimetableEntrySerializer, TimeSlotSerializer,
    AcademicYearSerializer
)
from rest_framework_simplejwt.views import TokenObtainPairView
from .serializers import CustomTokenObtainPairSerializer
from .services import TimetableGenerator, ConflictChecker, GENERATION_STATE
from rest_framework.decorators import action, api_view, permission_classes

class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_dashboard_stats(request):
    """Return dashboard summary stats, conflicts, and recent activity."""
    
    # Simple count stats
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
    
    # Recent activity
    recent_timetables = Timetable.objects.select_related(
        'section__program', 'academic_year'
    ).order_by('-generated_at')[:5]
    recent_serializer = TimetableSerializer(recent_timetables, many=True)
    
    # Conflict Summary
    conflicts = ConflictChecker.get_all_conflicts()
    # Format conflicts for UI (serializing types that aren't JSON serializable)
    formatted_conflicts = []
    
    for f_conf in conflicts.get('faculty', []):
        formatted_conflicts.append({
            'type': 'FACULTY',
            'severity': 'HIGH',
            'title': f'Faculty Clash: {f_conf["faculty"].full_name}',
            'description': f'Multiple assignments on {f_conf["day"]} at {f_conf["slot"].start_time.strftime("%H:%M")}',
            'count': len(f_conf['entries'])
        })
    
    for r_conf in conflicts.get('room', []):
        formatted_conflicts.append({
            'type': 'ROOM',
            'severity': 'MEDIUM',
            'title': f'Room Overflow: {r_conf["room"].number}',
            'description': f'Double booked on {r_conf["day"]} at {r_conf["slot"].start_time.strftime("%H:%M")}',
             'count': len(r_conf['entries'])
        })

    return Response({
        'stats': stats,
        'recent_timetables': recent_serializer.data,
        'conflicts': {
            'items': formatted_conflicts,
            'total': conflicts['total']
        },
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

class ProgramViewSet(viewsets.ModelViewSet):
    queryset = Program.objects.all()
    serializer_class = ProgramSerializer
    permission_classes = [IsAuthenticated]

class SectionViewSet(viewsets.ModelViewSet):
    queryset = Section.objects.all()
    serializer_class = SectionSerializer
    permission_classes = [IsAuthenticated]

class CourseOfferingViewSet(viewsets.ModelViewSet):
    queryset = CourseOffering.objects.all()
    serializer_class = CourseOfferingSerializer
    permission_classes = [IsAuthenticated]

class TimeSlotViewSet(viewsets.ModelViewSet):
    queryset = TimeSlot.objects.all()
    serializer_class = TimeSlotSerializer
    permission_classes = [IsAuthenticated]

class TimetableViewSet(viewsets.ModelViewSet):
    queryset = Timetable.objects.select_related(
        'section__program', 'section__department', 'academic_year'
    ).order_by('-generated_at')
    serializer_class = TimetableSerializer
    permission_classes = [IsAuthenticated]

    @action(detail=True, methods=['get'])
    def entries(self, request, pk=None):
        timetable = self.get_object()
        entries = TimetableEntry.objects.filter(timetable=timetable).select_related(
            'course_offering__subject', 'time_slot', 'room', 'faculty'
        ).order_by('time_slot__day', 'time_slot__slot_number')
        serializer = TimetableEntrySerializer(entries, many=True)
        return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_generate_timetable(request):
    """Trigger the genetic algorithm to generate timetables for specific sections."""
    # Only Admin or Management should probably do this, but IsAuthenticated works for now.
    section_ids = request.data.get('sections', [])
    max_gens = request.data.get('max_generations', 300)

    if not section_ids:
        return Response({'success': False, 'message': 'No sections provided.'}, status=400)

    sections = Section.objects.filter(id__in=section_ids)
    
    # We trigger the generation synchronously for now, similar to existing view
    generator = TimetableGenerator(sections, int(max_gens))
    schedule = generator.generate()

    if schedule:
        timetables = generator.save_results()
        if timetables:
            return Response({
                'success': True,
                'message': 'Timetable generated successfully!',
                'timetable_id': timetables[0].id,
                'fitness': f'{schedule.fitness:.2%}',
                'conflicts': schedule.conflicts
            })
    return Response({'success': False, 'message': 'Could not generate timetable. Check configurations.'}, status=400)


class AcademicYearViewSet(viewsets.ModelViewSet):
    queryset = AcademicYear.objects.all()
    serializer_class = AcademicYearSerializer
    permission_classes = [IsAuthenticated]


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def api_gen_progress_v1(request):
    """Return current generation progress for the React frontend."""
    return Response({
        'running': GENERATION_STATE['running'],
        'generation': GENERATION_STATE['generation_num'],
        'fitness': round(GENERATION_STATE['fitness'] * 100, 1),
        'total': GENERATION_STATE['total_generations'],
        'terminate': GENERATION_STATE['terminate'],
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def api_stop_generation_v1(request):
    """Signal the generator to stop via API."""
    GENERATION_STATE['terminate'] = True
    return Response({'success': True, 'message': 'Termination signal sent.'})



