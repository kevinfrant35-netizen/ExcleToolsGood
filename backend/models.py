from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
import datetime
from .database import Base

class FileRecord(Base):
    __tablename__ = "file_records"
    id = Column(Integer, primary_key=True, index=True)
    file_type = Column(String, unique=True)  # 'main' or 'compare'
    filename = Column(String)
    total_rows = Column(Integer, default=0)
    uploaded_at = Column(DateTime, default=datetime.datetime.now)

class MainTable(Base):
    __tablename__ = "main_table"
    id = Column(Integer, primary_key=True, index=True)
    row_index = Column(Integer, index=True) # Excel row number
    call_number = Column(String, index=True) # 索书号
    full_json = Column(Text) 

class CompareTable(Base):
    __tablename__ = "compare_table"
    id = Column(Integer, primary_key=True, index=True)
    row_index = Column(Integer, index=True)
    call_number = Column(String, index=True)
    full_json = Column(Text)

class WorkItem(Base):
    """
    Represents a comparison task for each row in the MainTable.
    """
    __tablename__ = "work_items"
    id = Column(Integer, primary_key=True, index=True)
    main_table_id = Column(Integer, ForeignKey("main_table.id"), unique=True)
    status = Column(String, default="pending") # pending, skipped, completed
    
    # Store the user's final decision for this row
    result_json = Column(Text, nullable=True) 
    updated_at = Column(DateTime, default=datetime.datetime.now, onupdate=datetime.datetime.now)

    main_row = relationship("MainTable")
