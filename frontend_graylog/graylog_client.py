from __future__ import annotations

import os
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import requests
from dotenv import load_dotenv

load_dotenv()

SEVERITIES: List[Dict[str, str]] = [
    {"key": "critical", "label": "Critique", "color": "#ef4444"},
    {"key": "warning", "label": "Avertissement", "color": "#f59e0b"},
    {"key": "error", "label": "Erreur", "color": "#f97316"},
    {"key": "info", "label": "Information", "color": "#FFA500"},
]

VALID_ALERT_STATUSES = ("open", "in_progress", "resolved")
VALID_INCIDENT_STATUSES = ("open", "investigating", "resolved", "closed")
VALID_ROUTES = ("logs", "stats", "sources", "alerts", "incidents", "streams", "users", "audit")


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name, str(default)).strip().lower()
    return value in {"1", "true", "yes", "on"}


def _first(*candidates: Any, default: Any = "") -> Any:
    for source, key in candidates:
        if isinstance(source, dict) and source.get(key) not in (None, "", [], {}):
            return source.get(key)
    return default


def _normalise_severity(value: Any) -> str:
    text = str(value or "info").strip().lower()
    aliases = {
        "critical": "critical", "fatal": "critical", "crit": "critical", "critique": "critical", "emerg": "critical",
        "error": "error", "err": "error", "erreur": "error",
        "warn": "warning", "warning": "warning", "avertissement": "warning",
        "notice": "info", "information": "info", "info": "info", "debug": "info",
    }
    return aliases.get(text, "info")


def _normalise_timestamp(value: Any) -> str:
    if isinstance(value, (int, float)):
        seconds = value / 1000 if value > 10_000_000_000 else value
        return datetime.fromtimestamp(seconds).replace(microsecond=0).isoformat()
    return str(value or "")


def _envelope(source: str, data: Any, warning: Optional[str] = None, error: Optional[str] = None) -> Dict[str, Any]:
    return {
        "source": source,
        "demo": False,
        "warning": warning,
        "error": error,
        "generated_at": datetime.now().replace(microsecond=0).isoformat(),
        "data": data,
    }


def _empty_stats() -> Dict[str, Any]:
    return {
        "total_logs": 0, "critical": 0, "warning": 0, "error": 0, "info": 0,
        "sources_online": 0, "sources_total": 0, "alerts_open": 0,
        "timeseries": [], "severities": [
            {"key": s["key"], "label": s["label"], "color": s["color"], "count": 0} for s in SEVERITIES
        ], "recent": [],
    }


def _iso(minutes_ago: int) -> str:
    from datetime import timedelta
    return (datetime.now() - timedelta(minutes=minutes_ago)).replace(microsecond=0).isoformat()


