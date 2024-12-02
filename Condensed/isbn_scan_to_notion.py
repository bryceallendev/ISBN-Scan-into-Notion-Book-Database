import requests
import json

import requests
from notion_client import Client

## Notion API Access

notion_token = "" # Should use a key management system instead; REPLACE BEFORE PLACING INTO VERSION CONTROL!!

#notion_token = f'{pd.inputs["notion"]["$auth"]["oauth_access_token"]}'
notion_authorization = f'Bearer {notion_token}'
notion_headers = {"Authorization": notion_authorization, "Notion-Version": '2022-06-28'}
notion_r = requests.get('https://api.notion.com/v1/users/me', headers=notion_headers)
notion = Client(auth=notion_token)

## PART ONE

## SPLIT INPUT INTO BARCODES
# Define the function to read ISBN numbers from a .txt file
def read_isbn_from_file(file_path):
    isbn_list = []
    
    # Open the file in read mode
    with open(file_path, 'r') as file:
        # Read each line from the file
        for line in file:
            # Strip any extra spaces or newlines
            isbn = line.strip()
            
            # Check if the line contains a valid ISBN number format (assuming all lines contain ISBNs)
            # If the ISBN format needs validation, you can add checks here
            if isbn:  # Add a basic check to ensure the line isn't empty
                isbn_list.append(isbn)
    
    return isbn_list

# Write each entry from an array to separate .txt files
# Loop through the entries and write each to a separate file
#for entry in entries:
    # Remove invalid characters from the filename (like slashes or spaces)
    #valid_file_name = re.sub(r'[^\w\-_\. ]', '_', entry)  # Replaces invalid characters with underscores

    # Define the file name for each entry using the ISBN
    #file_name = f'{valid_file_name}.txt'

    # Open the file in write mode and save the entry
    #with open(file_name, 'w') as file:
    #    file.write(entry)
    
    # Print confirmation
    #print(f'Written entry to {file_name}')


#def handler(pd: "pipedream"):
    # Reference data from previous steps
    #print(pd.steps["trigger"]["context"]["id"]) # File ID from Google Drive
input_file_path = r"C:\Users\ballen\Documents\GitHub\ISBN-Scan-into-Notion-Book-Database\Condensed\scanner.txt" # CHANGE TO WHERE THE INPUT FILE IS LOCATED

isbn_array = read_isbn_from_file(input_file_path) # Replace with direct file path
  
    # Return data for use in future steps
    #return {"foo": {"isbn": isbn_array}}

## GENERATE INDIVIDUAL BARCODE FILES (WILL REPLACE WITH A PROPER LOOP THROUGH THE ARRAY)
#import requests
#import json

#def handler(pd: "pipedream"):
    # Step 1: Retrieve the OAuth access token
    #token = f'{pd.inputs["google_drive"]["$auth"]["oauth_access_token"]}'
    #authorization = f'Bearer {token}'
    #headers = {"Authorization": authorization}

    # Step 2: Define Google Drive API URL for file upload
    #upload_url = "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart"
    #folder_id = "1PwTVuIyFju8RDZS8sxcVWom-4pMucBMC"
  
    #scanner_file = pd.steps["trigger"]["event"]["file"]["id"]
    #scanner_update_url = f"https://www.googleapis.com/upload/drive/v3/files/{scanner_file}?uploadType=media"

    # Step 3: Prepare the list of ISBN entries
    #isbn_entries = ['978-3-16-148410-0', '978-0-262-13472-9', '978-1-4028-9462-6']  # Example array
    #isbn_entries = pd.steps["Split_Input_into_Barcodes"]["$return_value"]["foo"]["isbn"]
  
    # Step 4: Loop through each ISBN entry and upload it to Google Drive as a .txt file
    #for entry in isbn_entries:
        # Step 4.1: Clean up the file name (replace invalid characters with underscores)
        #valid_file_name = ''.join(c if c.isalnum() or c in '-_.' else '_' for c in entry)

        # Step 4.2: Prepare the metadata
        #metadata = {
        #    "name": f"{valid_file_name}.txt",
        #    "mimeType": "text/plain",
        #    "parents": [folder_id]  # Specify the folder where the file will be uploaded
        #}

        # Step 4.3: Prepare the file content
        #file_content = entry
        #scanner_file_refresh = ""

        # Step 4.4: Create the multipart form-data body
        # The metadata is sent as application/json, and the file content is sent as text/plain
        #files = {
        #    'metadata': ('metadata', json.dumps(metadata), 'application/json'),
        #    'file': (f'{valid_file_name}.txt', file_content, 'text/plain')
        #}

        # Step 4.5: Send the POST request to upload the file
        #response = requests.post(upload_url, headers=headers, files=files)
        #scanner_refresh_response = requests.patch(scanner_update_url, headers=headers, data=scanner_file_refresh)

        # Step 4.6: Check the response and print the result
        #if response.status_code == 200:
        #    print(f"Uploaded file: {valid_file_name}.txt to Google Drive")
        #else:
        #    print(f"Failed to upload {valid_file_name}.txt. Error: {response.text}")

        # Step 4.7 Check the response for scanner input and print the result
        #if scanner_refresh_response.status_code == 200:
        #    print("Cleared the content of scanner.txt on Google Drive")
        #else:
        #    print(f"Failed to clear the content of scanner.txt. Error: {scanner_refresh_response.text}")

    #return {"status": "completed"}


