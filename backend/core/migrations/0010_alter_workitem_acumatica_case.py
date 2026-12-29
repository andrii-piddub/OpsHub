from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [('core', '0009_workitem_acumatica_case'), ('acumatica', '0004_remove_supportcases_opshub_work_item')]
    operations = [
        migrations.AlterField(model_name='workitem', name='acumatica_case', field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='acumatica.supportcases')),
    ]
