import requests
import time
from requests.auth import HTTPBasicAuth
import json
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
def fetch_data():
    """Fetch data from API"""
    url = "https://localhost/api/OpenELIS-Global/rest/home-dashboard/ORDERS_IN_PROGRESS"
    username = "admin"
    password = "adminADMIN!"
    
    try:
        response = requests.get(url, auth=HTTPBasicAuth(username, password), verify=False)
        session_id = response.cookies['JSESSIONID']
        return response.text , session_id
    except Exception as e:
        print(f" Fetch error: {e}")
        return None ,None

def save_data(data):
    """Save data to txt file"""
    if data is None:
        return None
        
    filename = f"pending_tests1.txt"
    
    try:
        with open(filename, 'w') as file:
            file.write(data)
        print(f" Saved: {filename}")
        return filename
    except Exception as e:
        print(f" Save error: {e}")
        return None
def load_pending_tests():
    """Load pending tests from txt file"""
    try:
        with open("pending_tests1.txt", 'r') as file:
            data = json.load(file)
        return data
    except Exception as e:
        print(f" Load error: {e}")
        return None
    
def update_results(session_id):
    """Update results to API"""
    pending_data = load_pending_tests()
    if not pending_data:
        print("No pending data to update")
        return None

    url = "https://localhost/api/OpenELIS-Global/rest/LogbookResults"
    headers = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "Authorization": "Basic YWRtaW46YWRtaW5BRE1JTiE="
}


    test_result_list = []
    for item in pending_data.get("displayItems", []):
        test_entry = {
            "accessionNumber": item.get("labNumber"),
            "testDate": item.get("orderDate"),
            "testName": item.get("testName"),
            "testId": item.get("id"),
            "resultValue": "7.2",  #  update this dynamically if needed
            "unitsOfMeasure": "mille/mm3", 
            "resultType": "N",
            "isModified": True,
            "analysisId": item.get("id"),
            "analysisStatusId": "4",
            "valid": True,
            "normal": True,
            "remove": "no",
            "sampleType": "Whole Blood",
            "id": "0"
        }
        test_result_list.append(test_entry)

    payload = {
        "formName": "LogbookResultsForm",
        "formMethod": "POST",
        "paging": pending_data.get("paging", {}),
        "accessionNumber": test_result_list[0]["accessionNumber"] if test_result_list else "",
        "currentDate": time.strftime("%d/%m/%Y"),
        "testResult": test_result_list,
        "searchFinished": True
    }
    cookies = {
        "JSESSIONID": session_id
    }
    # Print payload in correct JSON format
    print(json.dumps(payload, indent=2))

    try:
        response = requests.post(
            url,
            headers=headers,
            cookies=cookies,
            json=payload,
            verify=False
        )
        if response.status_code == 200:
            print("Update successful")
        else:
            print("Update failed, check server logs")
        return response.text
    except Exception as e:
        print(f"Update error: {e}")
        return None


def start_fetching():
    """Fetch every 15 seconds"""
    try:
        while True:
            data, session_id = fetch_data()
            print("\nFetched data from API:\n", data, "\n")
            # Save data
            save_data(data)
            # Update results
            res = update_results(session_id)
            print("Update API response:", res)

            # # Wait 15 seconds
            time.sleep(15)
            
    except Exception as e:
        print("Error:", e)

if __name__ == "__main__":
    start_fetching()