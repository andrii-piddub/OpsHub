from django.test import TestCase
from unittest.mock import patch
from uuid import uuid4
from accounts.models import User
from .models import SupportCases

# Create your tests here.

class CaseSyncTests(TestCase):
    @patch('acumatica.views.requests.get')
    def test_sync_assigns_owner_and_populates_local_list(self, get):
        user = User.objects.create_user(username='case-user', acumatica_employee_name='Employee')
        self.client.force_login(user)
        session = self.client.session
        session['acumatica_tokens'] = {'access_token': 'token'}
        session.save()
        case_uuid = uuid4()
        get.return_value.status_code = 200
        get.return_value.json.return_value = [{'id': str(case_uuid), 'CaseID': {'value': 'C001'}}]

        response = self.client.get('/api/v1/acumatica/cases/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(SupportCases.objects.get(acumatica_uuid=case_uuid).opshub_owner, user)
        self.assertEqual(self.client.get('/api/v1/acumatica/casesdb/').json()['cases'][0]['case_id'], 'C001')