## PART TWO
## READ FROM ISBN FILE (CAN BE REMOVED WITH A PROPER LOOP)
# Define the function to read ISBN numbers from a .txt file
#def read_isbn_from_file(file_path):
    #isbn_list = []
    
    # Open the file in read mode
    #with open(file_path, 'r') as file:
        # Read each line from the file
        #for line in file:
            # Strip any extra spaces or newlines
            #isbn = line.strip()
            
            # Check if the line contains a valid ISBN number format (assuming all lines contain ISBNs)
            # If the ISBN format needs validation, you can add checks here
            #if isbn:  # Add a basic check to ensure the line isn't empty
            #    isbn_list.append(isbn)
    
    #return isbn_list

#def handler(pd: "pipedream"):
    # Reference data from previous steps
    #print(pd.steps["trigger"]["context"]["id"])

    #isbn_array = read_isbn_from_file(pd.steps["download_file"]["$return_value"]["filePath"])
  
    # Return data for use in future steps
    #return {"foo": {"isbn": isbn_array}}


# Example usage
#file_path = 'isbn_numbers.txt'  # Replace with the path to your .txt file
#isbn_array = read_isbn_from_file(file_path)
#print(isbn_array)

## ISBNDB REQUEST
# ISBNDB API Endpoint
#isbndbURL = "https://api2.isbndb.com/book/{{steps.Read_from_ISBN_File.$return_value.foo.isbn[0]}}"; # Append with a value of from the isbn array (likely the start of the new loop)

isbndbURL = "https://api2.isbndb.com/book/" + isbn_array[0];

headers = {
    "Authorization": "56082_71668abeaf8d9a1b9edfd77343a71714",
    "Accept": "*/*",
    "User-Agent": "insomnia/5.12.4",
    "Host": "api2.isbndb.com"
}

# GET request to the ISBNDB API
response = requests.get(isbndbURL, headers=headers)

# Print ISBNDB reponse
if response.status_code == 200:
    book_data = response.json()
    print(book_data)
else:
    print("Error:", response.status_code)

#book_data_load = json.loads(book_data) #String In, Dictionary Out

#book_data_load = json.dumps(book_data) #Dictionary In, String Out

book_data_load = book_data

## MSRP CHECK
#def handler(pd: "pipedream"):
msrp_string = book_data_load["book"]["msrp"] #pd.steps["ISBNDB_Call"]["$return_value"]["book"]["msrp"]
msrp_number = float(msrp_string) if msrp_string else 0.00

    #return {"foo": {"msrp": msrp_number}}
    
## SEARCH BOOK LIBRARY DATABASE (NOTION)
# NEW CODE NEEDED
#book_library_database_id = "dd768fce-c062-4e4c-99c6-7f674c77e5ed"

try:
    isbn_exists_filter = notion.databases.query(
        database_id="dd768fce-c062-4e4c-99c6-7f674c77e5ed",  # Book Library Notion Database
        filter={
          "or": [
            { 
                "property": "ISBN 13", 
                "rich_text": 
                    { 
                        "contains": book_data_load["book"]["isbn13"] 
                    } 
            },
            { 
                "property": "ISBN 10", 
                "rich_text": 
                    { 
                        "contains": book_data_load["book"]["isbn10"] 
                    } 
            }
          ]
        }
    )
except Exception as e:
    print("Error querying for title and author: ", e)

