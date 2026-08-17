# ServiceNow Configuration
SERVICENOW_INSTANCE_URL = "https://your-instance.service-now.com"
SERVICENOW_USER = "admin"
SERVICENOW_PASS = "XXX"
SERVICENOW_TABLE = "incident"

SERVICENOW_FIELD_MAP = {
    "sys_id": "sys_id",
    "opened_at": "opened_at",
    "assigned_at": "sys_updated_on",
    "resolved_at": "resolved_at",
    "priority": "priority",
    "category": "category",
    "assigned_to": "assigned_to",
    "state": "state",
    "close_code": "close_code",
    "reassignment_count": "reassignment_count",
}

SERVICENOW_PRIORITY_TO_SEVERITY = {
    "1": "Critical",
    "2": "High",
    "3": "Medium",
    "4": "Low",
    "5": "Low",
}

SERVICENOW_FALSE_POSITIVE_CLOSE_CODES = ["False Positive"]
