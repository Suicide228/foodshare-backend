from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from database import get_db
from models import User, UserProfile, Product, Reservation, ProductStatus, ReservationStatus, UserRole, UserStatus
from schemas import (
    UserResponse, UserProfileCreate, ProductResponse, ProductDetail,
    ReservationResponse, MessageResponse, ProductUpdate
)
from dependencies import get_current_admin, get_current_user_from_token

router = APIRouter(prefix="/admin", tags=["Admin"])

# ==================== ПОЛЬЗОВАТЕЛИ ====================

@router.get("/users", response_model=List[UserResponse])
def get_all_users(
    request: Request,
    db: Session = Depends(get_db)
):
    """Получение всех пользователей (только для админа)"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    current_user = get_current_user_from_token(token, db)
    if not current_user or current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Доступ запрещён")
    
    users = db.query(User).all()
    
    result = []
    for user in users:
        profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
        result.append({
            "id": user.id,
            "email": user.email,
            "role": user.role.value,
            "status": user.status.value,
            "created_at": user.created_at,
            "profile": {
                "id": profile.id if profile else 0,
                "user_id": user.id,
                "nickname": profile.nickname if profile else None,
                "full_name": profile.full_name if profile else None,
                "phone": profile.phone if profile else None,
                "city": profile.city if profile else None,
                "avatar_url": profile.avatar_url if profile else None,
                "social_links": []
            } if profile else None
        })
    
    return result

@router.put("/users/{user_id}")
def update_user(
    user_id: int,
    profile_data: UserProfileCreate,
    role: str,
    request: Request,
    db: Session = Depends(get_db)
):
    """Обновление пользователя (только для админа)"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    current_user = get_current_user_from_token(token, db)
    if not current_user or current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Доступ запрещён")
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    
    # Обновляем роль
    if role == "admin":
        user.role = UserRole.admin
    else:
        user.role = UserRole.user
    
    # Обновляем профиль
    profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
    if not profile:
        profile = UserProfile(user_id=user_id)
        db.add(profile)
    
    profile.nickname = profile_data.nickname
    profile.full_name = profile_data.full_name
    profile.phone = profile_data.phone
    profile.city = profile_data.city
    
    db.commit()
    
    return MessageResponse(message="Пользователь обновлён")

@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    """Удаление пользователя (только для админа)"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    current_user = get_current_user_from_token(token, db)
    if not current_user or current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Доступ запрещён")
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    
    # Удаляем связанные данные
    db.query(UserProfile).filter(UserProfile.user_id == user_id).delete()
    db.query(Product).filter(Product.owner_id == user_id).delete()
    
    db.delete(user)
    db.commit()
    
    return MessageResponse(message="Пользователь удалён")

@router.post("/users/{user_id}/ban")
def ban_user(
    user_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    """Блокировка пользователя (только для админа)"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    current_user = get_current_user_from_token(token, db)
    if not current_user or current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Доступ запрещён")
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    
    user.status = UserStatus.banned
    db.commit()
    
    return MessageResponse(message="Пользователь заблокирован")

# ==================== ПРОДУКТЫ (Админ) ====================

