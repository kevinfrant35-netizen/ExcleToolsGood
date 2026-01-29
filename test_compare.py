import requests
import json

BASE_URL = "http://localhost:8001"

def test_next_item():
    print("Fetching next item...")
    response = requests.get(f"{BASE_URL}/work-item/next")
    if response.status_code != 200:
        print("Error:", response.text)
        return
    
    data = response.json()
    if data.get('status') == 'all_done':
        print("All work done!")
        return

    print(f"Work Item ID: {data['work_item_id']}")
    print(f"Call Number: {data['call_number']}")
    print(f"Main Data Keys: {list(data['main_data'].keys())}")
    print(f"Compare Candidates: {len(data['compare_candidates'])}")
    if data['compare_candidates']:
        print(f"First Candidate Keys: {list(data['compare_candidates'][0]['data'].keys())}")

if __name__ == "__main__":
    test_next_item()