## ADD OR UPDATE NOTION DATABASE CONDITIONALS
#import requests
#from notion_client import Client

#def handler(pd: "pipedream"):
#notion_token = f'{pd.inputs["notion"]["$auth"]["oauth_access_token"]}'
#notion_authorization = f'Bearer {notion_token}'
#notion_headers = {"Authorization": notion_authorization, "Notion-Version": '2022-06-28'}
#notion_r = requests.get('https://api.notion.com/v1/users/me', headers=notion_headers)
#notion = Client(auth=notion_token)


#If a Notion page is found with the right ISBN
search_results = isbn_exists_filter.get("results", [])
if search_results:
    page_id = search_results[0]["id"]
    print("Page ID: ", page_id)
    
    # Book Properties
    properties = {
        "ISBN 13": {
            "rich_text": [
                {
                    "text": {
                        "content": book_data_load["book"]["isbn13"]
                    }
                }
            ]
        },
        "MSRP": {
            "number": msrp_number
        },
        "For Future Review": {
            "checkbox": True
        }
    }
    
    
    # Only add "Publisher(s)" if it exists
    publishers = book_data_load["book"].get("publisher", None)
    
    if publishers:
        properties["Publisher(s)"] = {
            "multi_select": [
                {"name": book_data_load["book"]["publisher"].replace(",", "_")}
            ]
        }
    
    # Only add "Genres(s)" if it exists
    authors = book_data_load["book"].get("authors", None)
    
    if authors:
        properties["Author(s)"] = { 
            "multi_select": [
                {"name": author.replace(",", "_")} for author in book_data_load["book"]["authors"]
            ]
        }
    
    # Only add title_long as "Name" if it exists
    book_title = book_data_load["book"].get("title_long", None)
    
    if book_title:
        properties["Name"] = {
                "title": [
                    {
                        "text": {
                            "content": book_data_load["book"]["title_long"]
                        }
                    }
                ]
            }
    else:
        book_title = book_data_load["book"].get("title", None)
        
        if book_title:
            properties["Name"] = {
                    "title": [
                        {
                            "text": {
                                "content": book_data_load["book"]["title"]
                            }
                        }
                    ]
                }
    
    # Only add "Genres(s)" if it exists
    genres = book_data_load["book"].get("subjects", None)
    
    if genres:
        properties["Genre(s)"] = {
            "multi_select": [
                {"name": genre.replace(",", "_")} for genre in genres
            ]
        }
    
    # Only add "Type(s)" if it exists
    book_type = book_data_load["book"].get("binding", None)
    
    if book_type:
        properties["Type(s)"] = {
            "multi_select": [
                {"name": book_type}
            ]
        }
    
    
    # Only add "Page Count" if it exists
    page_count = book_data_load["book"].get("pages", None)
    
    
    if page_count:
        properties["Page Count"] = {
            "number": page_count
        }
    
    
    # Only add "Edition" if it exists
    edition = book_data_load["book"].get("edition", None)
    
    # Check if the edition is an integer, and if so, convert it to a string
    if isinstance(edition, int):
        edition = str(edition)
    
    if edition:
        properties["Edition"] = {
            "rich_text": [
                {
                    "text": {
                        "content": edition
                    }
                }
            ]
        }
        
    # Safely get the "date_published" field, and default to None if it doesn't exist
    publication_date = book_data_load["book"].get("date_published", None)
    
    # Check if the publication date is an integer (just a year), and if so, convert it to a string
    if isinstance(publication_date, int):
        publication_date = str(publication_date)

    # Only add the "Publication Date" property if the date is more than just a 4-digit year
    if publication_date and len(publication_date) > 4:
        properties["Publication Date"] = {
            "date": {
                "start": publication_date  # Make sure this is in the correct YYYY-MM-DD format
            }
        }
    
    # Only add "ISBN 10" if it exists
    isbn_10 = book_data_load["book"].get("isbn10", None)
    
    if isbn_10:
        properties["ISBN 10"] = {
        "rich_text": [
            {
                "text": {
                    "content": isbn_10
                }
            }
        ]
    }
    
    # Update the properties (example: updating a text and a number property)
    try:
        response = notion.pages.update(
            page_id=page_id,
            properties=properties
        )
        print("Update successful: ", response)
    except Exception as e:
        print("Error updating page: ", e)
