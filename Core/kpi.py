import datetime
from collections import defaultdict
from typing import Dict, List, Optional

from Core.models import SocKpiSnapshot
from Lib.log import logger
from Lib.slaconfig import SLA_TARGETS_MINUTES

SERVICENOW_DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"


def _field(record: Dict, field_key: str, value_key: str = "value") -> Optional[str]:
    from PLUGINS.ServiceNow.CONFIG import SERVICENOW_FIELD_MAP
    raw = record.get(SERVICENOW_FIELD_MAP[field_key])
    if isinstance(raw, dict):
        value = raw.get(value_key)
    else:
        value = raw
    return value or None


def _parse_dt(value: Optional[str]) -> Optional[datetime.datetime]:
    if not value:
        return None
    try:
        return datetime.datetime.strptime(value, SERVICENOW_DATETIME_FORMAT)
    except ValueError:
        return None


def _severity_of(record: Dict) -> str:
    from PLUGINS.ServiceNow.CONFIG import SERVICENOW_PRIORITY_TO_SEVERITY
    priority = _field(record, "priority")
    return SERVICENOW_PRIORITY_TO_SEVERITY.get(priority, "Unknown")


def compute_daily_kpis(date: datetime.date) -> List[SocKpiSnapshot]:
    from PLUGINS.ServiceNow.CONFIG import SERVICENOW_FALSE_POSITIVE_CLOSE_CODES
    from PLUGINS.ServiceNow.client import ServiceNowClient

    start = datetime.datetime.combine(date, datetime.time.min)
    end = start + datetime.timedelta(days=1)

    tickets = ServiceNowClient.get_client().list_tickets_by_date_range(start, end)

    by_severity: Dict[str, List[Dict]] = defaultdict(list)
    for ticket in tickets:
        by_severity[_severity_of(ticket)].append(ticket)

    snapshots = []
    for severity, ticket_list in by_severity.items():
        ack_seconds = []
        resolve_seconds = []
        sla_breach_count = 0
        false_positive_count = 0
        escalation_count = 0
        workload = defaultdict(int)

        targets = SLA_TARGETS_MINUTES.get(severity)

        for ticket in ticket_list:
            opened_at = _parse_dt(_field(ticket, "opened_at"))
            assigned_at = _parse_dt(_field(ticket, "assigned_at"))
            resolved_at = _parse_dt(_field(ticket, "resolved_at"))

            ack_minutes = None
            if opened_at and assigned_at:
                ack_minutes = (assigned_at - opened_at).total_seconds() / 60
                ack_seconds.append(ack_minutes * 60)

            resolve_minutes = None
            if opened_at and resolved_at:
                resolve_minutes = (resolved_at - opened_at).total_seconds() / 60
                resolve_seconds.append(resolve_minutes * 60)

            if targets:
                breached = (
                    (ack_minutes is not None and ack_minutes > targets["ack"]) or
                    (resolve_minutes is not None and resolve_minutes > targets["resolve"])
                )
                if breached:
                    sla_breach_count += 1

            close_code = _field(ticket, "close_code", value_key="display_value")
            if close_code in SERVICENOW_FALSE_POSITIVE_CLOSE_CODES:
                false_positive_count += 1

            reassignment_count = _field(ticket, "reassignment_count")
            if reassignment_count and int(reassignment_count) > 0:
                escalation_count += 1

            analyst = _field(ticket, "assigned_to", value_key="display_value")
            if analyst:
                workload[analyst] += 1

        ticket_count = len(ticket_list)

        snapshot, _ = SocKpiSnapshot.objects.update_or_create(
            date=date,
            severity=severity,
            defaults={
                "ticket_count": ticket_count,
                "mtta_seconds": sum(ack_seconds) / len(ack_seconds) if ack_seconds else None,
                "mttr_seconds": sum(resolve_seconds) / len(resolve_seconds) if resolve_seconds else None,
                "sla_breach_count": sla_breach_count,
                "sla_breach_pct": (sla_breach_count / ticket_count * 100) if ticket_count else None,
                "false_positive_count": false_positive_count,
                "false_positive_pct": (false_positive_count / ticket_count * 100) if ticket_count else None,
                "escalation_count": escalation_count,
                "escalation_pct": (escalation_count / ticket_count * 100) if ticket_count else None,
                "analyst_workload": dict(workload),
            },
        )
        snapshots.append(snapshot)

    logger.info(f"SOC KPI snapshot computed for {date}: {len(snapshots)} severity buckets")
    return snapshots


def query_kpi_range(start_date: datetime.date, end_date: datetime.date, severity: Optional[str] = None) -> Dict:
    queryset = SocKpiSnapshot.objects.filter(date__gte=start_date, date__lte=end_date)
    if severity:
        queryset = queryset.filter(severity=severity)

    daily = []
    summary_by_severity = {}
    for snapshot in queryset.order_by('date'):
        daily.append({
            "date": snapshot.date.isoformat(),
            "severity": snapshot.severity,
            "ticket_count": snapshot.ticket_count,
            "mtta_seconds": snapshot.mtta_seconds,
            "mttr_seconds": snapshot.mttr_seconds,
            "sla_breach_pct": snapshot.sla_breach_pct,
            "false_positive_pct": snapshot.false_positive_pct,
            "escalation_pct": snapshot.escalation_pct,
        })

        bucket = summary_by_severity.setdefault(snapshot.severity, {
            "ticket_count": 0,
            "mtta_weighted_sum": 0,
            "mtta_ticket_count": 0,
            "mttr_weighted_sum": 0,
            "mttr_ticket_count": 0,
            "sla_breach_count": 0,
            "false_positive_count": 0,
            "escalation_count": 0,
            "analyst_workload": {},
        })
        bucket["ticket_count"] += snapshot.ticket_count
        bucket["sla_breach_count"] += snapshot.sla_breach_count
        bucket["false_positive_count"] += snapshot.false_positive_count
        bucket["escalation_count"] += snapshot.escalation_count
        if snapshot.mtta_seconds is not None:
            bucket["mtta_weighted_sum"] += snapshot.mtta_seconds * snapshot.ticket_count
            bucket["mtta_ticket_count"] += snapshot.ticket_count
        if snapshot.mttr_seconds is not None:
            bucket["mttr_weighted_sum"] += snapshot.mttr_seconds * snapshot.ticket_count
            bucket["mttr_ticket_count"] += snapshot.ticket_count
        for analyst, count in (snapshot.analyst_workload or {}).items():
            bucket["analyst_workload"][analyst] = bucket["analyst_workload"].get(analyst, 0) + count

    summary = []
    for sev, bucket in summary_by_severity.items():
        ticket_count = bucket["ticket_count"]
        summary.append({
            "severity": sev,
            "ticket_count": ticket_count,
            "mtta_seconds": (bucket["mtta_weighted_sum"] / bucket["mtta_ticket_count"]) if bucket["mtta_ticket_count"] else None,
            "mttr_seconds": (bucket["mttr_weighted_sum"] / bucket["mttr_ticket_count"]) if bucket["mttr_ticket_count"] else None,
            "sla_breach_pct": (bucket["sla_breach_count"] / ticket_count * 100) if ticket_count else None,
            "false_positive_pct": (bucket["false_positive_count"] / ticket_count * 100) if ticket_count else None,
            "escalation_pct": (bucket["escalation_count"] / ticket_count * 100) if ticket_count else None,
            "analyst_workload": bucket["analyst_workload"],
        })

    return {
        "start": start_date.isoformat(),
        "end": end_date.isoformat(),
        "daily": daily,
        "summary": summary,
    }
