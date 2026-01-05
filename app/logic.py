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

    previous_day_officer_ids = set()
    
    # 로직 시작 전, 만약 start_date 이전 날짜(어제)의 기록이 있다면 가져와서 previous_day_officer_ids 초기화
    # (연속성을 위해 필요하지만, 일단 현재 로직에서는 days_to_plan 루프 내에서의 연속성만 보장해도 충분할 수 있음)
    # 필요하다면 DB에서 조회하는 코드를 추가할 수 있습니다.
    
    for i in range(days_to_plan):
        current_date = start_date + timedelta(days=i)
        current_day_officer_ids = set()
        
    # 그룹별로 "미리 복무한(대타 뛴)" 근무자 ID를 추적하기 위한 집합
    # {group_id: {officer_id_1, officer_id_2, ...}}
    future_served_officers = {1: set(), 2: set()}

    for i in range(days_to_plan):
        current_date = start_date + timedelta(days=i)
        current_day_officer_ids = set()
        
        # 주말/공휴일 판단 (0:월, 1:화, ..., 5:토, 6:일)
        is_weekend = current_date.weekday() >= 5  # 토, 일 기준
        
        # 각 그룹별 처리 (1: 당직사령, 2: 당직사관)
        for group_id in [1, 2]:
            final_officer = None
            should_update_pointer = True

            # 1. 수동 지정 확인 (첫날만)
            if i == 0 and first_officers and group_id in first_officers:
                officer_id = first_officers[group_id]
                final_officer = db.query(Officer).filter(Officer.id == officer_id).first()
                # 수동 지정 시 포인터 강제 업데이트
                if final_officer:
                    update_pointer(db, group_id, final_officer, is_weekend)
                    should_update_pointer = False # 이미 업데이트 했으므로 아래에서 중복 업데이트 방지

            # 2. 자동 배정
            if not final_officer:
                # 다음 순번 후보자 2명을 미리 조회 (DB 변경 없음)
                candidates = get_next_officers_peek(db, group_id, is_weekend, count=2)
                
                if candidates:
                    primary = candidates[0]
                    secondary = candidates[1] if len(candidates) > 1 else primary
                    
                    # 충돌 검사: 1순위 후보가 어제 근무했는지?
                    if primary.id in previous_day_officer_ids:
                        # 충돌 발생! 대타(2순위) 투입
                        final_officer = secondary
                        # 대타를 투입했으므로 포인터는 업데이트하지 않음 (내일 1순위가 다시 나오도록)
                        should_update_pointer = False
                        
                        # [NEW] 대타로 뛴 사람은 나중에 자기 순번 왔을 때 건너뛰어야 함
                        future_served_officers[group_id].add(secondary.id)
                    else:
                        # 충돌 없음. 1순위 투입
                        final_officer = primary
                        should_update_pointer = True
                        
                        # [NEW] 혹시 지금 투입될 사람이 이전에 대타로 뛰었던 사람이라면? 
                        # (Pointer상 1순위여서 왔는데, 이미 future_served에 있다면?)
                        # 근데 로직상 '순번 업데이트'를 안하고 대타를 보냈으므로, 
                        # '원래 순번 주인(A)'이 근무할 때(지금) 포인터가 A로 업데이트됨.
                        # 그 다음 포인터 검사 시 B(이미 뜀)가 나오면 그때 건너뛰어야 함.
            
            # 3. 배정 및 저장
            if final_officer:
                new_duty = DutyHistory(date=current_date, officer_id=final_officer.id)
                db.add(new_duty)
                
                if should_update_pointer:
                    update_pointer(db, group_id, final_officer, is_weekend)
                    
                    # [NEW] 포인터를 방금 업데이트했는데, 그 "다음" 사람이 이미 대타(future_served)로 뛰었는지 확인해서
                    # 뛰었다면 포인터를 그 사람까지 추가로 전진시켜야 함 (Skip)
                    while True:
                        next_candidates = get_next_officers_peek(db, group_id, is_weekend, count=1)
                        if not next_candidates:
                            break
                        next_off = next_candidates[0]
                        if next_off.id in future_served_officers[group_id]:
                            # 이 사람은 이미 대타로 뛰었음! 스킵!
                            print(f"[Skip] {next_off.name} (Group {group_id}) has already served via substitution.")
                            update_pointer(db, group_id, next_off, is_weekend)
                            future_served_officers[group_id].remove(next_off.id)
                        else:
                            # 다음 사람은 안 뛰었으므로 여기서 멈춤
                            break
                
                current_day_officer_ids.add(final_officer.id)

        # 하루치 배정이 끝나면 commit
        db.commit()
        
        # 어제 근무자 목록 갱신
        previous_day_officer_ids = current_day_officer_ids

    return {"status": "success", "message": f"{days_to_plan}일간의 당직 편성이 완료되었습니다."}

def delete_existing_schedule(db: Session, start_date: date, end_date: date):
    db.query(DutyHistory).filter(
        DutyHistory.date >= start_date,
        DutyHistory.date <= end_date
    ).delete(synchronize_session=False)
    db.commit() 


def get_next_officers_peek(db: Session, group_id: int, is_weekend: bool, count: int = 2):
    """
    DB 상태를 변경하지 않고, 다음 순번의 근무자들을 미리 조회합니다.
    """
    # 1. 현재 포인터 확인
    pointer = db.query(DutyPointer).filter(DutyPointer.group_id == group_id).first()
    last_order = 0
    if pointer:
        last_order = pointer.last_weekend_order if is_weekend else pointer.last_weekday_order
    
    # 2. 전체 근무자 조회 (정렬)
    order_col = Officer.weekend_order if is_weekend else Officer.weekday_order
    
    officers = db.query(Officer).filter(
        Officer.group_id == group_id,
        order_col != None
    ).order_by(order_col.asc()).all()
    
    if not officers:
        return []
        
    # 3. 다음 순번 찾기 (Circular Search)
    sorted_officers = officers # 이미 DB에서 정렬됨
    
    # 시작 인덱스 찾기: last_order보다 큰 첫 번째 사람
    start_index = 0
    for i, off in enumerate(sorted_officers):
        val = off.weekend_order if is_weekend else off.weekday_order
        if val > last_order:
            start_index = i
            break
    # 만약 last_order보다 큰 사람이 없으면 인덱스 0부터 시작 (Wrap around)
            
    result = []
    current_idx = start_index
    for _ in range(count):
        result.append(sorted_officers[current_idx])
        current_idx = (current_idx + 1) % len(sorted_officers)
        
    return result

def get_next_officer_by_order(db: Session, group_id: int, is_weekend: bool):
    # Backward compatibility wrapper or unused
    candidates = get_next_officers_peek(db, group_id, is_weekend, count=1)
    if candidates:
        officer = candidates[0]
        update_pointer(db, group_id, officer, is_weekend)
        return officer
    return None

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