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

class CaseCreationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='creator')
        self.client.force_login(self.user)
        session = self.client.session
        session['acumatica_tokens'] = {'access_token': 'token'}
        session.save()

    @patch('acumatica.views.requests.put')
    def test_creates_remote_case_and_caches_for_creator(self, put):
        case_uuid = str(uuid4())
        put.return_value.status_code = 200
        put.return_value.json.return_value = {'id': case_uuid, 'CaseID': {'value': 'C123'}}
        response = self.client.post('/api/v1/acumatica/cases/create/', {'subject': 'Help', 'contact_id': 100211, 'business_account': 'ABC'}, content_type='application/json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['case_id'], 'C123')
        saved_case = SupportCases.objects.get(acumatica_uuid=case_uuid)
        self.assertEqual(saved_case.opshub_owner, self.user)
        self.assertEqual(saved_case.contact_id, 100211)
        self.assertEqual(put.call_args.kwargs['json'], {'Subject': {'value': 'Help'}, 'ContactID': {'value': 100211}, 'BusinessAccount': {'value': 'ABC'}})
        self.assertEqual(put.call_args.kwargs['headers']['If-None-Match'], '*')

    @patch('acumatica.views.requests.put')
    def test_invalid_data_does_not_call_acumatica(self, put):
        response = self.client.post('/api/v1/acumatica/cases/create/', {'subject': ' ', 'contact_id': 100211}, content_type='application/json')
        self.assertEqual(response.status_code, 400)
        put.assert_not_called()

    @patch('acumatica.views.requests.put')
    def test_contact_is_required_and_must_be_a_positive_integer(self, put):
        for contact in (None, '', 0, -1, 'not-an-id', 2147483648):
            with self.subTest(contact=contact):
                data = {'subject': 'Help'}
                if contact is not None:
                    data['contact_id'] = contact
                response = self.client.post('/api/v1/acumatica/cases/create/', data, content_type='application/json')
                self.assertEqual(response.status_code, 400)
                self.assertIn('contact_id', response.json())
        put.assert_not_called()

    @patch('acumatica.views.requests.put')
    def test_missing_case_id_warns_against_retry(self, put):
        put.return_value.status_code = 200
        put.return_value.json.return_value = {'id': str(uuid4())}
        response = self.client.post('/api/v1/acumatica/cases/create/', {'subject': 'Help', 'contact_id': 100211}, content_type='application/json')
        self.assertEqual(response.status_code, 502)
        self.assertIn('before trying again', response.json()['error'])
        self.assertFalse(SupportCases.objects.exists())

    @patch('acumatica.views.requests.put')
    def test_requires_acumatica_connection(self, put):
        session = self.client.session
        del session['acumatica_tokens']
        session.save()
        response = self.client.post('/api/v1/acumatica/cases/create/', {'subject': 'Help', 'contact_id': 100211}, content_type='application/json')
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()['code'], 'acumatica_auth_required')
        put.assert_not_called()
