from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException, Depends, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import text
import os
import shutil
import json
import pandas as pd
import datetime
from .database import get_db, engine, SessionLocal
from . import models, services
from .services import upload_progress, process_excel_to_db

# Initialize DB tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI()

# Enable CORS for Vue frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.get("/")
def read_root():
    return {"message": "Excel Compare Tool API"}

@app.post("/upload/{file_type}")
async def upload_file(
    file_type: str, 
    file: UploadFile = File(...), 
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: Session = Depends(get_db)
):
    if file_type not in ['main', 'compare']:
        raise HTTPException(status_code=400, detail="Invalid file type. Must be 'main' or 'compare'")
    
    file_path = os.path.join(UPLOAD_DIR, f"{file_type}_{file.filename}")
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    background_tasks.add_task(run_process_task, file_path, file_type)
    
    return {"filename": file.filename, "status": "upload_received"}

def run_process_task(file_path, file_type):
    db = SessionLocal()
    try:
        process_excel_to_db(file_path, file_type, db)
    finally:
        db.close()

@app.get("/progress")
def get_progress():
    return upload_progress

@app.get("/files-status")
def get_files_status(db: Session = Depends(get_db)):
    records = db.query(models.FileRecord).all()
    return {
        "main": next((r for r in records if r.file_type == "main"), None),
        "compare": next((r for r in records if r.file_type == "compare"), None)
    }

@app.post("/reset-all")
def reset_all_data(db: Session = Depends(get_db)):
    """
    Clears all data from the database.
    """
    db.query(models.WorkItem).delete()
    db.query(models.MainTable).delete()
    db.query(models.CompareTable).delete()
    db.query(models.FileRecord).delete()
    db.commit()
    
    # Reset progress trackers
    upload_progress["main"] = {"status": "idle", "percent": 0, "total": 0, "processed": 0}
    upload_progress["compare"] = {"status": "idle", "percent": 0, "total": 0, "processed": 0}
    
    return {"status": "cleared"}

@app.get("/work-stats")
def get_work_stats(db: Session = Depends(get_db)):
    total = db.query(models.WorkItem).count()
    completed = db.query(models.WorkItem).filter(models.WorkItem.status == "completed").count()
    return {"total": total, "completed": completed, "remaining": total - completed}

# --- Comparison Logic Endpoints ---

@app.get("/work-item/next")
def get_next_work_item(db: Session = Depends(get_db)):
    item = db.query(models.WorkItem).filter(models.WorkItem.status == "pending").order_by(models.WorkItem.id).first()
    
    if not item:
        return {"status": "all_done"}
    
    main_row = item.main_row
    main_data = json.loads(main_row.full_json) if main_row.full_json else {}
    
    call_number = main_row.call_number
    matches = db.query(models.CompareTable).filter(models.CompareTable.call_number == call_number).all()
    
    compare_candidates = []
    for m in matches:
        compare_candidates.append({
            "id": m.id,
            "row_index": m.row_index,
            "data": json.loads(m.full_json) if m.full_json else {}
        })
        
    return {
        "work_item_id": item.id,
        "main_row_index": main_row.row_index,
        "call_number": call_number,
        "main_data": main_data,
        "compare_candidates": compare_candidates,
        "status": "pending"
    }

@app.post("/work-item/{item_id}/save")
def save_work_item(item_id: int, result_data: dict = Body(...), db: Session = Depends(get_db)):
    item = db.query(models.WorkItem).filter(models.WorkItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Work item not found")
        
    item.result_json = json.dumps(result_data, ensure_ascii=False)
    item.status = "completed"
    item.updated_at = datetime.datetime.now()
    db.commit()
    
    return {"status": "success"}

@app.get("/work-item/{item_id}")
def get_work_item(item_id: int, db: Session = Depends(get_db)):
    item = db.query(models.WorkItem).filter(models.WorkItem.id == item_id).first()
    if not item:
         raise HTTPException(status_code=404, detail="Work item not found")
    
    main_row = item.main_row
    main_data = json.loads(main_row.full_json) if main_row.full_json else {}
    
    call_number = main_row.call_number
    matches = db.query(models.CompareTable).filter(models.CompareTable.call_number == call_number).all()
    compare_candidates = [
        {"id": m.id, "row_index": m.row_index, "data": json.loads(m.full_json)} for m in matches
    ]
    
    return {
        "work_item_id": item.id,
        "call_number": call_number,
        "main_data": main_data,
        "compare_candidates": compare_candidates,
        "result_data": json.loads(item.result_json) if item.result_json else None,
        "status": item.status
    }

# --- Results & Export ---

@app.get("/results")
def get_results(page: int = 1, limit: int = 20, db: Session = Depends(get_db)):
    offset = (page - 1) * limit
    query = db.query(models.WorkItem).filter(models.WorkItem.status == "completed").order_by(models.WorkItem.updated_at.desc())
    total = query.count()
    items = query.offset(offset).limit(limit).all()
    
    results = []
    for item in items:
        # Extract specific fields for display if available in result_json
        result_data = json.loads(item.result_json) if item.result_json else {}
        # Try to find these keys in the result, or fall back to main row data if result is partial (though result should be full)
        # Actually for display we want the FINAL result.
        
        # Helper to case-insensitive find key
        def get_val(data, key_part):
            for k, v in data.items():
                if key_part in k:
                    return v
            return ""

        results.append({
            "id": item.id,
            "call_number": item.main_row.call_number,
            "updated_at": item.updated_at,
            "title": get_val(result_data, "題名") or get_val(result_data, "题名"),
            "author": get_val(result_data, "撰者"),
            "volume": get_val(result_data, "冊數") or get_val(result_data, "册数"),
            "version": get_val(result_data, "版本"),
            "result_data": result_data
        })
        
    return {"total": total, "items": results, "page": page, "limit": limit}

@app.get("/export")
def export_results(db: Session = Depends(get_db)):
    """
    Exports all completed items to Excel.
    """
    items = db.query(models.WorkItem).filter(models.WorkItem.status == "completed").all()
    
    if not items:
        raise HTTPException(status_code=400, detail="No completed items to export")
        
    data_list = []
    for item in items:
        if item.result_json:
            row = json.loads(item.result_json)
            data_list.append(row)
            
    df = pd.DataFrame(data_list)
    
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"export_result_{timestamp}.xlsx"
    filepath = os.path.join(UPLOAD_DIR, filename)
    
    df.to_excel(filepath, index=False)
    
    return FileResponse(filepath, filename=filename, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
