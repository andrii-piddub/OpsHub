from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from .models import WorkItem
from .serializers import WorkItemSerializer, PatchWorkitemSerializer
from rest_framework import status
from rest_framework.views import APIView
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from accounts.models import User
from django.db.models import Case, Value, When
import datetime
from django.utils import timezone



@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    return Response(
        {
            "status": "ok",
            "service": "OpsHub API",
        }
    )


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def work_item(request):
    today = timezone.localdate()
    if request.method == "GET":
        query_set = WorkItem.objects.filter(owner=request.user).select_related('acumatica_case').order_by('-created_at').annotate(
            priority_order=Case(
                When(priority='HI', then=Value(3)),
                When(priority='ME', then=Value(2)),
                When(priority='LO', then=Value(1)),
            )
        )
        status_item = request.query_params.get('status')
        if status_item not in WorkItem.different_status and status_item is not None:
            return Response({'status':[f'{status_item} is not valid. Choose one from {WorkItem.different_status}']}, status=status.HTTP_400_BAD_REQUEST)
        elif status_item:
            query_set = query_set.filter(status=status_item)
        priority_item = request.query_params.get('priority')
        if priority_item not in WorkItem.different_priorities and priority_item is not None:
            return Response({'priority':[f'{priority_item} is not valid. Choose one from {WorkItem.different_priorities}']},status=status.HTTP_400_BAD_REQUEST )
        elif priority_item:
            query_set=query_set.filter(priority=priority_item)
        deadline_filter = request.query_params.get('deadline_filter')
        if deadline_filter not in ('OD','DT','ND') and deadline_filter is not None:
            return Response({f'Deadline filter {deadline_filter} is not correct. Please choose - "OD", "DT","ND"'},status=status.HTTP_400_BAD_REQUEST)
        elif deadline_filter=='OD':
            query_set=query_set.filter(due_date__lt=today).exclude(status='DN')
        elif deadline_filter=='DT':
            query_set=query_set.filter(due_date=today).exclude(status='DN')
        elif deadline_filter=='ND':
            query_set = query_set.filter(
            due_date__gt=today,
            due_date__lte=today + datetime.timedelta(days=7),).exclude(status='DN')
        search = request.query_params.get('search',"").strip()
        if search:
            query_set = query_set.filter(title__icontains=search)
        ordering = request.query_params.get('ordering')
        sorting_priority = request.query_params.get('priority_sort')
        if sorting_priority not in ('FHL','FLH','') and sorting_priority is not None:
            return Response({f'Sorting type is not correct:{sorting_priority} Correct one is - FHL, FLH or empty'},status=status.HTTP_400_BAD_REQUEST )
        elif sorting_priority=='FLH' and ordering=='created_at':
            query_set = query_set.order_by('priority_order','created_at','id')
        elif sorting_priority=='FLH' and ordering=='-created_at':
            query_set = query_set.order_by('priority_order','-created_at','id')
        elif sorting_priority=='FHL' and ordering=='created_at':
            query_set = query_set.order_by('-priority_order','created_at','id')
        elif sorting_priority=='FHL' and ordering=='-created_at':
            query_set = query_set.order_by('-priority_order','-created_at','id')
        elif ordering=='created_at':
            query_set = query_set.order_by('created_at','id')
        elif ordering=='-created_at':
            query_set = query_set.order_by('-created_at','id')
        elif ordering is not None and ordering not in ['created_at','-created_at']:
            return Response({'ordering':f'Wrong ordering atribute - {ordering}'}, status=status.HTTP_400_BAD_REQUEST)
        paginator = Paginator(query_set,10)
        page_number = request.query_params.get('page',1)
        try:
            page=paginator.page(page_number)
        except (PageNotAnInteger):
            return Response ({'Pagination':f'Wrong page - {page_number}'}, status=status.HTTP_400_BAD_REQUEST)
        except EmptyPage:
            return Response({'Empty page':f'There is no page with number {page_number}'}, status=status.HTTP_404_NOT_FOUND)
        serializer = WorkItemSerializer(page, many=True)
        return Response({
            'results':serializer.data,
            'count':paginator.count,
            'num_pages':paginator.num_pages,
            'current_page':page.number,
            'next': page.next_page_number() if page.has_next() else None,
            'previous': page.previous_page_number() if page.has_previous() else None
        }, status=status.HTTP_200_OK)

    serializer = WorkItemSerializer(data=request.data, context={'request': request})
    if serializer.is_valid():
        serializer.save(owner=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)  


class ItemPartialUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, item_id):
        try:
            item = WorkItem.objects.filter(owner=request.user).get(id=item_id) 
        except WorkItem.DoesNotExist:
            return Response(
                {"error": "Item not found"}, status=status.HTTP_404_NOT_FOUND
            )

        serializer = PatchWorkitemSerializer(item, data=request.data, partial=True, context={'request': request})
        if serializer.is_valid():
            updated_item = serializer.save()
            serializer_full = WorkItemSerializer(updated_item)
            return Response(serializer_full.data, status=status.HTTP_200_OK)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, item_id):
        try:
            item = WorkItem.objects.filter(owner=request.user).get(id=item_id) 
        except WorkItem.DoesNotExist:
            return Response(
                {"error": "Item not found"}, status=status.HTTP_404_NOT_FOUND
            )
        item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)



@api_view(["GET"])
@permission_classes([IsAuthenticated])
def stats_view(request):
    today = timezone.localdate()
    if request.method == "GET":
        total_count = WorkItem.objects.filter(owner=request.user).count()
        open_count = WorkItem.objects.filter(owner=request.user).filter(status='OP').count()
        in_progress_count = WorkItem.objects.filter(owner=request.user).filter(status='IP').count()
        done_count = WorkItem.objects.filter(owner=request.user).filter(status='DN').count()
        high_prio_count = WorkItem.objects.filter(owner=request.user).filter(priority='HI').count()
        overdue_count=WorkItem.objects.filter(owner=request.user).filter(due_date__lt=today).exclude(status='DN').count()
    return Response({'dashboard_total':total_count,
                     'dashboard_open':open_count,
                     'dashboard_in_progress':in_progress_count,
                     'dashboard_done':done_count,
                     'dashboard_high_priority':high_prio_count,
                     'dashboard_overdue':overdue_count        
                     },status=status.HTTP_200_OK)