@router.get("/products", response_model=List[ProductDetail])
def admin_get_all_products(
    request: Request,
    db: Session = Depends(get_db)
):
    """Получение всех продуктов (только для админа)"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    current_user = get_current_user_from_token(token, db)
    if not current_user or current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Доступ запрещён")
    
    products = db.query(Product).all()
    
    result = []
    for product in products:
        category = db.query(Category).filter(Category.id == product.category_id).first()
        owner_profile = db.query(UserProfile).filter(UserProfile.user_id == product.owner_id).first()
        
        result.append({
            "id": product.id,
            "name": product.name,
            "description": product.description,
            "quantity": product.quantity,
            "category_id": product.category_id,
            "latitude": product.latitude,
            "longitude": product.longitude,
            "manufacture_date": product.manufacture_date,
            "expiry_date": product.expiry_date,
            "image_url": product.image_url,
            "contact_info": product.contact_info,
            "owner_id": product.owner_id,
            "status": product.status.value,
            "created_at": product.created_at,
            "updated_at": product.updated_at,
            "category": {"id": category.id, "name": category.name} if category else None,
            "owner_nickname": owner_profile.nickname if owner_profile else None,
            "owner_city": owner_profile.city if owner_profile else None
        })
    
    return result

@router.delete("/products/{product_id}")
def admin_delete_product(
    product_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    """Удаление любого продукта (только для админа)"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    current_user = get_current_user_from_token(token, db)
    if not current_user or current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Доступ запрещён")
    
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Продукт не найден")
    
    db.delete(product)
    db.commit()
    
    return MessageResponse(message="Продукт удалён")

# ==================== БРОНИРОВАНИЯ (Админ) ====================

@router.get("/reservations", response_model=List[ReservationResponse])
def admin_get_all_reservations(
    request: Request,
    db: Session = Depends(get_db)
):
    """Получение всех бронирований (только для админа)"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    current_user = get_current_user_from_token(token, db)
    if not current_user or current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Доступ запрещён")
    
    reservations = db.query(Reservation).all()
    
    result = []
    for r in reservations:
        product = db.query(Product).filter(Product.id == r.product_id).first()
        taker_profile = db.query(UserProfile).filter(UserProfile.user_id == r.taker_id).first()
        
        result.append({
            "id": r.id,
            "product_id": r.product_id,
            "product_name": product.name if product else "Неизвестно",
            "taker_id": r.taker_id,
            "taker_nickname": taker_profile.nickname if taker_profile else None,
            "status": r.status.value,
            "taker_confirmed": r.taker_confirmed,
            "owner_confirmed": r.owner_confirmed,
            "taken_at": r.taken_at,
            "confirmed_by_owner_at": r.confirmed_by_owner_at,
            "created_at": r.created_at
        })
    
    return result

@router.post("/reservations/{reservation_id}/confirm-take")
def admin_confirm_take(
    reservation_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    """Админ подтверждает получение"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    current_user = get_current_user_from_token(token, db)
    if not current_user or current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Доступ запрещён")
    
    reservation = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not reservation:
        raise HTTPException(status_code=404, detail="Бронирование не найдено")
    
    reservation.taker_confirmed = True
    reservation.taken_at = datetime.utcnow()
    reservation.status = ReservationStatus.taken
    db.commit()
    
    return MessageResponse(message="Подтверждено")

@router.post("/reservations/{reservation_id}/confirm-owner")
def admin_confirm_owner(
    reservation_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    """Админ подтверждает выдачу"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    current_user = get_current_user_from_token(token, db)
    if not current_user or current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Доступ запрещён")
    
    reservation = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not reservation:
        raise HTTPException(status_code=404, detail="Бронирование не найдено")
    
    reservation.owner_confirmed = True
    reservation.confirmed_by_owner_at = datetime.utcnow()
    reservation.status = ReservationStatus.completed
    db.commit()
    
    return MessageResponse(message="Выдача подтверждена")

@router.post("/reservations/{reservation_id}/reject")
def admin_reject_reservation(
    reservation_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    """Админ отклоняет бронирование"""
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        raise HTTPException(status_code=401, detail="Токен не предоставлен")
    
    current_user = get_current_user_from_token(token, db)
    if not current_user or current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Доступ запрещён")
    
    reservation = db.query(Reservation).filter(Reservation.id == reservation_id).first()
    if not reservation:
        raise HTTPException(status_code=404, detail="Бронирование не найдено")
    
    product = db.query(Product).filter(Product.id == reservation.product_id).first()
    
    reservation.status = ReservationStatus.rejected
    if product:
        product.status = ProductStatus.available
    
    db.commit()
    
    return MessageResponse(message="Бронирование отклонено")
