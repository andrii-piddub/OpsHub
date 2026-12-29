from django.shortcuts import render
import re
import secrets
from urllib.parse import urlencode
from django.http import HttpResponse, HttpResponseBadRequest
from django.conf import settings
from django.shortcuts import redirect
import requests
import time
from django.http import JsonResponse
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from .models import SupportCases
from django.utils import timezone
from html import unescape
from django.utils.html import strip_tags
from .serializers import SupportCasesSerializer 
from rest_framework import status

def _case_value(case, field, default=None):
    value = (case.get(field) or {}).get("value")
    return default if value is None else value


def acumatica_connect(request):
    state = secrets.token_urlsafe(32)
    request.session["acumatica_oauth_state"] = state
    return_to = request.GET.get("return_to", "settings")
    request.session["acumatica_return_to"] = return_to
    params = {
        "response_type": "code",
        "client_id": settings.ACUMATICA_CLIENT_ID,
        "redirect_uri": settings.ACUMATICA_REDIRECT_URI,
        "scope": "api offline_access",
        "state": state,
    }
    base_url = settings.ACUMATICA_BASE_URL.rstrip("/")
    authorization_url = (
        f"{base_url}/identity/connect/authorize?{urlencode(params)}"
    )

    return redirect(authorization_url)

def acumatica_callback(request):
    expected_state = request.session.pop("acumatica_oauth_state", None)
    received_state = request.GET.get("state")
    return_to = request.session.pop("acumatica_return_to", "settings")
    routes = {
    "settings": "/settings/",
    "supportcases": "/supportcases/",
    "createcase": "/supportcases/create/",
}


    if (
        not expected_state
        or not received_state
        or not secrets.compare_digest(expected_state, received_state)
    ):
        return HttpResponseBadRequest("Некоректний OAuth state.")

    if request.GET.get("error"):
        return HttpResponseBadRequest("Авторизацію Acumatica не завершено.")

    code = request.GET.get("code")
    if not code:
        return HttpResponseBadRequest("Acumatica не повернула код авторизації.")

    token_url = (
        f"{settings.ACUMATICA_BASE_URL.rstrip('/')}/identity/connect/token"
    )

    try:
        response = requests.post(
            token_url,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "client_id": settings.ACUMATICA_CLIENT_ID,
                "client_secret": settings.ACUMATICA_CLIENT_SECRET,
                "redirect_uri": settings.ACUMATICA_REDIRECT_URI,
            },
            timeout=15,
        )
    except requests.RequestException:
        return HttpResponse(
            "Не вдалося з’єднатися з Acumatica.",
            status=502,
        )

    if response.status_code != 200:
        return HttpResponse(
            f"Acumatica відхилила обмін коду. HTTP {response.status_code}.",
            status=502,
        )

    try:
        tokens = response.json()
    except ValueError:
        return HttpResponse("Acumatica повернула некоректний JSON.", status=502)

    if not tokens.get("access_token"):
        return HttpResponse("У відповіді немає access_token.", status=502)
    request.session["acumatica_tokens"] = {
        "access_token": tokens["access_token"],
        "refresh_token": tokens.get("refresh_token"),
        "expires_at": time.time() + int(tokens.get("expires_in", 0)),
    }
    return redirect(
    f"{settings.FRONTEND_URL.rstrip('/')}{routes.get(return_to, '/settings/')}"
)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def acumatica_cases(request):
    tokens = request.session.get("acumatica_tokens", {})
    access_token = tokens.get("access_token")

    if not access_token:
        return Response(
            {"error": "Спочатку підключи Acumatica через /connect/."},
            status=401,
        )

    base_url = settings.ACUMATICA_BASE_URL.rstrip("/")
    endpoint = settings.ACUMATICA_ENDPOINT_NAME
    version = settings.ACUMATICA_ENDPOINT_VERSION

    url = f"{base_url}/entity/{endpoint}/{version}/Case"

    try:
        owner_name = request.user.acumatica_employee_name.strip()
        if not owner_name:
            return Response(
        {"error": "Прив’яжи працівника Acumatica в Settings."},
        status=400,
    )
        owner_name = owner_name.replace("'", "''")
        response = requests.get(
            url,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/json",
            },
            timeout=30,
            params={"$filter": f"OwnerEmployeeName eq '{owner_name}'"},

        )
    except requests.RequestException:
        return Response(
            {"error": "Не вдалося з’єднатися з Acumatica."},
            status=502,
        )

    if response.status_code != 200:
        return Response(
            {
                "error": "Acumatica відхилила запит.",
                "upstream_status": response.status_code,
            },
            status=502,
        )

    try:
        cases = response.json()
    except ValueError:
        return Response(
            {"error": "Acumatica повернула некоректний JSON."},
            status=502,
        )
    for case in cases:
        raw_description = _case_value(case, "Description", "")
        description_without_css = re.sub(
            r"<style\b[^>]*>.*?</style\s*>", "", raw_description, flags=re.IGNORECASE | re.DOTALL
        )
        status = _case_value(case, "Status")
        status_details = status if isinstance(status, dict) else {}
        status_label = status_details.get("description") if isinstance(status, dict) else status
        SupportCases.objects.update_or_create(
            acumatica_uuid=case["id"],
            defaults={
                "case_id": case["CaseID"]["value"],
                "opshub_owner": request.user,
                "business_account": _case_value(case, "BusinessAccount", ""),
                "subject": _case_value(case, "Subject", ""),
                "reason": _case_value(case, "Reason", ""),
                "severity": _case_value(case, "Severity", ""),
                "priority": _case_value(case, "Priority", ""),
                "owner_employee_name": _case_value(case, "OwnerEmployeeName", ""),
                "workgroup": _case_value(case, "Workgroup", ""),
                "case_class": _case_value(case, "ClassID", ""),
                "reported_on": _case_value(case, "DateReported"),
                "last_incoming_activity": _case_value(case, "LastIncomingActivity"),
                "last_outgoing_activity": _case_value(case, "LastOutgoingActivity"),
                "contract": _case_value(case, "Contract", ""),
                "billable": _case_value(case, "Billable"),
                "active": _case_value(case, "IsActive"),
                "acumatica_modified_at": _case_value(case, "LastModifiedDateTime"),
                "description": unescape(strip_tags(description_without_css)).strip(),
                "contact_name": _case_value(case, "ContactDisplayName", ""),
                "contact_id": _case_value(case, "ContactID"),
                "closed_at": _case_value(case, "ClosingDate"),
                "acumatica_owner_ref": _case_value(case, "Owner", ""),
                "status": status_label or "",
                "status_code": status_details.get("id") or "",
                "synced_at": timezone.now(),
            },
        )
    saved_cases = SupportCases.objects.filter(opshub_owner=request.user)

    return Response({"cases": SupportCasesSerializer(saved_cases, many=True).data,
})

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def acumatica_employee(request):
    tokens = request.session.get("acumatica_tokens", {})
    access_token = tokens.get("access_token")
    employee_id = request.GET.get("employee_id")

    if not employee_id:
        return JsonResponse(
        {"error": "Потрібно передати employee_id."},
        status=400,
    )
    if not access_token:
        return Response(
            {"code": "acumatica_auth_required",
            "error": "Спочатку підключи Acumatica через /connect/."},
            status=401,
        )

    base_url = settings.ACUMATICA_BASE_URL.rstrip("/")
    endpoint = settings.ACUMATICA_ENDPOINT_NAME
    version = settings.ACUMATICA_ENDPOINT_VERSION

    url = f"{base_url}/entity/{endpoint}/{version}/Employee"
    employee_id = employee_id.replace("'", "''")


    try:
        response = requests.get(
            url,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/json",
            },
            timeout=30,
        params={
         "$filter": f"EmployeeID eq '{employee_id}'",
        "$expand": "ContactInfo",
},

            
        )


    except requests.RequestException:
        return Response(
            {"error": "Не вдалося з’єднатися з Acumatica."},
            status=502,
        )
    if response.status_code != 200:
        return Response(
            {
                "error": "Acumatica відхилила запит.",
                "upstream_status": response.status_code,
            },
            status=502,
        )

    try:
        employees = response.json()
    except ValueError:
        return Response(
            {"error": "Acumatica повернула некоректний JSON."},
            status=502,
        )

    return Response({"employees": employees})

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def acumatica_cases_from_db(request):
    if request.method == "GET":
        query_set = SupportCases.objects.filter(opshub_owner=request.user)
        serializer = SupportCasesSerializer(query_set, many=True)
        return Response({'cases':serializer.data}, status=status.HTTP_200_OK)

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_acumatica_case(request):
    from uuid import UUID
    from django.db import DatabaseError
    from .serializers import CreateCaseSerializer

    serializer = CreateCaseSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    access_token = request.session.get("acumatica_tokens", {}).get("access_token")
    if not access_token:
        return Response({"code": "acumatica_auth_required", "error": "Connect to Acumatica first."}, status=401)

    values = serializer.validated_data
    fields = {"subject": "Subject", "contact_id": "ContactID", "description": "Description", "business_account": "BusinessAccount", "case_class": "ClassID"}
    payload = {remote: {"value": values[key]} for key, remote in fields.items() if values.get(key)}
    url = f"{settings.ACUMATICA_BASE_URL.rstrip('/')}/entity/{settings.ACUMATICA_ENDPOINT_NAME}/{settings.ACUMATICA_ENDPOINT_VERSION}/Case"
    try:
        response = requests.put(url, json=payload, params={"$select": "CaseID,Subject"},
                                headers={"Authorization": f"Bearer {access_token}", "Accept": "application/json", "If-None-Match": "*"}, timeout=30)
    except requests.RequestException:
        return Response({"error": "Could not confirm whether Acumatica created the case. Check Acumatica before trying again."}, status=502)
    if response.status_code == 401:
        return Response({"code": "acumatica_auth_required", "error": "The Acumatica session has expired. Connect again."}, status=401)
    if not 200 <= response.status_code < 300:
        if response.status_code in (400, 422):
            try:
                detail = response.json().get("message") or response.json().get("error")
            except (ValueError, AttributeError):
                detail = None
            return Response({"error": detail if isinstance(detail, str) else "Acumatica rejected the case data. Check the fields and try again."}, status=400)
        message = "Could not confirm whether Acumatica created the case. Check Acumatica before trying again." if response.status_code >= 500 else "Acumatica rejected the request."
        return Response({"error": message, "upstream_status": response.status_code}, status=502)
    try:
        case = response.json()
        case_uuid = UUID(case["id"])
        case_id = _case_value(case, "CaseID")
        if not isinstance(case_id, str) or not case_id.strip():
            raise ValueError("Missing case ID")
    except (ValueError, KeyError, TypeError, AttributeError):
        return Response({"error": "Acumatica accepted the request but did not return the case ID. Check Acumatica before trying again."}, status=502)
    try:
        saved_case, created = SupportCases.objects.get_or_create(
        acumatica_uuid=case_uuid,
        defaults={"case_id": case_id, "subject": values["subject"], "description": values.get("description", ""),
                  "business_account": values.get("business_account", ""), "case_class": values.get("case_class", ""), "contact_id": values["contact_id"],
                  "opshub_owner": request.user, "synced_at": timezone.now()},
    )
    except DatabaseError:
        return Response({"error": "The case was created in Acumatica but could not be saved locally. Check Acumatica before trying again."}, status=502)
    if not created and saved_case.opshub_owner_id != request.user.id:
        return Response({"error": "The case was created in Acumatica but could not be saved locally. Check Acumatica before trying again."}, status=502)
    return Response(SupportCasesSerializer(saved_case).data, status=201)


