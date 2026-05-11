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
    
    # Находим или создаём профиль
    profile = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    if not profile:
        profile = UserProfile(user_id=user.id)
        db.add(profile)
    
    # Обновляем поля (используем profile_data, а не request.json())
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
    
    # Обновляем соцсети
    if profile_data.social_links is not None:
        # Удаляем старые
        db.query(SocialLink).filter(SocialLink.user_id == user.id).delete()
        
        # Добавляем новые
        for link_data in profile_data.social_links:
            social_link = SocialLink(
                user_id=user.id,
                platform=link_data.platform,
                url=link_data.url,
                is_primary=link_data.is_primary
            )
            db.add(social_link)
        db.commit()
    
    # Получаем обновлённый список соцсетей
    social_links = db.query(SocialLink).filter(SocialLink.user_id == user.id).all()
    
    return {
        "id": profile.id,
        "user_id": user.id,
        "nickname": profile.nickname,
        "full_name": profile.full_name,
        "phone": profile.phone,
        "city": profile.city,
        "avatar_url": profile.avatar_url,
        "social_links": [
            {
                "id": link.id,
                "user_id": link.user_id,
                "platform": link.platform,
                "url": link.url,
                "is_primary": link.is_primary
            } for link in social_links
        ]
    }