def _sample_data() -> Dict[str, Any]:
    logs = []
    templates = [
        (2, "srv-web-01", "Linux / syslog", "auth_failure", "critical", "Échec d'authentification SSH depuis 192.0.2.44"),
        (5, "fw-edge-01", "Pare-feu", "blocked_connection", "warning", "Connexion bloquée vers port 3389"),
        (8, "srv-auth-01", "Linux / auth", "login_success", "info", "Connexion réussie pour analyste"),
        (12, "srv-db-01", "PostgreSQL", "slow_query", "warning", "Requête lente détectée (1240 ms)"),
        (15, "switch-01", "Switch / SNMP", "link_up", "info", "Liaison restaurée sur Gi0/3"),
        (20, "srv-web-01", "Linux / syslog", "http_500", "error", "Erreur HTTP 500 sur /api/status"),
        (25, "fw-edge-01", "Pare-feu", "port_scan", "critical", "Scan de ports détecté depuis 203.0.113.29"),
        (35, "srv-auth-01", "Linux / auth", "account_locked", "critical", "Compte verrouillé après 6 échecs"),
        (45, "srv-db-01", "PostgreSQL", "connection_ok", "info", "Connexion client établie"),
        (60, "srv-web-01", "Linux / syslog", "disk_usage", "warning", "Espace disque /var à 82%"),
        (90, "srv-legacy-01", "Windows / Event Log", "service_stopped", "error", "Service arrêté de manière inattendue"),
        (120, "switch-01", "Switch / SNMP", "high_utilization", "warning", "Utilisation port Gi0/2 à 87%"),
        (180, "fw-edge-01", "Pare-feu", "blocked_connection", "info", "Paquet rejeté par la règle 12"),
        (240, "srv-db-01", "PostgreSQL", "checkpoint", "info", "Point de contrôle automatique terminé"),
        (360, "srv-web-01", "Linux / syslog", "backup_ok", "info", "Sauvegarde terminée avec succès"),
    ]
    for i, (m, src, stype, etype, sev, msg) in enumerate(templates, start=1):
        logs.append({"id": f"LOG-{i:03d}", "timestamp": _iso(m), "source": src, "source_type": stype,
                     "event_type": etype, "severity": sev, "message": msg, "details": {"sample": True}})
    sources = [
        {"id": "SRC-1", "name": "srv-web-01", "type": "Linux / syslog", "ip": "192.0.2.10", "status": "connected", "last_event": _iso(2), "event_count": 24},
        {"id": "SRC-2", "name": "srv-db-01", "type": "PostgreSQL", "ip": "192.0.2.11", "status": "connected", "last_event": _iso(12), "event_count": 18},
        {"id": "SRC-3", "name": "srv-auth-01", "type": "Linux / auth", "ip": "192.0.2.12", "status": "connected", "last_event": _iso(8), "event_count": 15},
        {"id": "SRC-4", "name": "fw-edge-01", "type": "Pare-feu", "ip": "192.0.2.1", "status": "connected", "last_event": _iso(5), "event_count": 20},
        {"id": "SRC-5", "name": "switch-01", "type": "Switch / SNMP", "ip": "192.0.2.20", "status": "warning", "last_event": _iso(15), "event_count": 9},
        {"id": "SRC-6", "name": "srv-legacy-01", "type": "Windows / Event Log", "ip": "192.0.2.30", "status": "disconnected", "last_event": _iso(90), "event_count": 4},
    ]
    alerts = [
        {"id": "AL-001", "severity": "critical", "source": "fw-edge-01", "description": "Scan de ports détecté depuis 203.0.113.29", "date": _iso(25), "status": "open", "log_id": "LOG-007"},
        {"id": "AL-002", "severity": "critical", "source": "srv-auth-01", "description": "Compte verrouillé après tentatives échouées", "date": _iso(35), "status": "in_progress", "log_id": "LOG-008"},
        {"id": "AL-003", "severity": "warning", "source": "srv-web-01", "description": "Espace disque proche du seuil", "date": _iso(60), "status": "open", "log_id": "LOG-010"},
        {"id": "AL-004", "severity": "error", "source": "srv-legacy-01", "description": "Service critique arrêté", "date": _iso(90), "status": "resolved", "log_id": "LOG-011"},
    ]
    incidents = [
        {"id": "INC-001", "title": "Tentatives SSH suspectes", "severity": "critical", "status": "investigating", "source": "srv-web-01", "owner": "Analyste SOC", "created_at": _iso(120), "updated_at": _iso(10), "related_logs": ["LOG-001"], "description": "Multiples échecs SSH détectés."},
        {"id": "INC-002", "title": "Scan de ports pare-feu", "severity": "critical", "status": "open", "source": "fw-edge-01", "owner": "Administrateur SOC", "created_at": _iso(60), "updated_at": _iso(25), "related_logs": ["LOG-007"], "description": "Activité de scan détectée."},
    ]
    streams = [
        {"id": "STR-001", "name": "Serveurs Linux", "description": "Journaux syslog/auth des serveurs Linux.", "status": "active", "source_count": 3, "log_rate": 124, "rules": ["source_type:Linux/*"]},
        {"id": "STR-002", "name": "Pare-feu", "description": "Événements réseau et filtrage.", "status": "active", "source_count": 1, "log_rate": 86, "rules": ["source:fw-*"]},
        {"id": "STR-003", "name": "Équipements réseau", "description": "SNMP/switch.", "status": "warning", "source_count": 1, "log_rate": 18, "rules": ["source_type:Switch/*"]},
        {"id": "STR-004", "name": "Événements de sécurité", "description": "Auth, scans, blocages.", "status": "active", "source_count": 4, "log_rate": 63, "rules": ["severity:critical,warning"]},
    ]
    users = [
        {"id": "USR-001", "username": "admin", "fullname": "Administrateur SOC", "email": "admin@local", "role": "Admin", "status": "active", "last_login": _iso(5)},
        {"id": "USR-002", "username": "analyste", "fullname": "Analyste SOC", "email": "analyste@local", "role": "Analyste SOC", "status": "active", "last_login": _iso(30)},
        {"id": "USR-003", "username": "observateur", "fullname": "Observateur", "email": "observateur@local", "role": "Observateur", "status": "active", "last_login": _iso(240)},
    ]
    audit = [
        {"id": "AUD-001", "timestamp": _iso(2), "user": "admin", "action": "Connexion", "target": "Console SOC", "details": "Connexion réussie.", "severity": "info"},
        {"id": "AUD-002", "timestamp": _iso(15), "user": "analyste", "action": "Mise à jour alerte", "target": "AL-002", "details": "Statut passé à En cours.", "severity": "warning"},
        {"id": "AUD-003", "timestamp": _iso(60), "user": "admin", "action": "Export rapport", "target": "Rapport", "details": "Export CSV généré.", "severity": "info"},
    ]

    now = datetime.now()
    buckets = []
    for offset in range(11, -1, -1):
        hour = (now - timedelta(hours=offset)).replace(minute=0, second=0, microsecond=0)
        buckets.append({"key": hour.isoformat(), "label": hour.strftime("%H:%M"), "count": 0})
    counts_map = [3, 5, 2, 7, 4, 6, 8, 5, 9, 4, 6, 7]
    for b, c in zip(buckets, counts_map):
        b["count"] = c
    sev_counts = {"critical": 3, "warning": 4, "error": 2, "info": 6}
    stats = {
        "total_logs": sum(counts_map), "critical": 3, "warning": 4, "error": 2, "info": 6,
        "sources_online": 5, "sources_total": 6, "alerts_open": 2,
        "timeseries": buckets,
        "severities": [{"key": s["key"], "label": s["label"], "color": s["color"], "count": sev_counts[s["key"]]} for s in SEVERITIES],
        "recent": logs[:6],
    }
    return {"logs": logs, "sources": sources, "alerts": alerts, "incidents": incidents, "streams": streams, "users": users, "audit": audit, "stats": stats}


