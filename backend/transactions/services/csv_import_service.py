import csv
import io
import logging
from pathlib import Path

from django.utils import timezone
from rest_framework import serializers

from ml.feature_engineering import RAW_FEATURES
from predictions.serializers import PredictionInputSerializer
from predictions.services.prediction_service import process_transaction
from transactions.models import ImportBatch

logger = logging.getLogger(__name__)

MAX_CSV_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB MVP limit
MAX_CSV_ROWS = 500  # 500 rows MVP limit
MAX_REJECTED_DETAILS = 100
REQUIRED_COLUMNS = list(RAW_FEATURES)


class CSVValidationError(Exception):
    """Raised when an uploaded CSV fails file-level or schema validation."""


def _normalize_row(raw_row):
    """Map CSV row keys and normalize optional actual_class / Class values."""
    normalized = {}
    for key, value in raw_row.items():
        if key is None:
            continue
        clean_key = key.strip()
        clean_value = value.strip() if isinstance(value, str) else value
        normalized[clean_key] = clean_value

    if "actual_class" not in normalized or normalized.get("actual_class") in ("", None):
        if "Class" in normalized and normalized["Class"] not in ("", None):
            try:
                normalized["actual_class"] = int(float(normalized["Class"]))
            except (ValueError, TypeError):
                normalized["actual_class"] = normalized["Class"]
        else:
            normalized.pop("actual_class", None)
    else:
        try:
            normalized["actual_class"] = int(float(normalized["actual_class"]))
        except (ValueError, TypeError):
            pass

    return normalized


def _format_validation_error(detail):
    """Convert DRF error structure into a compact human-readable string."""
    if isinstance(detail, dict):
        parts = []
        for field, msgs in detail.items():
            if isinstance(msgs, list):
                parts.append(f"{field}: {', '.join(str(m) for m in msgs)}")
            else:
                parts.append(f"{field}: {msgs}")
        return "; ".join(parts)
    if isinstance(detail, list):
        return "; ".join(str(item) for item in detail)
    return str(detail)


def parse_and_validate_csv(uploaded_file):
    """Validate file format, size, encoding, headers, and row count."""
    if uploaded_file is None:
        raise CSVValidationError("No CSV file was provided.")

    file_name = getattr(uploaded_file, "name", "") or ""
    if not file_name.lower().endswith(".csv"):
        raise CSVValidationError("Invalid file format. Only .csv files are accepted.")

    file_size = getattr(uploaded_file, "size", None)
    if file_size is None or file_size == 0:
        raise CSVValidationError("The uploaded CSV file is empty.")

    if file_size > MAX_CSV_SIZE_BYTES:
        raise CSVValidationError(
            f"File size exceeds the {MAX_CSV_SIZE_BYTES // (1024 * 1024)} MB limit."
        )

    uploaded_file.seek(0)
    raw_bytes = uploaded_file.read()
    try:
        decoded_text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise CSVValidationError(
            "Unable to decode CSV file as UTF-8."
        ) from exc

    reader = csv.DictReader(io.StringIO(decoded_text))
    if not reader.fieldnames:
        raise CSVValidationError("The CSV file has no header row.")

    cleaned_headers = [h.strip() for h in reader.fieldnames if h is not None]
    missing_columns = sorted(set(REQUIRED_COLUMNS) - set(cleaned_headers))
    if missing_columns:
        raise CSVValidationError(
            f"Missing required columns: {', '.join(missing_columns)}"
        )

    rows = []
    for row_index, raw_row in enumerate(reader, start=2):
        # Skip completely empty trailing lines
        if all(
            (v is None or (isinstance(v, str) and v.strip() == ""))
            for v in raw_row.values()
        ):
            continue
        rows.append((row_index, raw_row))
        if len(rows) > MAX_CSV_ROWS:
            raise CSVValidationError(
                f"CSV exceeds the maximum limit of {MAX_CSV_ROWS} rows per import."
            )

    if not rows:
        raise CSVValidationError("The CSV file contains headers but no data rows.")

    return Path(file_name).name, rows


def import_csv_transactions(uploaded_file, user):
    """Validate and process a CSV batch of transactions through the ML pipeline."""
    safe_file_name, rows = parse_and_validate_csv(uploaded_file)

    batch = ImportBatch.objects.create(
        file_name=safe_file_name,
        uploaded_by=user,
        total_rows=len(rows),
        status=ImportBatch.Status.PROCESSING,
    )

    processed_rows = 0
    rejected_rows = 0
    alerts_created = 0
    rejected_details = []

    for line_number, raw_row in rows:
        if None in raw_row:
            rejected_rows += 1
            if len(rejected_details) < MAX_REJECTED_DETAILS:
                rejected_details.append({
                    "row": line_number,
                    "error": "Row contains unexpected extra columns.",
                })
            continue

        normalized = _normalize_row(raw_row)
        serializer = PredictionInputSerializer(data=normalized)

        try:
            serializer.is_valid(raise_exception=True)
            prediction = process_transaction(
                data=serializer.validated_data,
                user=user,
                batch=batch,
            )
            processed_rows += 1
            if prediction.alert:
                alerts_created += 1
        except serializers.ValidationError as exc:
            rejected_rows += 1
            if len(rejected_details) < MAX_REJECTED_DETAILS:
                rejected_details.append({
                    "row": line_number,
                    "error": _format_validation_error(exc.detail),
                })
        except (ValueError, TypeError) as exc:
            rejected_rows += 1
            if len(rejected_details) < MAX_REJECTED_DETAILS:
                rejected_details.append({
                    "row": line_number,
                    "error": str(exc),
                })

    if processed_rows == 0 and rejected_rows > 0:
        batch.status = ImportBatch.Status.FAILED
        batch.error_message = "All rows failed validation."
    elif rejected_rows > 0:
        batch.status = ImportBatch.Status.PARTIAL
    else:
        batch.status = ImportBatch.Status.COMPLETED

    batch.processed_rows = processed_rows
    batch.rejected_rows = rejected_rows
    batch.alerts_created = alerts_created
    batch.rejected_details = rejected_details
    batch.completed_at = timezone.now()
    batch.save(
        update_fields=[
            "status",
            "processed_rows",
            "rejected_rows",
            "alerts_created",
            "rejected_details",
            "error_message",
            "completed_at",
        ]
    )

    logger.info(
        "CSV import finished: batch=%s status=%s total=%s processed=%s rejected=%s alerts=%s",
        batch.id,
        batch.status,
        batch.total_rows,
        processed_rows,
        rejected_rows,
        alerts_created,
    )

    return batch
