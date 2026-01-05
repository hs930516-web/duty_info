# app/models.py

from sqlalchemy import Column, Integer, String, Date, ForeignKey
from sqlalchemy.orm import relationship
from .database import Base

# --- 당직자 그룹 ---
class DutyGroup(Base):
    __tablename__ = "duty_groups"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, index=True, nullable=False) # 1 : "주말사령", 2 : "평일사령", 3 : "순찰사관"

    officers = relationship("Officer", back_populates="group")

# --- 당직 근무자 정보 ---
class Officer(Base):
    __tablename__ = "officers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), index=True, nullable=False)
    rank = Column(String(50), nullable=True) # 계급 정보 추가

    group_id = Column(Integer, ForeignKey("duty_groups.id"), nullable=False)
    group = relationship("DutyGroup", back_populates="officers")
    duty_histories = relationship("DutyHistory", back_populates="officer")

# 💡 순번 관리를 위한 필드 추가
    weekday_order = Column(Integer)  # 평일 순번 (1, 2, 3...)
    weekend_order = Column(Integer)  # 주말 순번 (1, 2, 3...)

# --- 당직 순번 포인터 (어느 순번까지 당직을 섰는지 기록) ---
class DutyPointer(Base):
    __tablename__ = "duty_pointers"
    group_id = Column(Integer, primary_key=True)
    last_weekday_order = Column(Integer, default=0) # 마지막으로 평일 근무 선 순번
    last_weekend_order = Column(Integer, default=0) # 마지막으로 주말 근무 선 순번    

# --- 사용자 (로그인/회원가입용) ---
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, index=True, nullable=False) # 로그인 ID
    hashed_password = Column(String(255), nullable=False)
    # role: 'admin' (관리자) 또는 'user' (일반 사용자)
    role = Column(String(20), default="user", nullable=False)

class DutyHistory(Base):
    __tablename__ = "duty_histories"

    id = Column(Integer, primary_key=True, index=True)
    
    # 1. 당직 날짜 (Date 타입을 써야 Python의 datetime.date 객체로 다룰 수 있습니다)
    date = Column(Date, nullable=False, index=True)
    
    # 2. 근무자 ID (officers 테이블의 id를 참조하는 외래키)
    officer_id = Column(Integer, ForeignKey("officers.id"), nullable=False)

    # 3. 관계 설정 (선택 사항: 코딩이 편해집니다)
    # 이 설정을 통해 duty.officer.name 처럼 근무자 정보에 바로 접근 가능합니다.
    officer = relationship("Officer", back_populates="duty_histories")
