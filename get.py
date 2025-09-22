import requests
import time
import json
import os
import csv

class OpenElisAPI:
    def __init__(self, base_url, username, password, outfile="pending_tests.txt"):
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password
        self.outfile = outfile
        self.seen_tests = set()  

    def get_pending_tests(self):
        """Fetch pending tests from OpenELIS."""
        url = f"{self.base_url}/pendingtests.do"
        payload = {
            "loginName": self.username,
            "password": self.password
        }
        response = requests.get(url, params=payload, timeout=10)
        if response.status_code == 200:
            try:
                return response.json()
            except Exception as e:
                print(f"[ERROR] JSON parse failed: {e}")
                return None
        else:
            print(f"[ERROR] Status {response.status_code}: {response.text[:200]}")
            return None

    def save_new_tests(self, tests):
        """Save unseen tests to a file."""
        new_entries = []
        for test in tests:
            key = (test.get("analysisId"), test.get("testId"))
            if key not in self.seen_tests:
                self.seen_tests.add(key)
                new_entries.append(test)

        if new_entries:
            with open(self.outfile, "a", encoding="utf-8") as f:
                for entry in new_entries:
                    f.write(json.dumps(entry, ensure_ascii=False) + "\n")
            print(f"[INFO] Saved {len(new_entries)} new tests")
        else:
            print("[INFO] No new tests found")
        return new_entries
    def create_csv_for_upload(self, tests, filename="results.csv"):
        """Create CSV for updatetestresult.do payload."""
        if not tests:
            return None

        with open(filename, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(["analysisId", "testId", "resultValue", "resultType"])

            for test in tests:
                writer.writerow([
                test.get("analysisId", ""),
                test.get("testId", ""),
                test.get("resultValue", "6.5"),  # default dummy value
                test.get("resultType", "R")      # default "R" (Result)
                ])
        return filename


    def do_upload(self, csv_file):
        """Upload results to /updatetestresult.do."""
        url = f"{self.base_url}/updatetestresult.do"
        if not os.path.exists(csv_file):
            print(f"[ERROR] File not found: {csv_file}")
            return None

        with open(csv_file, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                payload = {
                    "analysisId": row["analysisId"],
                    "testId": row["testId"],
                    "resultValue": row["resultValue"],
                    "resultType": row["resultType"]
                }
                try:
                    response = requests.post(url, json=payload, timeout=10) 
                    if response.status_code == 200:
                        print(f"[INFO] Uploaded testId {row['testId']} successfully")
                    else:
                        print(f"[ERROR] Upload failed ({response.status_code}): {response.text[:200]}")
                except Exception as e:
                    print(f"[ERROR] Exception uploading testId {row['testId']}: {e}")
    
    def run_loop(self, interval=15, auto_upload=False, csv_file="results.csv"):
        """Run polling loop every `interval` seconds, with optional auto-upload."""
        print(f"[INFO] Starting polling loop every {interval}s...")
        while True:
            try:
                data = self.get_pending_tests()
                if data and data.get("status") == "success":
                    tests = data.get("data", [])
                    new_tests=self.save_new_tests(tests)

                    # Auto-upload logic
                    if auto_upload and tests:
                        csv_file = self.create_csv_for_upload(new_tests)
                        if csv_file:
                            print("[INFO] Uploading results file...")
                            self.do_upload(csv_file)

                else:
                    print("[WARN] No valid data received")
            except Exception as e:
                print(f"[ERROR] {e}")
            time.sleep(interval)


if __name__ == "__main__":
    api = OpenElisAPI(
        base_url="http://localhost:8052/openelis",   
        username="admin",
        password="adminADMIN!"
    )
    # Run loop, upload automatically when pending tests exist
    api.run_loop(interval=15, auto_upload=True, csv_file="results.csv")