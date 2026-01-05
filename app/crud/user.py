# app/crud/user.py

from sqlalchemy.orm import Session
from .. import models, schemas
from ..utils import get_password_hash # 비밀번호 해싱 유틸리티 import

# 1. 사용자 이름으로 DB에서 사용자 찾기
def get_user_by_username(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()

# 2. 새로운 사용자 생성 및 DB에 저장
def create_user(db: Session, user: schemas.User):
    # 비밀번호를 해시하여 저장 (보안을 위해 필수)
    hashed_password = get_password_hash(user.password)
    
    # DB 모델 인스턴스 생성
    db_user = models.User(
        username=user.username, 
        hashed_password=hashed_password,
        role=user.role # 기본 권한을 'user'로 설정
    )
    
    # DB에 추가하고 커밋
    db.add(db_user)
    db.commit()
    db.refresh(db_user) # DB에서 생성된 ID 등을 다시 불러옴
    
    return db_user