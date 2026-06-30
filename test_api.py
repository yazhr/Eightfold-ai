"""
Test script for the candidate transformer API
"""
import requests
import json
import os

# Get the project root directory
project_root = os.path.dirname(os.path.abspath(__file__))

files = {
    'csv_file': open(os.path.join(project_root, 'input', 'candidates_sample.csv'), 'rb'),
    'resume_file': open(os.path.join(project_root, 'input', 'test_resume.txt'), 'rb'),
}
data = {'github_username': 'octocat'}

print("Testing API at http://127.0.0.1:8080/process-candidate...")
print("-" * 60)

try:
    response = requests.post(
        'http://127.0.0.1:8080/process-candidate',
        files=files,
        data=data,
        timeout=10
    )

    print(f"Status Code: {response.status_code}")
    print("-" * 60)
    
    if response.status_code == 200:
        result = response.json()
        print("✓ API Response (formatted JSON):")
        print(json.dumps(result, indent=2))
    else:
        print(f"✗ Error: {response.text}")
        
except requests.exceptions.ConnectionError:
    print("✗ Connection Error: Cannot reach http://127.0.0.1:8080")
    print("  Make sure the API server is running: python api.py")
except Exception as e:
    print(f"✗ Error: {e}")
