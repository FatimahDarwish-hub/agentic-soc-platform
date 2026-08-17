from django.db import migrations, models

import Core.models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='SocKpiSnapshot',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('date', models.DateField(db_index=True)),
                ('severity', models.CharField(db_index=True, max_length=32)),
                ('ticket_count', models.IntegerField(default=0)),
                ('mtta_seconds', models.FloatField(null=True)),
                ('mttr_seconds', models.FloatField(null=True)),
                ('sla_breach_count', models.IntegerField(default=0)),
                ('sla_breach_pct', models.FloatField(null=True)),
                ('false_positive_count', models.IntegerField(default=0)),
                ('false_positive_pct', models.FloatField(null=True)),
                ('escalation_count', models.IntegerField(default=0)),
                ('escalation_pct', models.FloatField(null=True)),
                ('analyst_workload', Core.models.DiyDictField(blank=True, null=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'unique_together': {('date', 'severity')},
            },
        ),
    ]
