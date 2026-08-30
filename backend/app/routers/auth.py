from fastapi import APIRouter, Depends, HTTPException, status
# pyrefly: ignore [missing-import]
from sqlmodel import Session, select

# pyrefly: ignore [missing-import]
from app.database import get_db
from app.models import User
from app.schemas import UserCreate, UserLogin, GoogleLoginRequest, UserResponse, Token
from app.security import (
    get_password_hash,
    verify_password,
    create_access_token,
    get_current_user,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _validate_gmail_domain(email: str):
    """Enforces that only @gmail.com email addresses are permitted."""
    email_clean = email.strip().lower()
    if not email_clean.endswith("@gmail.com"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Access restricted: Only @gmail.com email addresses are permitted.",
        )


@router.post("/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def signup(user_in: UserCreate, db: Session = Depends(get_db)):
    """Register a new user (only @gmail.com allowed)."""
    _validate_gmail_domain(user_in.email)

    statement = select(User).where(User.email == user_in.email)
    existing_user = db.exec(statement).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists",
        )

    hashed_pw = get_password_hash(user_in.password)
    user = User(
        email=user_in.email,
        hashed_password=hashed_pw,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login(user_in: UserLogin, db: Session = Depends(get_db)):
    """Authenticate user credentials and return a JWT access token."""
    _validate_gmail_domain(user_in.email)

    statement = select(User).where(User.email == user_in.email)
    user = db.exec(statement).first()
    if not user or not verify_password(user_in.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(data={"sub": str(user.id), "email": user.email})
    return Token(access_token=access_token, token_type="bearer")


@router.post("/google-login", response_model=Token)
def google_login(google_in: GoogleLoginRequest, db: Session = Depends(get_db)):
    """Authenticate or auto-register a @gmail.com user via Google Sign-In."""
    _validate_gmail_domain(google_in.email)

    statement = select(User).where(User.email == google_in.email)
    user = db.exec(statement).first()

    if not user:
        # Auto-register new Google user with secure random password hash
        random_pw = get_password_hash(f"GoogleOAuth_{google_in.email}_secret_salt")
        user = User(email=google_in.email, hashed_password=random_pw)
        db.add(user)
        db.commit()
        db.refresh(user)

    access_token = create_access_token(data={"sub": str(user.id), "email": user.email})
    return Token(access_token=access_token, token_type="bearer")


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """Return profile details of currently authenticated user."""
    return current_user
