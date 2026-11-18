from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.repositories.symptoms import list_symptoms
from app.schemas.symptom import SymptomListOut, SymptomOut

router = APIRouter(prefix="/symptoms", tags=["symptoms"])


@router.get("", response_model=SymptomListOut)
def get_symptoms(db: Session = Depends(get_db)) -> SymptomListOut:
    """症状マスタを表示順で返す。"""
    items = [SymptomOut.model_validate(symptom) for symptom in list_symptoms(db)]
    return SymptomListOut(items=items)
