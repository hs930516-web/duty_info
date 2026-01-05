# app/auth.py

from datetime import datetime, timedelta, timezone
from typing import Any, Union
from jose import jwt, JWTError
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from .database import get_db
from .crud import user as crud_user
from . import utils

# ⚠️ 보안 설정 (실제 환경에서는 환경 변수를 사용해야 합니다!)
SECRET_KEY = "your-super-secret-key" # 아주 길고 복잡한 문자열로 변경 필수!
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30 # 액세스 토큰 만료 시간 (분)

# OAuth2 스키마 정의 (로그인 시 토큰 요청 방식)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="users/login") 

# 1. 비밀번호 검증 (이미 utils.py에 있지만, auth에서 사용하도록 여기에 복사하거나 utils를 import하여 사용)
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return utils.pwd_context.verify(plain_password, hashed_password)

# 2. 토큰 생성
def create_access_token(data: dict, expires_delta: Union[timedelta, None] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def get_token_from_cookie(request: Request):
    token = request.cookies.get("access_token")
    if not token:
        # 헤더에 있을 경우도 대비 (Optional)
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
    return token

# 3. 토큰에서 사용자 정보 가져오기 (권한이 필요한 API에서 사용)
def get_current_user(token: str = Depends(get_token_from_cookie), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="인증 정보를 확인할 수 없습니다.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        # 토큰 디코딩
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
            
    except JWTError:
        raise credentials_exception

    # DB에서 사용자 확인
    user = crud_user.get_user_by_username(db, username=username)
    if user is None:
        raise credentials_exception
        
    return user