"""5-Pillar CMO Campaign Data Validation Engine.

Reuses the exact validation rules and scoring weights defined in
BHIV-Engineering-Exchange/bhiv-masterdb-ingestion-certification-service
(services/cmo_data_validation_service.py):
1. Schema Consistency (25%)
2. Completeness & Missing Records (25%)
3. Temporal Freshness & 48h SLA (20%)
4. Metric Integrity Boundaries (15%)
5. Duplicate Detection (15%)
"""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import re
from typing import Any, Dict, List, Optional

REQUIRED_FIELDS = [
    "campaign_id",
    "campaign_name",
    "channel",
    "impressions",
    "clicks",
    "conversions",
    "spend_usd",
    "revenue_usd",
    "roas",
    "cac",
    "attribution_model",
    "status",
    "start_date",
    "end_date",
    "last_updated_utc",
    "provenance_source",
]

ALLOWED_CHANNELS = {"search", "social", "email", "display", "affiliate", "video"}
ALLOWED_STATUSES = {"ACTIVE", "COMPLETED", "PAUSED", "SCHEDULED"}
ALLOWED_ATTRIBUTIONS = {"last_touch", "first_touch", "linear", "data_driven"}
CAMPAIGN_ID_REGEX = re.compile(r"^CMP-[0-9]{4}-[A-Z0-9]+-[0-9]{3,}$")


