import datetime
from typing import List, Dict

import requests

from Lib.log import logger
from PLUGINS.ServiceNow.CONFIG import (
    SERVICENOW_INSTANCE_URL,
    SERVICENOW_USER,
    SERVICENOW_PASS,
    SERVICENOW_TABLE,
    SERVICENOW_FIELD_MAP,
)


class ServiceNowClient:
    _instance = None

    def __init__(self):
        self.base_url = f"{SERVICENOW_INSTANCE_URL.rstrip('/')}/api/now/table/{SERVICENOW_TABLE}"
        self.auth = (SERVICENOW_USER, SERVICENOW_PASS)

    @classmethod
    def get_client(cls) -> "ServiceNowClient":
        if cls._instance is None:
            cls._instance = ServiceNowClient()
        return cls._instance

    def list_tickets_by_date_range(self, start: datetime.datetime, end: datetime.datetime) -> List[Dict]:
        opened_field = SERVICENOW_FIELD_MAP["opened_at"]
        start_str = start.strftime("%Y-%m-%d %H:%M:%S")
        end_str = end.strftime("%Y-%m-%d %H:%M:%S")

        query = f"{opened_field}>={start_str}^{opened_field}<{end_str}"

        params = {
            "sysparm_query": query,
            "sysparm_fields": ",".join(sorted(set(SERVICENOW_FIELD_MAP.values()))),
            "sysparm_limit": 10000,
            "sysparm_display_value": "all",
        }

        headers = {"Accept": "application/json"}

        results = []
        offset = 0
        while True:
            params["sysparm_offset"] = offset
            response = requests.get(self.base_url, auth=self.auth, headers=headers, params=params, timeout=30)
            response.raise_for_status()
            page = response.json().get("result", [])
            results.extend(page)
            if len(page) < params["sysparm_limit"]:
                break
            offset += params["sysparm_limit"]

        logger.info(f"ServiceNow: fetched {len(results)} tickets for {start_str} - {end_str}")
        return results
