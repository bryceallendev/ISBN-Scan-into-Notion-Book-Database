import requests
import json

def handler(pd: "pipedream"):
    # Step 1: Retrieve the OAuth access token
    token = f'{pd.inputs["google_drive"]["$auth"]["oauth_access_token"]}'
    authorization = f'Bearer {token}'
    headers = {"Authorization": authorization}

    # Step 2: Define Google Drive API URL for file upload
    upload_url = "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart"
    folder_id = "1PwTVuIyFju8RDZS8sxcVWom-4pMucBMC"
  
    scanner_file = pd.steps["trigger"]["event"]["file"]["id"]
    scanner_update_url = f"https://www.googleapis.com/upload/drive/v3/files/{scanner_file}?uploadType=media"

    # Step 3: Prepare the list of ISBN entries
    #isbn_entries = ['978-3-16-148410-0', '978-0-262-13472-9', '978-1-4028-9462-6']  # Example array
    isbn_entries = pd.steps["Split_Input_into_Barcodes"]["$return_value"]["foo"]["isbn"]
  
    # Step 4: Loop through each ISBN entry and upload it to Google Drive as a .txt file
    for entry in isbn_entries:
        # Step 4.1: Clean up the file name (replace invalid characters with underscores)
        valid_file_name = ''.join(c if c.isalnum() or c in '-_.' else '_' for c in entry)

        # Step 4.2: Prepare the metadata
        metadata = {
            "name": f"{valid_file_name}.txt",
            "mimeType": "text/plain",
            "parents": [folder_id]  # Specify the folder where the file will be uploaded
        }

        # Step 4.3: Prepare the file content
        file_content = entry
        scanner_file_refresh = ""

        # Step 4.4: Create the multipart form-data body
        # The metadata is sent as application/json, and the file content is sent as text/plain
        files = {
            'metadata': ('metadata', json.dumps(metadata), 'application/json'),
            'file': (f'{valid_file_name}.txt', file_content, 'text/plain')
        }

        # Step 4.5: Send the POST request to upload the file
        response = requests.post(upload_url, headers=headers, files=files)
        scanner_refresh_response = requests.patch(scanner_update_url, headers=headers, data=scanner_file_refresh)

        # Step 4.6: Check the response and print the result
        if response.status_code == 200:
            print(f"Uploaded file: {valid_file_name}.txt to Google Drive")
        else:
            print(f"Failed to upload {valid_file_name}.txt. Error: {response.text}")

        # Step 4.7 Check the response for scanner input and print the result
        if scanner_refresh_response.status_code == 200:
            print("Cleared the content of scanner.txt on Google Drive")
        else:
            print(f"Failed to clear the content of scanner.txt. Error: {scanner_refresh_response.text}")

    return {"status": "completed"}
