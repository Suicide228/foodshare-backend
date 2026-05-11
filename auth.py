import random
import string
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Request, BackgroundTasks
from sqlalchemy.orm import Session
from passlib.context import CryptContext
import jwt
from typing import List, Optional

from database import get_db
from models import User, UserStatus, UserRole, VerificationCode, UserProfile, SocialLink
from schemas import (
    UserRegisterRequest, UserLoginRequest, TokenResponse,
    MessageResponse, UserProfileCreate, UserProfileResponse, SocialLinkResponse, VerifyCodeRequest
)
from config import SECRET_KEY, ALGORITHM
from mailer import send_verification_email

router = APIRouter(prefix="/auth", tags=["Авторизация"])

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict, expires_delta: timedelta = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(days=7)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def generate_verification_code() -> str:
    return ''.join(random.choices(string.digits, k=6))

def get_current_user_from_token(token: str, db: Session):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload.get("sub"))
        user = db.query(User).filter(User.id == user_id).first()
        return user
    except Exception as e:
        print(f"Ошибка декодирования токена: {e}")
        return None

@router.post("/register", response_model=MessageResponse)
def register(
    user_data: UserRegisterRequest, 
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    new_user = User(
        email=user_data.email,
        password_hash=hash_password(user_data.password),
        role=UserRole.user,
        status=UserStatus.active
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    verification_code = generate_verification_code()
    expires_at = datetime.utcnow() + timedelta(minutes=15)
    code_entry = VerificationCode(
        email=user_data.email,
        code=verification_code,
        expires_at=expires_at,
        is_used=False
    )
    db.add(code_entry)
    db.commit()

    background_tasks.add_task(send_verification_email, user_data.email, verification_code)

    return MessageResponse(
        message="Код подтверждения отправлен на вашу почту",
        details=f"Код действителен 15 минут"
    )

@router.post("/verify", response_model=TokenResponse)
def verify_email(
    request: VerifyCodeRequest,
    db: Session = Depends(get_db)
):
    code_entry = db.query(VerificationCode).filter(
        VerificationCode.email == request.email,
        VerificationCode.code == request.code,
        VerificationCode.is_used == False,
        VerificationCode.expires_at > datetime.utcnow()
    ).first()

    if not code_entry:
        raise HTTPException(
            status_code=400, 
            detail="Неверный или просроченный код подтверждения"
        )

    code_entry.is_used = True
    user = db.query(User).filter(User.email == request.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    user.status = UserStatus.active
    db.commit()

    access_token = create_access_token(data={"sub": str(user.id), "role": user.role.value})

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user_id=user.id,
        role=user.role
    )

@router.post("/login", response_model=TokenResponse)
def login(credentials: UserLoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == credentials.email).first()
    if not user:
        raise HTTPException(status_code=401, detail="Неверный email или пароль")

    if not verify_password(credentials.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Неверный email или пароль")

    if user.status != UserStatus.active:
        raise HTTPException(
            status_code=403, 
            detail="Email не подтверждён. Проверьте вашу почту."
        )

    access_token = create_access_token(data={"sub": str(user.id), "role": user.role.value})

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user_id=user.id,
        role=user.role
    )

@router.post("/complete-profile", response_model=UserProfileResponse)
def complete_profile(
    profile_data: UserProfileCreate,
    request: Request,
    db: Session = Depends(get_db)
):
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    user = get_current_user_from_token(token, db)
    if not user:
        raise HTTPException(status_code=401, detail="Невалидный токен")
    
    existing_profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    if existing_profile:
        raise HTTPException(status_code=400, detail="Профиль уже существует")
    
    profile = UserProfile(
        user_id=user.id,
        nickname=profile_data.nickname,
        full_name=profile_data.full_name,
        phone=profile_data.phone,
        city=profile_data.city,
        avatar_url=profile_data.avatar_url
    )
    db.add(profile)
    
    if profile_data.social_links:
        for link_data in profile_data.social_links:
            social_link = SocialLink(
                user_id=user.id,
                platform=link_data.platform,
                url=link_data.url,
                is_primary=link_data.is_primary
            )
            db.add(social_link)
    
    db.commit()
    db.refresh(profile)
    
    social_links = db.query(SocialLink).filter(SocialLink.user_id == user.id).all()
    
    return UserProfileResponse(
        id=profile.id,
        user_id=user.id,
        nickname=profile.nickname,
        full_name=profile.full_name,
        phone=profile.phone,
        city=profile.city,
        avatar_url=profile.avatar_url,
        social_links=[
            SocialLinkResponse(
                id=link.id,
                user_id=link.user_id,
                platform=link.platform,
                url=link.url,
                is_primary=link.is_primary
            ) for link in social_links
        ]
    )

@router.get("/profile", response_model=UserProfileResponse)
def get_my_profile(
    request: Request,
    db: Session = Depends(get_db)
):
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    user = get_current_user_from_token(token, db)
    if not user:
        raise HTTPException(status_code=401, detail="Невалидный токен")
    
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Профиль не найден")
    
    social_links = db.query(SocialLink).filter(SocialLink.user_id == user.id).all()
    
    return UserProfileResponse(
        id=profile.id,
        user_id=user.id,
        nickname=profile.nickname,
        full_name=profile.full_name,
        phone=profile.phone,
        city=profile.city,
        avatar_url=profile.avatar_url,
        social_links=[
            SocialLinkResponse(
                id=link.id,
                user_id=link.user_id,
                platform=link.platform,
                url=link.url,
                is_primary=link.is_primary
            ) for link in social_links
        ]
    )

@router.get("/profile/social-links", response_model=List[SocialLinkResponse])
def get_my_social_links(
    request: Request,
    db: Session = Depends(get_db)
):
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    user = get_current_user_from_token(token, db)
    if not user:
        raise HTTPException(status_code=401, detail="Невалидный токен")
    
    social_links = db.query(SocialLink).filter(SocialLink.user_id == user.id).all()
    
    return [
        SocialLinkResponse(
            id=link.id,
            user_id=link.user_id,
            platform=link.platform,
            url=link.url,
            is_primary=link.is_primary
        ) for link in social_links
    ]

@router.put("/profile", response_model=UserProfileResponse)
def update_profile(
    profile_data: UserProfileCreate,
    request: Request,
    db: Session = Depends(get_db)
):
    """Обновление профиля пользователя"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    user = get_current_user_from_token(token, db)
    if not user:
        raise HTTPException(status_code=401, detail="Невалидный токен")
    
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    if not profile:
        profile = UserProfile(user_id=user.id)
        db.add(profile)
    
    # Обновляем поля напрямую из profile_data
    if profile_data.nickname is not None:
        profile.nickname = profile_data.nickname
    if profile_data.full_name is not None:
        profile.full_name = profile_data.full_name
    if profile_data.phone is not None:
        profile.phone = profile_data.phone
    if profile_data.city is not None:
        profile.city = profile_data.city
    if profile_data.avatar_url is not None:
        profile.avatar_url = profile_data.avatar_url
    
    db.commit()
    db.refresh(profile)
    
    if profile_data.social_links is not None:
        db.query(SocialLink).filter(SocialLink.user_id == user.id).delete()
        for link_data in profile_data.social_links:
            social_link = SocialLink(
                user_id=user.id,
                platform=link_data.platform,
                url=link_data.url,
                is_primary=link_data.is_primary
            )
            db.add(social_link)
        db.commit()
    
    social_links = db.query(SocialLink).filter(SocialLink.user_id == user.id).all()
    
    return UserProfileResponse(
        id=profile.id,
        user_id=user.id,
        nickname=profile.nickname,
        full_name=profile.full_name,
        phone=profile.phone,
        city=profile.city,
        avatar_url=profile.avatar_url,
        social_links=[
            SocialLinkResponse(
                id=link.id,
                user_id=link.user_id,
                platform=link.platform,
                url=link.url,
                is_primary=link.is_primary
            ) for link in social_links
        ]
    )
