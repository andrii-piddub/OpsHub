from rest_framework import serializers
from .models import SupportCases


class SupportCasesSerializer(serializers.ModelSerializer):
  class Meta:
    model = SupportCases
    fields = ['id','acumatica_uuid','case_id','business_account','subject','status','reason','severity','priority','owner_employee_name','workgroup','case_class','reported_on','last_incoming_activity','last_outgoing_activity','contract','billable','active','acumatica_modified_at','synced_at','description','contact_name','contact_id','status_code','closed_at','acumatica_owner_ref' ]
    read_only_fields = ['owner']
    
class CreateCaseSerializer(serializers.Serializer):
    subject = serializers.CharField(max_length=255, trim_whitespace=True)
    contact_id = serializers.IntegerField(min_value=1, max_value=2147483647)
    description = serializers.CharField(required=False, allow_blank=True, max_length=20000)
    business_account = serializers.CharField(required=False, allow_blank=True, max_length=100)
    case_class = serializers.CharField(required=False, allow_blank=True, max_length=100)
