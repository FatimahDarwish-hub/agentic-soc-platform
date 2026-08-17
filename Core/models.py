import ast

from django.db import models


# Create your models here.

class DiyListField(models.TextField):
    """Used to store list type fields in the database"""
    description = "Stores a python list"

    def __init__(self, *args, **kwargs):
        super(DiyListField, self).__init__(*args, **kwargs)

    def get_prep_value(self, value):
        if value is None:
            return value

        return str(value)

    @staticmethod
    def from_db_value(value, expression, connection):
        if not value:
            value = []
        if isinstance(value, list):
            return value
        try:
            return ast.literal_eval(value)
        except Exception as E:
            from Lib.log import logger
            logger.exception(E)
            logger.error(value)
            return []

    def value_to_string(self, obj):
        value = self._get_val_from_obj(obj)
        return self.get_db_prep_value(value)


class DiyDictField(models.TextField):
    """Used to store dict type fields in the database"""
    description = "Stores a python dict"

    def __init__(self, *args, **kwargs):
        super(DiyDictField, self).__init__(*args, **kwargs)

    def get_prep_value(self, value):
        if value is None:
            return value

        return str(value)

    def from_db_value(self, value, expression, connection):
        if not value:
            value = []
        if isinstance(value, dict):
            return value
        try:
            return ast.literal_eval(value)
        except Exception as E:
            from Lib.log import logger
            logger.exception(E)
            logger.error(value)
            return {}

    def value_to_string(self, obj):
        value = self._get_val_from_obj(obj)
        return self.get_db_prep_value(value)


class SocKpiSnapshot(models.Model):
    date = models.DateField(db_index=True)
    severity = models.CharField(max_length=32, db_index=True)

    ticket_count = models.IntegerField(default=0)
    mtta_seconds = models.FloatField(null=True)
    mttr_seconds = models.FloatField(null=True)

    sla_breach_count = models.IntegerField(default=0)
    sla_breach_pct = models.FloatField(null=True)

    false_positive_count = models.IntegerField(default=0)
    false_positive_pct = models.FloatField(null=True)

    escalation_count = models.IntegerField(default=0)
    escalation_pct = models.FloatField(null=True)

    analyst_workload = DiyDictField(null=True, blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("date", "severity")