#If a Notion page is not found with the right ISBN
else:
    print("No results found in Search_Book_Library_Database step.")
    
    filterResponse = None  # Initialized response

    try:
        filterResponse = notion.databases.query(
            database_id="dd768fce-c062-4e4c-99c6-7f674c77e5ed",  # Book Library Notion Database
            filter={
                "and": [
                    {
                        "property": "Author(s)",
                        "multi_select": {
                            "contains": book_data_load["book"]["authors"][0]
                        }
                    },
                    {
                        "property": "Name",
                        "title": {
                            "contains": book_data_load["book"]["title_long"]
                        }
                    }
                ]
            }
        )
    except Exception as e:
        print("Error querying for title and author: ", e)

    # Checking for results in filterResponse
    if filterResponse and filterResponse.get("results"):
        print("The book title and author found in Title_Author_Found step.")
        
        page_id = filterResponse.get("results")[0]["id"]
        print("Page ID: ", page_id)
        
        # Book Properties (excluding Edition)
        properties = {
            "ISBN 13": {
                "rich_text": [
                    {
                        "text": {
                            "content": book_data_load["book"]["isbn13"]
                        }
                    }
                ]
            },
            "MSRP": {
                "number": msrp_number
            },
            "For Future Review": {
                "checkbox": True
            }
        
        }
        
        # Only add "Publisher(s)" if it exists
        publishers = book_data_load["book"].get("publisher", None)
        
        if publishers:
            properties["Publisher(s)"] = {
                "multi_select": [
                    {"name": book_data_load["book"]["publisher"].replace(",", "_")}
                ]
            }
        
        # Only add "Genres(s)" if it exists
        authors = book_data_load["book"].get("authors", None)
        
        if authors:
            properties["Author(s)"] = { 
                "multi_select": [
                    {"name": author.replace(",", "_")} for author in book_data_load["book"]["authors"]
                ]
            }
        
        # Only add title_long as "Name" if it exists
        book_title = book_data_load["book"].get("title_long", None)
        
        if book_title:
            properties["Name"] = {
                    "title": [
                        {
                            "text": {
                                "content": book_data_load["book"]["title_long"]
                            }
                        }
                    ]
                }
        else:
            book_title = book_data_load["book"].get("title", None)
            
            if book_title:
                properties["Name"] = {
                        "title": [
                            {
                                "text": {
                                    "content": book_data_load["book"]["title"]
                                }
                            }
                        ]
                    }
        
        # Only add "Genres(s)" if it exists
        genres = book_data_load["book"].get("subjects", None)
        
        if genres:
            properties["Genre(s)"] = {
                "multi_select": [
                    {"name": genre.replace(",", "_")} for genre in genres
                ]
            }
        
        # Only add "Type(s)" if it exists
        book_type = book_data_load["book"].get("binding", None)
        
        if book_type:
            properties["Type(s)"] = {
                "multi_select": [
                    {"name": book_type}
                ]
            }
        
        
        # Only add "Page Count" if it exists
        page_count = book_data_load["book"].get("pages", None)
        
        
        if page_count:
            properties["Page Count"] = {
                "number": page_count
            }
        
        # Only add "Edition" if it exists
        edition = book_data_load["book"].get("edition", None)
        
        # Check if the edition is an integer, and if so, convert it to a string
        if isinstance(edition, int):
            edition = str(edition)
        
        if edition:
            properties["Edition"] = {
                "rich_text": [
                    {
                        "text": {
                            "content": edition
                        }
                    }
                ]
            }
        
        # Safely get the "date_published" field, and default to None if it doesn't exist
        publication_date = book_data_load["book"].get("date_published", None)
        
        # Check if the publication date is an integer (just a year), and if so, convert it to a string
        if isinstance(publication_date, int):
            publication_date = str(publication_date)

        # Only add the "Publication Date" property if the date is more than just a 4-digit year
        if publication_date and len(publication_date) > 4:
            properties["Publication Date"] = {
                "date": {
                    "start": publication_date  # Make sure this is in the correct YYYY-MM-DD format
                }
            }
        
        # Only add "ISBN 10" if it exists
        isbn_10 = book_data_load["book"].get("isbn10", None)
        
        if isbn_10:
            properties["ISBN 10"] = {
            "rich_text": [
                {
                    "text": {
                        "content": isbn_10
                    }
                }
            ]
        }
        
        # Update the properties (example: updating a text and a number property)
        try:
            response = notion.pages.update(
                page_id=page_id,
                properties=properties
            )
            print("Update successful: ", response)
        except Exception as e:
            print("Error updating page: ", e)
    else:
        print("No results found in Title_Author_Found step.")
        
        # Book Properties (excluding Edition)
        properties = {
            "ISBN 13": {
                "rich_text": [
                    {
                        "text": {
                            "content": book_data_load["book"]["isbn13"]
                        }
                    }
                ]
            },
            "MSRP": {
                "number": msrp_number
            },
            "For Future Review": {
                "checkbox": True
            },
            "Status": {
                "status": {
                    "name": "Ready to Start"
                }
            },
            "Number of Copies": {
                "number": 1
            }
        
        }
        
        # Only add "Publisher(s)" if it exists
        publishers = book_data_load["book"].get("publisher", None)
        
        if publishers:
            properties["Publisher(s)"] = {
                "multi_select": [
                    {"name": book_data_load["book"]["publisher"].replace(",", "_")}
                ]
            }
        
        # Only add "Genres(s)" if it exists
        authors = book_data_load["book"].get("authors", None)
        
        if authors:
            properties["Author(s)"] = { 
                "multi_select": [
                    {"name": author.replace(",", "_")} for author in book_data_load["book"]["authors"]
                ]
            }
        
        # Only add title_long as "Name" if it exists
        book_title = book_data_load["book"].get("title_long", None)
        
        if book_title:
            properties["Name"] = {
                    "title": [
                        {
                            "text": {
                                "content": book_data_load["book"]["title_long"]
                            }
                        }
                    ]
                }
        else:
            book_title = book_data_load["book"].get("title", None)
            
            if book_title:
                properties["Name"] = {
                        "title": [
                            {
                                "text": {
                                    "content": book_data_load["book"]["title"]
                                }
                            }
                        ]
                    }
        
        # Only add "Genres(s)" if it exists
        genres = book_data_load["book"].get("subjects", None)
        
        if genres:
            properties["Genre(s)"] = {
                "multi_select": [
                    {"name": genre.replace(",", "_")} for genre in genres
                ]
            }
        
        
        # Only add "Type(s)" if it exists
        book_type = book_data_load["book"].get("binding", None)
        
        if book_type:
            properties["Type(s)"] = {
                "multi_select": [
                    {"name": book_type}
                ]
            }
        
        # Only add "Page Count" if it exists
        page_count = book_data_load["book"].get("pages", None)
        
        
        if page_count:
            properties["Page Count"] = {
                "number": page_count
            }
        
        # Only add "Edition" if it exists
        edition = book_data_load["book"].get("edition", None)
        
        # Check if the edition is an integer, and if so, convert it to a string
        if isinstance(edition, int):
            edition = str(edition)
        
        if edition:
            properties["Edition"] = {
                "rich_text": [
                    {
                        "text": {
                            "content": edition
                        }
                    }
                ]
            }
        
        # Safely get the "date_published" field, and default to None if it doesn't exist
        publication_date = book_data_load["book"].get("date_published", None)
        
        # Check if the publication date is an integer (just a year), and if so, convert it to a string
        if isinstance(publication_date, int):
            publication_date = str(publication_date)

        # Only add the "Publication Date" property if the date is more than just a 4-digit year
        if publication_date and len(publication_date) > 4:
            properties["Publication Date"] = {
                "date": {
                    "start": publication_date  # Make sure this is in the correct YYYY-MM-DD format
                }
            }
        
        # Only add "ISBN 10" if it exists
        isbn_10 = book_data_load["book"].get("isbn10", None)
        
        if isbn_10:
            properties["ISBN 10"] = {
            "rich_text": [
                {
                    "text": {
                        "content": isbn_10
                    }
                }
            ]
        }
        
        # Database to add page to
        parent = {
            "type": "database_id",
            "database_id": "dd768fce-c062-4e4c-99c6-7f674c77e5ed"
        }
        
        # Add cover image as page content
        children = [
            {
                "object": "block",
                "type": "image",
                "image": {
                    "type": "external",
                    "external": {
                        "url": book_data_load["book"]["image"]
                    }
                }
            }
        ]
        
        # Create a page in the database with the correct properties
        try:
            response = notion.pages.create(
                parent=parent,
                properties=properties,
                children=children
            )
            
            print("New entry creation successful: ", response)
        except Exception as e:
            print("Error updating page: ", e)

open(input_file_path, 'w').close()

print(f"Input file cleared for new input.")
