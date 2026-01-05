# app/database.py

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# ⚠️ 실제 DB 정보로 변경해주세요!
SQLALCHEMY_DATABASE_URL = "mysql+pymysql://root:88888888@localhost:3306/duty_info"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL
)
# 이 세션이 DB와의 통신을 담당합니다.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 모든 DB 모델의 기본 클래스가 됩니다.
Base = declarative_base()

# 의존성 주입(Dependency Injection)을 위한 함수
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()