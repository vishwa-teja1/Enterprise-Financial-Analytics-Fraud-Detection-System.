import os
import shutil
import uuid
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.core.config import settings
from app.database.session import get_db
from app.models.system import UploadedDataset
from app.models.user import User
from app.api.deps import require_admin, require_analyst_or_admin
from app.services.dataset_processor import process_uploaded_dataset
from app.services.audit import log_audit_event

router = APIRouter(prefix="/api/datasets", tags=["Datasets"])

UPLOAD_DIR = "uploads/datasets"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/upload")
def upload_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in (".csv", ".xlsx", ".xls"):
        raise HTTPException(status_code=400, detail="Only CSV and Excel (.xlsx, .xls) files are supported")

    safe_name = f"{uuid.uuid4().hex}_{os.path.basename(file.filename)}"
    file_path = os.path.join(UPLOAD_DIR, safe_name)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    size_mb = os.path.getsize(file_path) / (1024 * 1024)
    if size_mb > settings.MAX_UPLOAD_SIZE_MB:
        os.remove(file_path)
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.MAX_UPLOAD_SIZE_MB}MB limit")

    dataset = process_uploaded_dataset(file_path, file.filename, current_user.id, db)

    log_audit_event(
        db,
        action="DATASET_UPLOAD",
        user_id=current_user.id,
        resource_type="dataset",
        resource_id=dataset.id,
        result="Success" if dataset.status == "Completed" else "Failure",
        details=f"Uploaded {file.filename}: processed {dataset.processed_records}/{dataset.total_records}",
    )
    return {
        "id": dataset.id,
        "filename": dataset.filename,
        "status": dataset.status,
        "total_records": dataset.total_records,
        "processed_records": dataset.processed_records,
        "invalid_records": dataset.invalid_records,
        "duplicate_records": dataset.duplicate_records,
        "missing_values_count": dataset.missing_values_count,
        "summary": dataset.summary,
        "has_error_report": bool(dataset.error_report_path),
    }


@router.get("")
def list_datasets(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    datasets = db.query(UploadedDataset).filter(UploadedDataset.uploaded_by == current_user.id).order_by(UploadedDataset.uploaded_at.desc()).all()
    return datasets


@router.get("/{dataset_id}/status")
def get_dataset_status(
    dataset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    dataset = db.query(UploadedDataset).filter(
        UploadedDataset.id == dataset_id,
        UploadedDataset.uploaded_by == current_user.id,
    ).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return dataset


@router.get("/{dataset_id}/errors")
def download_error_report(
    dataset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    dataset = db.query(UploadedDataset).filter(
        UploadedDataset.id == dataset_id,
        UploadedDataset.uploaded_by == current_user.id,
    ).first()
    if not dataset or not dataset.error_report_path or not os.path.exists(dataset.error_report_path):
        raise HTTPException(status_code=404, detail="Error report not found")
    return FileResponse(
        dataset.error_report_path,
        media_type="text/csv",
        filename=f"dataset_{dataset_id}_errors.csv",
    )
