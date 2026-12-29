from rest_framework import serializers
from .models import WorkItem
from acumatica.models import SupportCases


class OwnedCaseField(serializers.PrimaryKeyRelatedField):
  def get_queryset(self):
    request = self.context.get('request')
    if request is None or not request.user.is_authenticated:
      return SupportCases.objects.none()
    return SupportCases.objects.filter(opshub_owner=request.user)


class WorkItemSerializer(serializers.ModelSerializer):
  acumatica_case = OwnedCaseField(required=False, allow_null=True)
  acumatica_case_number = serializers.CharField(source='acumatica_case.case_id', read_only=True, default=None)
  class Meta:
    model = WorkItem
    fields = ['id', 'title', 'description', 'status', 'priority', 'created_at', 'owner', 'due_date', 'acumatica_case', 'acumatica_case_number']
    read_only_fields = ['owner']
    
class PatchWorkitemSerializer(serializers.ModelSerializer):
  acumatica_case = OwnedCaseField(required=False, allow_null=True)
  class Meta:
    model = WorkItem
    fields = ['status', 'title', 'description','priority','due_date','acumatica_case']
