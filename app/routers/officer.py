from fastapi import APIRouter, Depends, HTTPException, status, Form
from sqlalchemy.orm import Session
from typing import List
from ..database import get_db
from .. import schemas, auth, models
from ..crud import officer as crud_officer
from starlette.responses import RedirectResponse

router = APIRouter(prefix="/officers", tags=["Officers"])

# 1. 근무자 등록
@router.post("/add")
def add_officer(
    name: str = Form(...),
    rank: str = Form(...),
    group_id: int = Form(...),
    weekday_order: int = Form(...),
    weekend_order: int = Form(...),
    db: Session = Depends(get_db),
    current_user: schemas.User = Depends(auth.get_current_user)
):
    # 1. 관리자 권한 확인
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="관리자 권한이 필요합니다.")
        
    # 2. 중복 순번 체크 (기존 로직 유지)
    existing_order = db.query(models.Officer).filter(
        (models.Officer.group_id == group_id) &  
        (
            (models.Officer.weekend_order == weekend_order) |
            (models.Officer.weekday_order == weekday_order)
        )
    ).first()
    
    if existing_order:
        raise HTTPException(status_code=400, detail="이미 존재하는 순번입니다.")

    # 3. 객체 생성 및 저장
    # (주의: crud_officer.create_officer가 모델 객체를 받는지 확인 필요)
    # 직접 생성하는 방식:
    new_officer = models.Officer(
        name=name, rank=rank, group_id=group_id, 
        weekday_order=weekday_order, weekend_order=weekend_order
    )
    db.add(new_officer)
    db.commit()

    return RedirectResponse(url="/officers-manage", status_code=303)

# 2. 근무자 목록 조회
@router.get("/get", response_model=List[schemas.Officer])
def get_officers(db: Session = Depends(get_db)):
    print("근무자 목록 조회 요청")
    return crud_officer.get_officers(db)

# 3. 근무자 정보 수정 (PUT 또는 PATCH)
@router.post("/update/{officer_id}")
def update_officer(
    officer_id: int,
    name: str = Form(...),
    rank: str = Form(...),
    group_id: int = Form(...),
    weekday_order: int = Form(...),
    weekend_order: int = Form(...),
    db: Session = Depends(get_db),
    current_user: schemas.User = Depends(auth.get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="관리자 권한이 필요합니다.")

    # 중복 순번 체크 (수정 시 기존 순번 제외)
    existing_order = db.query(models.Officer).filter(
        (models.Officer.group_id == group_id) &
        (
            (models.Officer.weekend_order == weekend_order) |
            (models.Officer.weekday_order == weekday_order)
        )
    ).first()

    if existing_order and existing_order.id != officer_id:
        raise HTTPException(status_code=400, detail="이미 존재하는 순번입니다.")

    # 수정된 정보로 업데이트
    updated_officer = crud_officer.update_officer(db, officer_id, {
        "name": name,
        "rank": rank,
        "group_id": group_id,
        "weekday_order": weekday_order,
        "weekend_order": weekend_order
    })

    if not updated_officer:
        raise HTTPException(status_code=404, detail="근무자를 찾을 수 없습니다.")
    
    print(f"근무자 정보 수정 요청: ID {officer_id}")
    return RedirectResponse(url="/officers-manage", status_code=303)

# 4. 근무자 삭제
@router.get("/delete/{officer_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_officer(officer_id: int, db: Session = Depends(get_db), current_user: schemas.User = Depends(auth.get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="관리자 권한이 필요합니다.")
    target = crud_officer.get_officer(db, officer_id)
    if not target:
        raise HTTPException(status_code=404, detail="근무자를 찾을 수 없습니다.")
    success = crud_officer.delete_officer(db, officer_id)
    if success:
        print(f"근무자 삭제 요청: ID {officer_id}")
        return     
    return RedirectResponse(url="/officers-manage", status_code=303)