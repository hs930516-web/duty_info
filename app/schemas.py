# app/schemas.py

from pydantic import BaseModel
from typing import Optional
from fastapi import Form

# --- User 스키마 ---
class User(BaseModel):
    username: str
    password: str
    role: str | None = "user"  # 기본값은 'user'
    class Config:
        from_attributes = True # SQLAlchemy 모델과 호환되도록 설정    

class OfficerBase(BaseModel):
    name: str 
    rank: str 
    group_id: int 
    weekday_order: int 
    weekend_order: int 

# 생성 시 사용 (ID 없음)
class OfficerCreate(OfficerBase):
    pass

# 수정 시 사용 (모든 필드를 선택사항으로 설정)
class OfficerUpdate(BaseModel):
    name: Optional[str] = None
    rank: Optional[str] = None
    group_id: Optional[int] = None
    weekday_order: Optional[int] = None
    weekend_order: Optional[int] = None

# 조회 시 사용 (ID 포함, DB 객체 변환 허용)
class Officer(OfficerBase):
    id: int

    class Config:
        from_attributes = True