class CMORecordValidator:
    """Deterministic 5-pillar validator aligned with MASTERDB CMODataValidationService."""

    def __init__(self, max_freshness_hours: int = 48) -> None:
        self.max_freshness_hours = max_freshness_hours

    def validate_schema_consistency(self, records: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not isinstance(records, list) or not records:
            return {
                "score": 0.0,
                "status": "FAIL",
                "violation_count": 1,
                "violations": [{"error": "Records must be a non-empty list of dictionaries"}],
            }

        violations: List[Dict[str, Any]] = []
        for idx, row in enumerate(records):
            if not isinstance(row, dict):
                violations.append({"row_index": idx, "error": "Row is not an object/dictionary"})
                continue

            missing = [f for f in REQUIRED_FIELDS if f not in row]
            if missing:
                violations.append({"row_index": idx, "field": "missing_fields", "missing": missing})

            cid = row.get("campaign_id")
            if cid is not None and (not isinstance(cid, str) or not CAMPAIGN_ID_REGEX.match(cid)):
                violations.append({
                    "row_index": idx,
                    "field": "campaign_id",
                    "value": cid,
                    "error": "campaign_id must match regex ^CMP-[0-9]{4}-[A-Z0-9]+-[0-9]{3,}$",
                })

            for field, allowed in (
                ("channel", ALLOWED_CHANNELS),
                ("status", ALLOWED_STATUSES),
                ("attribution_model", ALLOWED_ATTRIBUTIONS),
            ):
                val = row.get(field)
                if val is not None and val not in allowed:
                    violations.append({
                        "row_index": idx,
                        "field": field,
                        "value": val,
                        "error": f"{field} must be one of {sorted(allowed)}",
                    })

            for int_f in ("impressions", "clicks", "conversions"):
                val = row.get(int_f)
                if val is not None and (not isinstance(val, int) or isinstance(val, bool)):
                    violations.append({
                        "row_index": idx,
                        "field": int_f,
                        "value": val,
                        "error": f"{int_f} must be integer",
                    })

            for float_f in ("spend_usd", "revenue_usd", "roas", "cac"):
                val = row.get(float_f)
                if val is not None and (not isinstance(val, (int, float)) or isinstance(val, bool)):
                    violations.append({
                        "row_index": idx,
                        "field": float_f,
                        "value": val,
                        "error": f"{float_f} must be float/number",
                    })

        total_rows = len(records)
        bad_rows = len({v.get("row_index") for v in violations if "row_index" in v})
        score = round(((total_rows - bad_rows) / total_rows) * 100.0, 2) if total_rows else 0.0
        return {
            "score": score,
            "status": "PASS" if not violations else "FAIL",
            "violation_count": len(violations),
            "violations": violations,
        }

    def validate_freshness(
        self, records: List[Dict[str, Any]], as_of_utc: Optional[datetime] = None
    ) -> Dict[str, Any]:
        now = as_of_utc or datetime.now(timezone.utc)
        violations: List[Dict[str, Any]] = []

        for idx, row in enumerate(records):
            timestamp_str = row.get("last_updated_utc") if isinstance(row, dict) else None
            cid = row.get("campaign_id") if isinstance(row, dict) else None
            if not timestamp_str or not isinstance(timestamp_str, str):
                violations.append({"row_index": idx, "campaign_id": cid, "error": "Missing or invalid timestamp string"})
                continue

            try:
                dt = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
            except Exception as exc:
                violations.append({"row_index": idx, "campaign_id": cid, "error": f"Invalid ISO 8601 timestamp: {exc}"})
                continue

            if dt > now + timedelta(minutes=5):
                violations.append({
                    "row_index": idx,
                    "campaign_id": cid,
                    "timestamp": timestamp_str,
                    "error": "Timestamp is in the future",
                })
                continue

            age_hours = (now - dt).total_seconds() / 3600.0
            if age_hours > self.max_freshness_hours:
                violations.append({
                    "row_index": idx,
                    "campaign_id": cid,
                    "timestamp": timestamp_str,
                    "age_hours": round(age_hours, 1),
                    "max_freshness_hours": self.max_freshness_hours,
                    "error": f"Data stale: record age {round(age_hours, 1)}h exceeds SLA threshold {self.max_freshness_hours}h",
                })

        total = len(records)
        score = round(((total - len(violations)) / total) * 100.0, 2) if total else 0.0
        return {
            "score": score,
            "status": "PASS" if not violations else "FAIL",
            "max_freshness_hours_sla": self.max_freshness_hours,
            "stale_record_count": len(violations),
            "violations": violations,
        }

    def validate_duplicates(self, records: List[Dict[str, Any]]) -> Dict[str, Any]:
        seen_ids = set()
        duplicate_ids = set()
        seen_row_hashes = set()
        duplicate_rows = 0

        for row in records:
            cid = row.get("campaign_id") if isinstance(row, dict) else None
            if cid:
                if cid in seen_ids:
                    duplicate_ids.add(cid)
                seen_ids.add(cid)

            row_repr = json.dumps(row, sort_keys=True, default=str)
            row_hash = hashlib.sha256(row_repr.encode()).hexdigest()
            if row_hash in seen_row_hashes:
                duplicate_rows += 1
            seen_row_hashes.add(row_hash)

        total = len(records)
        duplicate_count = len(duplicate_ids) + duplicate_rows
        dup_pct = round((duplicate_count / total) * 100.0, 2) if total else 0.0
        score = max(0.0, 100.0 - dup_pct * 2) if total else 0.0
        return {
            "score": round(score, 2),
            "status": "PASS" if total > 0 and duplicate_count == 0 else "FAIL",
            "duplicate_campaign_id_count": len(duplicate_ids),
            "duplicate_campaign_ids": sorted(duplicate_ids),
            "duplicate_row_count": duplicate_rows,
            "duplicate_percentage": dup_pct,
        }

    def validate_completeness(self, records: List[Dict[str, Any]]) -> Dict[str, Any]:
        total_cells = len(records) * len(REQUIRED_FIELDS)
        missing_cells = 0
        missing_by_field: Dict[str, int] = {f: 0 for f in REQUIRED_FIELDS}
        violating_rows: List[Dict[str, Any]] = []

        for idx, row in enumerate(records):
            if not isinstance(row, dict):
                missing_cells += len(REQUIRED_FIELDS)
                violating_rows.append({"row_index": idx, "campaign_id": None, "missing_fields": REQUIRED_FIELDS})
                continue
            row_missing = []
            for field in REQUIRED_FIELDS:
                val = row.get(field)
                if val is None or (isinstance(val, str) and not val.strip()):
                    missing_cells += 1
                    missing_by_field[field] += 1
                    row_missing.append(field)
            if row_missing:
                violating_rows.append({
                    "row_index": idx,
                    "campaign_id": row.get("campaign_id"),
                    "missing_fields": row_missing,
                })

        completeness_pct = round(((total_cells - missing_cells) / total_cells) * 100.0, 2) if total_cells else 0.0
        return {
            "score": completeness_pct,
            "status": "PASS" if total_cells > 0 and missing_cells == 0 else "FAIL",
            "total_cells": total_cells,
            "missing_cells": missing_cells,
            "missing_by_field": {k: v for k, v in missing_by_field.items() if v > 0},
            "violating_row_count": len(violating_rows),
            "violating_rows": violating_rows,
        }

    def validate_integrity_boundaries(self, records: List[Dict[str, Any]]) -> Dict[str, Any]:
        violations: List[Dict[str, Any]] = []
        for idx, row in enumerate(records):
            if not isinstance(row, dict):
                continue
            imp = row.get("impressions")
            clicks = row.get("clicks")
            conv = row.get("conversions")
            spend = row.get("spend_usd")
            rev = row.get("revenue_usd")
            roas = row.get("roas")
            cid = row.get("campaign_id", f"row_{idx}")

            for name, val in (("impressions", imp), ("clicks", clicks), ("conversions", conv), ("spend_usd", spend), ("revenue_usd", rev)):
                if isinstance(val, (int, float)) and not isinstance(val, bool) and val < 0:
                    violations.append({"row_index": idx, "campaign_id": cid, "error": f"{name} ({val}) cannot be negative"})

            if isinstance(imp, (int, float)) and isinstance(clicks, (int, float)) and clicks > imp:
                violations.append({"row_index": idx, "campaign_id": cid, "error": f"clicks ({clicks}) cannot exceed impressions ({imp})"})

            if isinstance(clicks, (int, float)) and isinstance(conv, (int, float)) and conv > clicks:
                violations.append({"row_index": idx, "campaign_id": cid, "error": f"conversions ({conv}) cannot exceed clicks ({clicks})"})

            if (
                isinstance(spend, (int, float))
                and isinstance(rev, (int, float))
                and isinstance(roas, (int, float))
                and spend > 0
            ):
                expected_roas = round(rev / spend, 2)
                if abs(roas - expected_roas) > 0.1:
                    violations.append({
                        "row_index": idx,
                        "campaign_id": cid,
                        "error": f"Declared ROAS ({roas}) does not reconcile with revenue/spend ({expected_roas})",
                    })

        total = len(records)
        bad_rows = len({v.get("row_index") for v in violations if "row_index" in v})
        score = round(((total - bad_rows) / total) * 100.0, 2) if total else 0.0
        return {
            "score": score,
            "status": "PASS" if total > 0 and not violations else "FAIL",
            "violation_count": len(violations),
            "violations": violations,
        }

    def validate_slice(
        self,
        records: List[Dict[str, Any]],
        *,
        metadata: Optional[Dict[str, Any]] = None,
        as_of_utc: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """Run all 5 validation pillars and compute weighted certification status."""
        ref_time = as_of_utc or datetime.now(timezone.utc)
        schema_res = self.validate_schema_consistency(records)
        freshness_res = self.validate_freshness(records, as_of_utc=ref_time)
        duplicates_res = self.validate_duplicates(records)
        completeness_res = self.validate_completeness(records)
        integrity_res = self.validate_integrity_boundaries(records)

        composite_score = round(
            schema_res["score"] * 0.25
            + completeness_res["score"] * 0.25
            + freshness_res["score"] * 0.20
            + integrity_res["score"] * 0.15
            + duplicates_res["score"] * 0.15,
            2,
        )

        risk_flags: List[str] = []
        if schema_res["status"] != "PASS":
            risk_flags.append("SCHEMA_NON_CONFORMANCE")
        if freshness_res["status"] != "PASS":
            risk_flags.append("TEMPORAL_STALENESS_DETECTED")
        if duplicates_res["status"] != "PASS":
            risk_flags.append("DUPLICATE_RECORDS_DETECTED")
        if completeness_res["status"] != "PASS":
            risk_flags.append("MISSING_MANDATORY_FIELDS")
        if integrity_res["status"] != "PASS":
            risk_flags.append("METRIC_INTEGRITY_BOUNDARY_VIOLATION")

        if composite_score >= 95.0 and not risk_flags:
            classification = "TRUSTED"
            certification_status = "CERTIFIED"
        elif composite_score >= 80.0:
            classification = "RELIABLE"
            certification_status = "CONDITIONAL_APPROVAL"
        else:
            classification = "REJECTED"
            certification_status = "REJECTED"

        return {
            "validation_timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "schema_alignment": "MASTERDB_CMODataValidationService",
            "composite_integrity_score": composite_score,
            "classification": classification,
            "certification_status": certification_status,
            "risk_flags": risk_flags,
            "total_records_analyzed": len(records),
            "pillars": {
                "schema_consistency": schema_res,
                "freshness_and_staleness": freshness_res,
                "duplicate_detection": duplicates_res,
                "completeness_and_missing_records": completeness_res,
                "metric_integrity_boundaries": integrity_res,
            },
            "metadata": metadata or {},
        }
