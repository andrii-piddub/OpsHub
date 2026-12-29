from django.db import migrations, models
import django.db.models.deletion
from django.conf import settings


def assign_existing_cases(apps, schema_editor):
    User = apps.get_model(*settings.AUTH_USER_MODEL.split('.'))
    SupportCases = apps.get_model('acumatica', 'SupportCases')
    WorkItem = apps.get_model('core', 'WorkItem')
    for case in SupportCases.objects.filter(opshub_owner__isnull=True).exclude(owner_employee_name='').iterator():
        users = list(User.objects.filter(acumatica_employee_name__iexact=case.owner_employee_name.strip())[:2])
        if len(users) == 1:
            case.opshub_owner_id = users[0].pk
            case.save(update_fields=['opshub_owner'])
    for case in SupportCases.objects.filter(opshub_work_item__isnull=False).iterator():
        WorkItem.objects.filter(pk=case.opshub_work_item_id, owner_id=case.opshub_owner_id, acumatica_case__isnull=True).update(acumatica_case_id=case.pk)


class Migration(migrations.Migration):
    dependencies = [('acumatica', '0003_supportcases_opshub_owner')]
    operations = [
        migrations.AlterField(model_name='supportcases', name='opshub_owner', field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
        migrations.RunPython(assign_existing_cases, migrations.RunPython.noop),
        migrations.RemoveField(model_name='supportcases', name='opshub_work_item'),
    ]
