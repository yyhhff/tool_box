"""
第二 WorkBuddy 实例（双开）API 路由
"""
from fastapi import APIRouter, HTTPException

from services import second_instance_service as svc
from services import session_sync_service as sync

router = APIRouter(prefix="/api/second-instance", tags=["双开管理"])


@router.get("/status")
async def get_status():
    """查询第二实例是否在运行。"""
    try:
        return {"success": True, "data": svc.status()}
    except svc.SecondInstanceError as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/start")
async def start_instance():
    """启动隔离的第二 WorkBuddy 窗口（幂等）。"""
    try:
        return {"success": True, "data": svc.start()}
    except svc.SecondInstanceError as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/stop")
async def stop_instance():
    """精确终止第二实例进程（不误杀主窗口；幂等）。"""
    try:
        return {"success": True, "data": svc.stop()}
    except svc.SecondInstanceError as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/sync-tasks")
async def sync_tasks():
    """双向同步两实例的 local 会话列表（user_id='' 共享可见）。"""
    result = sync.sync_now()
    if not result.get("ok"):
        raise HTTPException(status_code=500, detail=result.get("error", "同步失败"))
    return {"success": True, "data": result}

