"""/api/v1 のルーター。ここに登録した API はすべて認証必須になる。"""

from fastapi import APIRouter, Depends

from app.api.v1 import analysis, me, records, stats, symptoms
from app.core.security import get_current_user_id

api_router = APIRouter(prefix="/api/v1", dependencies=[Depends(get_current_user_id)])
api_router.include_router(symptoms.router)
api_router.include_router(records.router)
api_router.include_router(stats.router)
api_router.include_router(analysis.router)
api_router.include_router(me.router)