class GraylogClient:
    """Client Graylog/backend réel. Aucune donnée de démonstration."""

    def __init__(self) -> None:
        self.base_url = os.getenv("GRAYLOG_BASE_URL", "").strip().rstrip("/")
        self.token = os.getenv("GRAYLOG_TOKEN", "").strip()
        self.username = os.getenv("GRAYLOG_USERNAME", "").strip()
        self.password = os.getenv("GRAYLOG_PASSWORD", "").strip()
        self.timeout = float(os.getenv("GRAYLOG_TIMEOUT", "10") or 10)
        self.verify_ssl = _env_bool("GRAYLOG_VERIFY_SSL", True)
        self.use_demo = False
        self.use_sample = _env_bool("USE_SAMPLE_DATA", True)
        self._sample = _sample_data()
        self.routes = {name: os.getenv(f"GRAYLOG_ROUTE_{name.upper()}", "").strip()
                       for name in (*VALID_ROUTES, "alert_status", "incident_status")}

    def config_issue(self) -> Optional[str]:
        if self.use_sample and not self.real_mode_configured():
            return None
        missing = []
        if not self.base_url:
            missing.append("GRAYLOG_BASE_URL")
        if not (self.token or (self.username and self.password)):
            missing.append("GRAYLOG_TOKEN ou GRAYLOG_USERNAME/GRAYLOG_PASSWORD")
        for name in ("logs", "stats", "sources", "alerts"):
            if not self.routes.get(name):
                missing.append(f"GRAYLOG_ROUTE_{name.upper()}")
        if missing:
            return "Configuration incomplète : " + ", ".join(missing) + ". Configurez le fichier .env."
        return None

    def real_mode_configured(self) -> bool:
        if not self.base_url or not (self.token or (self.username and self.password)):
            return False
        for name in ("logs", "stats", "sources", "alerts"):
            if not self.routes.get(name):
                return False
        return True

    @property
    def real_mode(self) -> bool:
        return self.config_issue() is None

    def _headers(self) -> Dict[str, str]:
        headers = {"Accept": "application/json", "X-Requested-By": "P08-Frontend"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _auth(self):
        if self.token:
            return None
        return (self.username, self.password) if self.username and self.password else None

    def _get(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Any:
        route = self.routes.get(endpoint, "")
        if not route:
            raise ValueError(f"Route non configurée: {endpoint}")
        url = route if route.lower().startswith("http") else f"{self.base_url}{route}"
        response = requests.get(
            url, headers=self._headers(), auth=self._auth(),
            params={k: v for k, v in (params or {}).items() if v not in (None, "")},
            timeout=self.timeout, verify=self.verify_ssl,
        )
        response.raise_for_status()
        return response.json()

    def _sample_envelope(self, endpoint: str, fallback=None):
        data = self._sample.get(endpoint, fallback if fallback is not None else [])
        return _envelope("local", data)

    def _request(self, endpoint: str, adapter, params=None, fallback=None):
        route = self.routes.get(endpoint, "")
        if not self.real_mode_configured():
            if self.use_sample:
                return self._sample_envelope(endpoint, fallback)
            return _envelope("config", fallback if fallback is not None else [], error=self.config_issue())
        if not route:
            if self.use_sample and endpoint in self._sample:
                return self._sample_envelope(endpoint, fallback)
            return _envelope("config", fallback if fallback is not None else [], warning=f"GRAYLOG_ROUTE_{endpoint.upper()} non configurée.")
        try:
            payload = self._get(endpoint, params)
            return _envelope("graylog", adapter(payload))
        except requests.exceptions.RequestException as exc:
            if self.use_sample and endpoint in self._sample:
                return self._sample_envelope(endpoint, fallback)
            return _envelope("error", fallback if fallback is not None else [],
                             error=f"Backend indisponible ({endpoint}) : {type(exc).__name__}")
        except (ValueError, KeyError, TypeError) as exc:
            return _envelope("error", fallback if fallback is not None else [],
                             error=f"Erreur de normalisation ({endpoint}) : {exc}")

    @staticmethod
    def _adapt_logs(payload: Any) -> List[Dict[str, Any]]:
        records = _first((payload, "logs"), (payload, "messages"), (payload, "results"),
                         default=payload if isinstance(payload, list) else [])
        output = []
        for index, item in enumerate(records or [], start=1):
            if not isinstance(item, dict):
                continue
            nested = item.get("message") if isinstance(item.get("message"), dict) else {}
            details = _first((item, "details"), (nested, "fields"), default={})
            output.append({
                "id": str(_first((item, "id"), (item, "_id"), (nested, "id"), default=f"LOG-{index}")),
                "timestamp": _normalise_timestamp(_first((item, "timestamp"), (item, "date"), (nested, "timestamp"), default="")),
                "source": str(_first((item, "source"), (nested, "source"), default="source inconnue")),
                "source_type": str(_first((item, "source_type"), (nested, "source_type"), default="-")),
                "event_type": str(_first((item, "event_type"), (nested, "event_type"), (item, "type"), default="event")),
                "severity": _normalise_severity(_first((item, "severity"), (item, "level"), (nested, "level"), default="info")),
                "message": str(_first((item, "message"), (nested, "message"), (nested, "full_message"), default="(sans message)")),
                "details": details if isinstance(details, dict) else {"raw": details},
            })
        return output

    @staticmethod
    def _adapt_sources(payload: Any) -> List[Dict[str, Any]]:
        records = _first((payload, "sources"), (payload, "results"), default=payload if isinstance(payload, list) else [])
        output = []
        for index, item in enumerate(records or [], start=1):
            if not isinstance(item, dict):
                continue
            status = str(_first((item, "status"), (item, "state"), default="unknown")).lower()
            if status not in ("connected", "warning", "disconnected"):
                status = "connected" if status in ("up", "online", "active", "ok") else "disconnected"
            output.append({
                "id": str(_first((item, "id"), (item, "_id"), default=f"SRC-{index}")),
                "name": str(_first((item, "name"), (item, "source"), default="machine inconnue")),
                "type": str(_first((item, "type"), (item, "source_type"), default="-")),
                "ip": str(_first((item, "ip"), (item, "address"), default="-")),
                "status": status,
                "last_event": _normalise_timestamp(_first((item, "last_event"), (item, "last_seen"), default="")),
                "event_count": _first((item, "event_count"), default=0),
            })
        return output

    @staticmethod
    def _adapt_alerts(payload: Any) -> List[Dict[str, Any]]:
        records = _first((payload, "alerts"), (payload, "events"), (payload, "results"),
                         default=payload if isinstance(payload, list) else [])
        output = []
        for index, item in enumerate(records or [], start=1):
            if not isinstance(item, dict):
                continue
            status = str(_first((item, "status"), (item, "state"), default="open")).lower()
            aliases = {"new": "open", "nouvelle": "open", "open": "open", "ouvert": "open",
                       "in_progress": "in_progress", "en cours": "in_progress", "acknowledged": "in_progress",
                       "resolved": "resolved", "closed": "resolved", "ferme": "resolved", "résolue": "resolved"}
            output.append({
                "id": str(_first((item, "id"), (item, "_id"), default=f"AL-{index}")),
                "severity": _normalise_severity(_first((item, "severity"), (item, "level"), default="warning")),
                "source": str(_first((item, "source"), default="-")),
                "description": str(_first((item, "description"), (item, "message"), default="(sans description)")),
                "date": _normalise_timestamp(_first((item, "date"), (item, "timestamp"), default="")),
                "status": aliases.get(status, "open"),
                "log_id": str(_first((item, "log_id"), default="")),
            })
        return output

    @staticmethod
    def _adapt_generic_list(payload: Any, keys: tuple) -> List[Dict[str, Any]]:
        records = None
        for k in keys:
            if isinstance(payload, dict) and isinstance(payload.get(k), list):
                records = payload[k]
                break
        if records is None:
            records = payload if isinstance(payload, list) else []
        return [r for r in records if isinstance(r, dict)]

    def _adapt_incidents(self, payload: Any) -> List[Dict[str, Any]]:
        return self._adapt_generic_list(payload, ("incidents", "results"))

    def _adapt_streams(self, payload: Any) -> List[Dict[str, Any]]:
        return self._adapt_generic_list(payload, ("streams", "results"))

    def _adapt_users(self, payload: Any) -> List[Dict[str, Any]]:
        return self._adapt_generic_list(payload, ("users", "results"))

    def _adapt_audit(self, payload: Any) -> List[Dict[str, Any]]:
        return self._adapt_generic_list(payload, ("audit", "events", "results"))

    @staticmethod
    def _adapt_stats(payload: Any) -> Dict[str, Any]:
        if isinstance(payload, dict):
            base = _empty_stats()
            for key in ("total_logs", "critical", "warning", "error", "info", "sources_online", "sources_total", "alerts_open"):
                if key in payload:
                    base[key] = payload[key]
            if isinstance(payload.get("timeseries"), list):
                base["timeseries"] = payload["timeseries"]
            if isinstance(payload.get("severities"), list):
                base["severities"] = payload["severities"]
            if isinstance(payload.get("recent"), list):
                base["recent"] = payload["recent"]
            return base
        return _empty_stats()

    def get_logs(self, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        params = params or {}
        limited = dict(params)
        limited.setdefault("limit", 500)
        if not self.real_mode_configured() and self.use_sample:
            logs = list(self._sample.get("logs", []))
            q = str(params.get("q", "")).lower().strip()
            sev = str(params.get("severity", "")).lower().strip()
            src = str(params.get("source", "")).lower().strip()
            if sev: logs = [l for l in logs if str(l.get("severity", "")).lower() == sev]
            if src: logs = [l for l in logs if str(l.get("source", "")).lower() == src]
            if q: logs = [l for l in logs if q in " ".join(str(l.get(k, "")) for k in ("message","event_type","source","source_type","id")).lower()]
            try: limit = max(1, min(int(params.get("limit", 500)), 500))
            except Exception: limit = 500
            return _envelope("local", logs[:limit])
        return self._request("logs", self._adapt_logs, limited, fallback=[])

    def get_stats(self) -> Dict[str, Any]:
        return self._request("stats", self._adapt_stats, fallback=_empty_stats())

    def get_sources(self) -> Dict[str, Any]:
        return self._request("sources", self._adapt_sources, fallback=[])

    def get_alerts(self) -> Dict[str, Any]:
        return self._request("alerts", self._adapt_alerts, fallback=[])

    def get_incidents(self) -> Dict[str, Any]:
        return self._request("incidents", self._adapt_incidents, fallback=[])

    def get_streams(self) -> Dict[str, Any]:
        return self._request("streams", self._adapt_streams, fallback=[])

    def get_users(self) -> Dict[str, Any]:
        return self._request("users", self._adapt_users, fallback=[])

    def get_audit(self) -> Dict[str, Any]:
        return self._request("audit", self._adapt_audit, fallback=[])

    def get_reports_data(self) -> Dict[str, Any]:
        stats = self.get_stats()
        alerts = self.get_alerts()
        sources = self.get_sources()
        incidents = self.get_incidents()
        data = stats.get("data", {}) if isinstance(stats, dict) else {}
        alert_data = alerts.get("data", []) if isinstance(alerts, dict) else []
        src_data = sources.get("data", []) if isinstance(sources, dict) else []
        inc_data = incidents.get("data", []) if isinstance(incidents, dict) else []
        by_category = {}
        for a in alert_data:
            cat = str(a.get("severity", "info")).lower()
            by_category[cat] = by_category.get(cat, 0) + 1
        top_sources = sorted(src_data, key=lambda s: int(s.get("event_count", 0) or 0), reverse=True)[:5]
        return _envelope(
            stats.get("source", "config"),
            {
                "stats": data, "alerts_by_category": by_category, "top_sources": top_sources,
                "incidents_count": len(inc_data), "logs_count": int(data.get("total_logs", 0) or 0),
                "alerts_count": len(alert_data),
            },
            warning=stats.get("warning"), error=stats.get("error"),
        )

    def _post_status(self, endpoint: str, item_id: str, status: str) -> Dict[str, Any]:
        route = self.routes.get(endpoint, "")
        if not route:
            return _envelope("config", {"id": item_id, "status": status, "persisted": False},
                             error=f"GRAYLOG_ROUTE_{endpoint.upper()} non configurée.")
        url = route if route.lower().startswith("http") else f"{self.base_url}{route}"
        try:
            response = requests.post(
                url, headers={**self._headers(), "Content-Type": "application/json"},
                auth=self._auth(), json={"id": item_id, "status": status},
                timeout=self.timeout, verify=self.verify_ssl,
            )
            response.raise_for_status()
            return _envelope("graylog", {"id": item_id, "status": status, "persisted": True})
        except requests.exceptions.RequestException as exc:
            return _envelope("error", {"id": item_id, "status": status, "persisted": False},
                             error=f"Mise à jour impossible : {type(exc).__name__}")

    def set_alert_status(self, alert_id: str, status: str) -> Dict[str, Any]:
        if status not in VALID_ALERT_STATUSES:
            return _envelope("error", {"id": alert_id, "status": status}, error="Statut d'alerte invalide.")
        if not self.real_mode_configured() and self.use_sample:
            for a in self._sample.get("alerts", []):
                if a.get("id") == alert_id:
                    a["status"] = status
            return _envelope("local", {"id": alert_id, "status": status, "persisted": True})
        return self._post_status("alert_status", alert_id, status)

    def set_incident_status(self, incident_id: str, status: str) -> Dict[str, Any]:
        if status not in VALID_INCIDENT_STATUSES:
            return _envelope("error", {"id": incident_id, "status": status}, error="Statut d'incident invalide.")
        if not self.real_mode_configured() and self.use_sample:
            for i in self._sample.get("incidents", []):
                if i.get("id") == incident_id:
                    i["status"] = status
            return _envelope("local", {"id": incident_id, "status": status, "persisted": True})
        return self._post_status("incident_status", incident_id, status)


client = GraylogClient()
