from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from typing import List
from datetime import timedelta
import shutil

from backend.database import get_db
from backend.models import User, Report, ChatHistory
from backend.core.security import verify_password, get_password_hash, create_access_token, settings
from backend.services.ml_service import get_prediction
from backend.services.gemini_service import generate_medical_report, chat_with_gemini

from pydantic import BaseModel

# Schemas
class UserCreate(BaseModel):
    email: str
    password: str
    full_name: str
    role: str = "patient" # patient, doctor, admin

class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    class Config:
        orm_mode = True

class Token(BaseModel):
    access_token: str
    token_type: str

class ChatRequest(BaseModel):
    message: str
    history: List[dict] = []

# Router
router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# --- Auth ---
@router.post("/register", response_model=UserResponse)
def register(user: UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.email == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed_password = get_password_hash(user.password)
    new_user = User(email=user.email, full_name=user.full_name, hashed_password=hashed_password, role=user.role)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@router.post("/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email, "role": user.role, "id": user.id}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

from jose import JWTError, jwt
async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise credentials_exception
    return user

# --- Users ---
@router.get("/users/me", response_model=UserResponse)
async def read_users_me(current_user: User = Depends(get_current_user)):
    return current_user

@router.get("/users", response_model=List[UserResponse])
def get_all_users(role: str = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if current_user.role != "admin" and current_user.role != "doctor":
        raise HTTPException(status_code=403, detail="Not authorized")
    
    query = db.query(User)
    if role:
        query = query.filter(User.role == role)
    return query.all()

# --- Reports ---
@router.post("/analyze")
async def analyze_skin_image(
    file: UploadFile = File(...), 
    patient_id: int = None, # If doctor uploads
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Determine patient
    target_patient_id = current_user.id
    if current_user.role == "doctor" and patient_id:
        target_patient_id = patient_id
    elif current_user.role == "doctor" and not patient_id:
        # Doctor testing
        target_patient_id = current_user.id # Or handled as self-test
        
    contents = await file.read()
    
    # ML Prediction
    result = get_prediction(contents)
    
    # Get Patient Details
    patient = db.query(User).filter(User.id == target_patient_id).first()
    patient_name = patient.full_name if patient else "Unknown"
    
    # Gemini Report
    report_text = generate_medical_report(patient_name, result["prediction"], result["confidence"])
    
    # Save to DB
    new_report = Report(
        patient_id=target_patient_id,
        doctor_id=current_user.id if current_user.role == "doctor" else None,
        image_path=result["image_path"],
        grad_cam_path=result["grad_cam_path"],
        prediction=result["prediction"],
        confidence=result["confidence"],
        gemini_analysis=report_text
    )
    db.add(new_report)
    db.commit()
    db.refresh(new_report)
    
    return new_report

@router.get("/reports")
def get_reports(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if current_user.role == "patient":
        return db.query(Report).filter(Report.patient_id == current_user.id).all()
    elif current_user.role == "doctor":
        # Return reports created by this doctor OR all reports (depending on privacy policy, let's say all for now or specific patients)
        # For this requirement "view patients records", doctors likely see all or assigned. Let's show all for simplicity.
        return db.query(Report).all()
    elif current_user.role == "admin":
        return db.query(Report).all()

# --- Chat ---
@router.post("/chat")
def chat(request: ChatRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    response_text = chat_with_gemini(request.message, request.history)
    
    # Save history
    # Converting history to text or simple logging
    chat_entry = ChatHistory(
        user_id=current_user.id,
        message=request.message,
        response=response_text
    )
    db.add(chat_entry)
    db.commit()
    
    return {"response": response_text}
