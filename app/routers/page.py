# app/routers/page.py
from fastapi import APIRouter, Request, Depends, Form, HTTPException
from starlette.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from datetime import datetime, date
import calendar
from ..database import get_db
from .. import models, auth, logic, schemas

router = APIRouter(tags=["Pages"])
templates = Jinja2Templates(directory="templates")

@router.get("/login")
def login_page(request: Request):
    return templates.TemplateResponse("auth.html", {"request": request})

@router.get("/officers-manage")
def officers_manage_page(request: Request, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    return templates.TemplateResponse("officer.html", {
        "request": request,
        "officers": db.query(models.Officer).order_by(models.Officer.group_id.asc(), models.Officer.id.asc()).all(),
        "user": current_user
    })

@router.get("/dashboard")
def dashboard_page(request: Request, year: int = None, month: int = None, db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    # 1. 날짜 설정 (값이 없으면 현재 날짜 기준)
    now = datetime.now()
    year = year or now.year
    month = month or now.month
    
    # days = list(range(1, last_day + 1))
    # 2. 해당 월의 모든 날짜를 date 객체로 생성
    last_day = calendar.monthrange(year, month)[1]
    # 숫자가 아니라 실제 '날짜 객체' 리스트를 만듭니다.
    days = [date(year, month, d) for d in range(1, last_day + 1)]
    
    # 3. DB 데이터 가져오기
    duties = db.query(models.DutyHistory).all() 

    # 4. Jinja2에서 쓰기 편하게 '당직 맵' 생성 (key: "날짜-군무자ID")
    officers = db.query(models.Officer).order_by(models.Officer.weekday_order.asc()).all()
    duty_map = {f"{d.date.day}-{d.officer_id}": True for d in duties if d.date.year == year and d.date.month == month}

    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "year": year,
        "month": month,
        "days": days,
        "duty_map": duty_map,
        "officers": officers,
        "prev_month": month - 1 if month > 1 else 12,
        "prev_year": year if month > 1 else year - 1,
        "next_month": month + 1 if month < 12 else 1,
        "next_year": year if month < 12 else year + 1,
        "user": current_user
    })

@router.post("/duty/generate")
def run_auto_schedule(
    start_date: str = Form(...), # "2025-01-01" 형식
    days: int = Form(30),
    commander_start_id: int = Form(None),
    officer_start_id: int = Form(None),
    db: Session = Depends(get_db),
    current_user: schemas.User = Depends(auth.get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="권한이 없습니다.")
    # 문자열 날짜를 date 객체로 변환
    target_date = datetime.strptime(start_date, "%Y-%m-%d").date()
    
    # 시작 근무자 딕셔너리 구성
    first_officers = {}
    if commander_start_id:
        first_officers[1] = commander_start_id
    if officer_start_id:
        first_officers[2] = officer_start_id
        
    logic.generate_month_schedule(db, target_date, days, first_officers=first_officers)
    
    # 편성 완료 후 다시 대시보드로 리다이렉트
    return RedirectResponse(url="/dashboard", status_code=303)

@router.post("/duty/delete")
def delete_schedule(     
    start_date: str = Form(...),
    end_date: str = Form(...),
    db: Session = Depends(get_db),
    current_user: schemas.User = Depends(auth.get_current_user)
    ):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="권한이 없습니다.")
    start = datetime.strptime(start_date, "%Y-%m-%d").date()
    end = datetime.strptime(end_date, "%Y-%m-%d").date()
    
    logic.delete_existing_schedule(db, start, end)
    
    return RedirectResponse(url="/dashboard", status_code=303)

@router.post("/duty/toggle")
def toggle_duty(
    officer_id: int = Form(...),
    date_str: str = Form(...),
    db: Session = Depends(get_db),    
    current_user: schemas.User = Depends(auth.get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="권한이 없습니다.")

    else:
        target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        existing_duty = db.query(models.DutyHistory).filter(
            models.DutyHistory.officer_id == officer_id,
            models.DutyHistory.date == target_date
        ).first()

        if existing_duty:
            db.delete(existing_duty)
            status = "removed"
        else:
            new_duty = models.DutyHistory(officer_id=officer_id, date=target_date)
            db.add(new_duty)
            status = "added"
    
        db.commit()
    # 반드시 아래처럼 JSON 형태의 딕셔너리를 리턴하세요!(fetch API가 이를 기대합니다)
    return {"status": status}