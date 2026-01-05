# app/crud/officer.py
from sqlalchemy.orm import Session
from .. import models, schemas

# 생성 (Create)
def create_officer(db: Session, officer: schemas.OfficerCreate):
    db_officer = models.Officer(**officer.dict())
    db.add(db_officer)
    db.commit()
    db.refresh(db_officer)
    return db_officer

# 전체 조회
def get_officers(db: Session):
    return db.query(models.Officer).all()

# 단일 조회 (수정/삭제 전 확인용)
def get_officer(db: Session, officer_id: int):
    return db.query(models.Officer).filter(models.Officer.id == officer_id).first()

# 수정 (Update)
def update_officer(db: Session, officer_id: int, officer_data: dict): # 타입을 dict로 명시
    db_officer = db.query(models.Officer).filter(models.Officer.id == officer_id).first()
    
    if db_officer:
        # officer_data가 이미 딕셔너리이므로 .dict() 없이 바로 반복문 사용
        for key, value in officer_data.items():
            setattr(db_officer, key, value)
            
        db.commit()
        db.refresh(db_officer)
    return db_officer

# 삭제
def delete_officer(db: Session, officer_id: int):
    db_officer = get_officer(db, officer_id)
    if db_officer:
        db.delete(db_officer)
        db.commit()
        return True
    return False