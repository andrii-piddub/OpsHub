from django.urls import path
from .views import  acumatica_connect, acumatica_callback, acumatica_cases,acumatica_employee, acumatica_cases_from_db


urlpatterns = [
    path("acumatica/connect/",acumatica_connect, name="connect"),
    path("acumatica/callback/",acumatica_callback, name="acumatica_callback"),
    path("acumatica/cases/", acumatica_cases, name="acumatica_cases"),
    path("acumatica/employee/", acumatica_employee, name="acumatica_employee"),
    path("acumatica/casesdb/",acumatica_cases_from_db, name="acumatica_cases_from_db")
]
