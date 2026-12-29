import json
import os
from fastapi import APIRouter, Depends, HTTPException
from app.core.config import settings
from app.models.user import User
from app.api.deps import require_analyst_or_admin

router = APIRouter(prefix="/api/models", tags=["ML Models"])


@router.get("/performance")
def get_model_performance(current_user: User = Depends(require_analyst_or_admin)):
    registry_path = os.path.join(settings.ML_MODEL_DIR, "model_registry.json")
    if not os.path.exists(registry_path):
        raise HTTPException(status_code=404, detail="Model registry not found. Train models first.")
    with open(registry_path, "r", encoding="utf-8") as f:
        return json.load(f)
