# app/routers/user.py

from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.orm import Session
from ..crud import user as crud_user # user.py의 함수들을 사용
from ..database import get_db
from fastapi.security import OAuth2PasswordRequestForm # 로그인 폼 데이터를 받기 위해 import
from datetime import timedelta
from .. import auth, schemas # auth 모듈에서 인증 관련 함수들 사용

# 'users' 라우터 객체 생성
router = APIRouter(
    prefix="/users",
    tags=["Users and Auth"]
)

# 1. 회원가입 엔드포인트
@router.post("/signup", status_code=status.HTTP_201_CREATED)
def create_new_user(user: schemas.User, db: Session = Depends(get_db)):    
    # 사용자 이름 중복 확인
    db_user = crud_user.get_user_by_username(db, username=user.username)
    if db_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="이미 존재하는 사용자 이름입니다."
        )
    crud_user.create_user(db=db, user=user)
    print(f"사용자를 생성하였습니다. 이름 : {user.username}")
    return {"이름" : f"{user.username}"}

# 2. (테스트용) 사용자 이름으로 조회
@router.get("/read/{username}")
def read_user(username: str, db: Session = Depends(get_db)):
    db_user = crud_user.get_user_by_username(db, username=username)
    if db_user is None:
        raise HTTPException(status_code=404, detail="사용자를 찾을 수 없습니다.")
    return print(f"사용자 정보 : {db_user.id}, {db_user.username}, {db_user.role}")

# 3. 로그인 엔드포인트
@router.post("/login")
# OAuth2PasswordRequestForm은 username과 password를 form-data로 받도록 FastAPI가 자동 처리
def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    
    # 1. DB에서 사용자 이름으로 사용자 찾기
    user = crud_user.get_user_by_username(db, username=form_data.username)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="사용자 이름이 잘못되었거나 존재하지 않습니다."
        )

    # 2. 비밀번호 검증 (DB에 저장된 해시 비밀번호와 비교)
    if not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="비밀번호가 일치하지 않습니다."
        )
        
    # 3. 검증 성공 시, JWT Access Token 생성
    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": user.username}, # 토큰에 저장할 정보 (주로 username을 사용)
        expires_delta=access_token_expires
    )
    print(f"로그인 성공! 사용자: {user.username}")
    # 4. 토큰 반환
    return {"access_token": access_token, "token_type": "bearer"}

@router.post("/logout")  # 보안을 위해 POST 권장
async def logout(response: Response):
    # 쿠키 삭제 (이름이 'access_token'인 경우)
    response.delete_cookie(key="access_token")
    # 로그인 페이지로 리다이렉트
    return {"status": "success", "message": "Logged out"}

@router.get("/me")
def read_users_me(current_user: schemas.User = Depends(auth.get_current_user)):
    """
    현재 로그인된 사용자의 정보를 가져옵니다.
    토큰이 없거나 유효하지 않으면 get_current_user에서 401 에러를 발생시킵니다.
    """
    print(f"현재 사용자: {current_user.username}, 권한: {current_user.role}")
    return current_user

@router.get("/test-me") # 주소를 아예 다르게 설정
def test_me():
    return {"status": "ok"}    