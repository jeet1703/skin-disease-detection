from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime, Text, Float
from sqlalchemy.orm import relationship
from datetime import datetime
from backend.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    role = Column(String)  # admin, doctor, patient
    is_active = Column(Boolean, default=True)
    
    reports = relationship("Report", back_populates="patient", foreign_keys="Report.patient_id")
    created_reports = relationship("Report", back_populates="doctor", foreign_keys="Report.doctor_id")

class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("users.id"))
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=True) # If uploaded by doctor
    
    image_path = Column(String)
    grad_cam_path = Column(String, nullable=True)
    
    prediction = Column(String)
    confidence = Column(Float)
    
    gemini_analysis = Column(Text) # The AI report
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    patient = relationship("User", foreign_keys=[patient_id], back_populates="reports")
    doctor = relationship("User", foreign_keys=[doctor_id], back_populates="created_reports")

class ChatHistory(Base):
    __tablename__ = "chat_history"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    message = Column(Text)
    response = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User")
