import requests
import time
import os

BASE_URL = "http://localhost:8001"

def upload_file(file_path, type_):
    print(f"Uploading {file_path} as {type_}...")
    with open(file_path, 'rb') as f:
        response = requests.post(f"{BASE_URL}/upload/{type_}", files={"file": f})
    print(response.json())

def check_progress():
    while True:
        response = requests.get(f"{BASE_URL}/progress")
        data = response.json()
        print(f"Progress: {data}")
        if data['main']['status'] == 'completed' and data['compare']['status'] == 'completed':
            break
        if data['main']['status'] == 'error' or data['compare']['status'] == 'error':
            print("Error occurred!")
            break
        time.sleep(1)

def check_stats():
    response = requests.get(f"{BASE_URL}/work-stats")
    print("Work Stats:", response.json())

if __name__ == "__main__":
    # Ensure server is running first!
    try:
        requests.get(BASE_URL)
    except:
        print("Server not running. Please start it.")
        exit(1)

    # Use the files in current directory
    if os.path.exists("主表.xlsx"):
        upload_file("主表.xlsx", "main")
    
    if os.path.exists("对比表.xlsx"):
        upload_file("对比表.xlsx", "compare")

    check_progress()
    check_stats()
