import pandas as pd
import json
import logging
from sqlalchemy.orm import Session
from sqlalchemy import text
from .models import MainTable, CompareTable, FileRecord, WorkItem
from .database import SessionLocal
from openpyxl import load_workbook
import datetime

logger = logging.getLogger(__name__)

# Simple in-memory progress tracker
upload_progress = {
    "main": {"status": "idle", "percent": 0, "total": 0, "processed": 0},
    "compare": {"status": "idle", "percent": 0, "total": 0, "processed": 0}
}

def find_call_number_column_index(headers):
    """Finds the column index for Call Number (索书号/索書號)"""
    candidates = ["索书号", "索書號"]
    for idx, col in enumerate(headers):
        if col and any(c in str(col) for c in candidates):
            return idx
    return None

def process_excel_to_db(file_path: str, file_type: str, db: Session):
    """
    Reads excel using openpyxl in read_only mode and saves to SQLite.
    file_type: 'main' or 'compare'
    """
    try:
        progress_key = file_type
        upload_progress[progress_key] = {"status": "processing", "percent": 0, "total": 0, "processed": 0}
        
        # 1. Clear existing data
        if file_type == 'main':
            db.query(WorkItem).delete()
            db.query(MainTable).delete()
        else:
            db.query(CompareTable).delete()
        
        db.query(FileRecord).filter(FileRecord.file_type == file_type).delete()
        db.commit()

        # 2. Open Workbook in Read-Only mode
        wb = load_workbook(filename=file_path, read_only=True, data_only=True)
        ws = wb.active
        
        # Get max_row is sometimes unreliable in read_only mode, but let's try
        total_rows = ws.max_row
        if not total_rows:
            # Fallback estimation or counting?
            # For now assume large
            total_rows = 100000 
            
        upload_progress[progress_key]["total"] = total_rows
        
        # 3. Read Rows
        rows = ws.iter_rows(values_only=True)
        
        # Get Headers
        try:
            headers = next(rows)
        except StopIteration:
            raise ValueError("Empty file")

        call_col_idx = find_call_number_column_index(headers)
        if call_col_idx is None:
             raise ValueError(f"Could not find '索书号' or '索書號' column in {file_path}")

        # Map headers to verify structure
        header_map = {i: h for i, h in enumerate(headers) if h is not None}
        
        chunk_size = 1000
        db_objects = []
        processed_count = 0
        
        for i, row in enumerate(rows):
            # i starts at 0, which is actually row 2 in Excel (since we skipped header)
            # row is a tuple of values
            
            # Skip empty rows
            if not any(row):
                continue
                
            call_val = str(row[call_col_idx]).strip() if row[call_col_idx] is not None else ""
            
            # Create Dictionary for JSON
            row_dict = {}
            for col_idx, val in enumerate(row):
                col_name = header_map.get(col_idx, f"col_{col_idx}")
                # Handle datetime serialization
                if isinstance(val, (datetime.datetime, datetime.date)):
                    val = val.isoformat()
                row_dict[col_name] = val
                
            row_json = json.dumps(row_dict, ensure_ascii=False)
            
            # File row index: i + 2 (header is 1, so first data row is 2)
            file_row_index = i + 2 
            
            if file_type == 'main':
                obj = MainTable(
                    row_index=file_row_index,
                    call_number=call_val,
                    full_json=row_json
                )
                db_objects.append(obj)
            else:
                obj = CompareTable(
                    row_index=file_row_index,
                    call_number=call_val,
                    full_json=row_json
                )
                db_objects.append(obj)
            
            if len(db_objects) >= chunk_size:
                db.bulk_save_objects(db_objects)
                db.commit()
                db_objects = []
                
                processed_count += chunk_size
                upload_progress[progress_key]["processed"] = processed_count
                if total_rows > 0:
                    upload_progress[progress_key]["percent"] = int((processed_count / total_rows) * 100)

        # Save remaining
        if db_objects:
            db.bulk_save_objects(db_objects)
            db.commit()
            processed_count += len(db_objects)
            upload_progress[progress_key]["processed"] = processed_count

        # 4. If Main table, populate WorkItems
        if file_type == 'main':
            # Use text() for raw SQL
            db.execute(
                text("INSERT INTO work_items (main_table_id, status) SELECT id, 'pending' FROM main_table")
            )
            db.commit()

        # 5. Update File Record
        record = FileRecord(file_type=file_type, filename=file_path, total_rows=processed_count)
        db.add(record)
        db.commit()
        
        upload_progress[progress_key]["status"] = "completed"
        upload_progress[progress_key]["percent"] = 100
        
    except Exception as e:
        logger.error(f"Error processing {file_type}: {e}")
        upload_progress[progress_key]["status"] = "error"
        # Print for debugging
        print(f"ERROR in processing: {e}")
        raise e
