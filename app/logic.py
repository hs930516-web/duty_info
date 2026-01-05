from datetime import date, timedelta
from sqlalchemy.orm import Session
from .models import Officer, DutyPointer, DutyHistory

def generate_month_schedule(db: Session, start_date: date, days_to_plan: int = 30, first_officers: dict = None):
    """
    start_date부터 days_to_plan 기간 동안 당직을 자동 편성합니다.
    first_officers: {group_id: officer_id} 형태의 딕셔너리로, 첫날(start_date)에 배정할 근무자를 명시합니다.
    """
    # 기존에 저장된 해당 기간의 스케줄이 있다면 삭제할지, 혹은 건너뛸지 결정해야 합니다.
    # 여기서는 안전하게 '새로 편성'하는 로직으로 작성합니다.

    for i in range(days_to_plan):
        current_date = start_date + timedelta(days=i)
        
        # 주말/공휴일 판단 (0:월, 1:화, ..., 5:토, 6:일)
        is_weekend = current_date.weekday() >= 5  # 토, 일 기준
        
        # 1. 당직사령 배정 (Group ID: 1)
        commander = None
        if i == 0 and first_officers and 1 in first_officers:
            officer_id = first_officers[1]
            commander = db.query(Officer).filter(Officer.id == officer_id).first()
            if commander:
                # 포인터 강제 업데이트
                update_pointer(db, group_id=1, officer=commander, is_weekend=is_weekend)
        
        if not commander:
            commander = get_next_officer_by_order(db, group_id=1, is_weekend=is_weekend)
            
        if commander:
            new_duty_1 = DutyHistory(date=current_date, officer_id=commander.id)
            db.add(new_duty_1)

        # 2. 당직사관 배정 (Group ID: 2)
        officer_in_charge = None
        if i == 0 and first_officers and 2 in first_officers:
            officer_id = first_officers[2]
            officer_in_charge = db.query(Officer).filter(Officer.id == officer_id).first()
            if officer_in_charge:
                # 포인터 강제 업데이트
                update_pointer(db, group_id=2, officer=officer_in_charge, is_weekend=is_weekend)

        if not officer_in_charge:
            officer_in_charge = get_next_officer_by_order(db, group_id=2, is_weekend=is_weekend)
            
        if officer_in_charge:
            new_duty_2 = DutyHistory(date=current_date, officer_id=officer_in_charge.id)
            db.add(new_duty_2)

        # 하루치 배정이 끝나면 포인터 상태를 확정하기 위해 commit
        db.commit()

    return {"status": "success", "message": f"{days_to_plan}일간의 당직 편성이 완료되었습니다."}

def delete_existing_schedule(db: Session, start_date: date, end_date: date):
    db.query(DutyHistory).filter(
        DutyHistory.date >= start_date,
        DutyHistory.date <= end_date
    ).delete(synchronize_session=False)
    db.commit() 


def get_next_officer_by_order(db: Session, group_id: int, is_weekend: bool):
    # 1. 현재 어디까지 순번이 돌았는지 확인
    pointer = db.query(DutyPointer).filter(DutyPointer.group_id == group_id).first()
    if not pointer:
        pointer = DutyPointer(group_id=group_id)
        db.add(pointer)
        db.commit()

    last_order = pointer.last_weekend_order if is_weekend else pointer.last_weekday_order
    
    # 2. 다음 순번의 근무자 찾기 (현재 순번보다 큰 숫자 중 가장 작은 숫자)
    if is_weekend:
        next_officer = db.query(Officer).filter(
            Officer.group_id == group_id,
            Officer.weekend_order > last_order
        ).order_by(Officer.weekend_order.asc()).first()
        
        # 만약 다음 순번이 없다면 (사이클 끝), 다시 1번부터 찾기
        if not next_officer:
            next_officer = db.query(Officer).filter(Officer.group_id == group_id)\
                             .order_by(Officer.weekend_order.asc()).first()
        
        # 포인터 업데이트
        pointer.last_weekend_order = next_officer.weekend_order
    else:
        next_officer = db.query(Officer).filter(
            Officer.group_id == group_id,
            Officer.weekday_order > last_order
        ).order_by(Officer.weekday_order.asc()).first()
        
        if not next_officer:
            next_officer = db.query(Officer).filter(Officer.group_id == group_id)\
                             .order_by(Officer.weekday_order.asc()).first()
        
        pointer.last_weekday_order = next_officer.weekday_order

    return next_officer

def update_pointer(db: Session, group_id: int, officer: Officer, is_weekend: bool):
    """
    수동 배정 시 해당 근무자의 순번으로 포인터를 동기화합니다.
    """
    pointer = db.query(DutyPointer).filter(DutyPointer.group_id == group_id).first()
    if not pointer:
        pointer = DutyPointer(group_id=group_id)
        db.add(pointer)
    
    if is_weekend:
        pointer.last_weekend_order = officer.weekend_order
    else:
        pointer.last_weekday_order = officer.weekday_order
    
    db.commit()