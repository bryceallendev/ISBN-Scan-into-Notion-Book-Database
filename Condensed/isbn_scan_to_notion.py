import requests
import json

import requests
from notion_client import Client

## Notion API Access

notion_token = "" # Should use a key management system instead; REPLACE BEFORE PLACING INTO VERSION CONTROL!!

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

input_file_path = r"C:\Users\ballen\Documents\GitHub\ISBN-Scan-into-Notion-Book-Database\Condensed\scanner.txt" # CHANGE TO WHERE THE INPUT FILE IS LOCATED

isbn_array = read_isbn_from_file(input_file_path)

## LOOP BEGINS HERE

## ISBNDB REQUEST
# ISBNDB API Endpoint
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

# Validate the value for the book's MSRP
msrp_string = book_data["book"]["msrp"]
msrp_number = float(msrp_string) if msrp_string else 0.00
    
## SEARCH BOOK LIBRARY DATABASE (NOTION)
try:
    isbn_exists_filter = notion.databases.query(
        database_id="dd768fce-c062-4e4c-99c6-7f674c77e5ed",  # Book Library Notion Database # IF SCRIPT IS SHARED, THIS WILL NEED TO BE CHANGED
        filter={
          "or": [
            { 
                "property": "ISBN 13", 
                "rich_text": 
                    { 
                        "contains": book_data["book"]["isbn13"] 
                    } 
            },
            { 
                "property": "ISBN 10", 
                "rich_text": 
                    { 
                        "contains": book_data["book"]["isbn10"] 
                    } 
            }
          ]
        }
    )
except Exception as e:
    print("Error querying for title and author: ", e)

## ADD OR UPDATE NOTION

## DATABASE ENTRY PROPERTIES

# Base Properties
properties = {
    "ISBN 13": {
        "rich_text": [
            {
                "text": {
                    "content": book_data["book"]["isbn13"]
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
# Conditional Properties

# Only add "Publisher(s)" if it exists
publishers = book_data["book"].get("publisher", None)

if publishers:
    properties["Publisher(s)"] = {
        "multi_select": [
            {"name": book_data["book"]["publisher"].replace(",", "_")}
        ]
    }

# Only add "Genres(s)" if it exists
authors = book_data["book"].get("authors", None)

if authors:
    properties["Author(s)"] = { 
        "multi_select": [
            {"name": author.replace(",", "_")} for author in book_data["book"]["authors"]
        ]
    }

# Only add title_long as "Name" if it exists
book_title = book_data["book"].get("title_long", None)

if book_title:
    properties["Name"] = {
            "title": [
                {
                    "text": {
                        "content": book_data["book"]["title_long"]
                    }
                }
            ]
        }
else:
    book_title = book_data["book"].get("title", None)
    
    if book_title:
        properties["Name"] = {
                "title": [
                    {
                        "text": {
                            "content": book_data["book"]["title"]
                        }
                    }
                ]
            }

# Only add "Genres(s)" if it exists
genres = book_data["book"].get("subjects", None)

if genres:
    properties["Genre(s)"] = {
        "multi_select": [
            {"name": genre.replace(",", "_")} for genre in genres
        ]
    }

# Only add "Type(s)" if it exists
book_type = book_data["book"].get("binding", None)

if book_type:
    properties["Type(s)"] = {
        "multi_select": [
            {"name": book_type}
        ]
    }


# Only add "Page Count" if it exists
page_count = book_data["book"].get("pages", None)


if page_count:
    properties["Page Count"] = {
        "number": page_count
    }


# Only add "Edition" if it exists
edition = book_data["book"].get("edition", None)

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
publication_date = book_data["book"].get("date_published", None)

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
isbn_10 = book_data["book"].get("isbn10", None)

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

#If a Notion page is found with the right ISBN
search_results = isbn_exists_filter.get("results", [])

if search_results:
    page_id = search_results[0]["id"]
    print("Page ID: ", page_id)
    
    # Book Properties
    #properties = {
    #    "ISBN 13": {
    #        "rich_text": [
    #            {
    #                "text": {
    #                    "content": book_data["book"]["isbn13"]
    #                }
    #            }
    #        ]
    #    },
    #    "MSRP": {
    #        "number": msrp_number
    #    },
    #    "For Future Review": {
    #        "checkbox": True
    #    }
    #}
    
    
    # Only add "Publisher(s)" if it exists
    #publishers = book_data["book"].get("publisher", None)
    
    #if publishers:
    #    properties["Publisher(s)"] = {
    #        "multi_select": [
    #            {"name": book_data["book"]["publisher"].replace(",", "_")}
    #        ]
    #    }
    
    # Only add "Genres(s)" if it exists
    #authors = book_data["book"].get("authors", None)
    
    #if authors:
    #    properties["Author(s)"] = { 
    #        "multi_select": [
    #            {"name": author.replace(",", "_")} for author in book_data["book"]["authors"]
    #        ]
    #    }
    
    # Only add title_long as "Name" if it exists
    #book_title = book_data["book"].get("title_long", None)
    
    #if book_title:
    #    properties["Name"] = {
    #            "title": [
    #                {
    #                    "text": {
    #                        "content": book_data["book"]["title_long"]
    #                    }
    #                }
    #            ]
    #        }
    #else:
    #    book_title = book_data["book"].get("title", None)
    #    
    #    if book_title:
    #        properties["Name"] = {
    #                "title": [
    #                    {
    #                        "text": {
    #                            "content": book_data["book"]["title"]
    #                        }
    #                    }
    #                ]
    #            }
    
    # Only add "Genres(s)" if it exists
    #genres = book_data["book"].get("subjects", None)
    
    #if genres:
    #    properties["Genre(s)"] = {
    #        "multi_select": [
    #            {"name": genre.replace(",", "_")} for genre in genres
    #        ]
    #    }
    
    # Only add "Type(s)" if it exists
    #book_type = book_data["book"].get("binding", None)
    
    #if book_type:
    #    properties["Type(s)"] = {
    #        "multi_select": [
    #            {"name": book_type}
    #        ]
    #    }
    
    
    # Only add "Page Count" if it exists
    #page_count = book_data["book"].get("pages", None)
    
    
    #if page_count:
    #    properties["Page Count"] = {
    #        "number": page_count
    #    }
    
    
    # Only add "Edition" if it exists
    #edition = book_data["book"].get("edition", None)
    
    # Check if the edition is an integer, and if so, convert it to a string
    #if isinstance(edition, int):
    #    edition = str(edition)
    
    #if edition:
    #    properties["Edition"] = {
    #        "rich_text": [
    #            {
    #                "text": {
    #                    "content": edition
    #                }
    #            }
    #        ]
    #    }
        
    # Safely get the "date_published" field, and default to None if it doesn't exist
    #publication_date = book_data["book"].get("date_published", None)
    
    # Check if the publication date is an integer (just a year), and if so, convert it to a string
    #if isinstance(publication_date, int):
    #    publication_date = str(publication_date)

    # Only add the "Publication Date" property if the date is more than just a 4-digit year
    #if publication_date and len(publication_date) > 4:
    #    properties["Publication Date"] = {
    #        "date": {
    #            "start": publication_date  # Make sure this is in the correct YYYY-MM-DD format
    #        }
    #    }
    
    # Only add "ISBN 10" if it exists
    #isbn_10 = book_data["book"].get("isbn10", None)
    
    #if isbn_10:
    #    properties["ISBN 10"] = {
    #    "rich_text": [
    #        {
    #            "text": {
    #                "content": isbn_10
    #            }
    #        }
    #    ]
    #}
    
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
                            "contains": book_data["book"]["authors"][0]
                        }
                    },
                    {
                        "property": "Name",
                        "title": {
                            "contains": book_data["book"]["title_long"]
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
        
        # Book Properties
        #properties = {
        #    "ISBN 13": {
        #        "rich_text": [
        #            {
        #                "text": {
        #                    "content": book_data["book"]["isbn13"]
        #                }
        #            }
        #        ]
        #    },
        #    "MSRP": {
        #        "number": msrp_number
        #    },
        #    "For Future Review": {
        #        "checkbox": True
        #    }
        #
        #}
        
        # Only add "Publisher(s)" if it exists
        #publishers = book_data["book"].get("publisher", None)
        
        #if publishers:
        #    properties["Publisher(s)"] = {
        #        "multi_select": [
        #            {"name": book_data["book"]["publisher"].replace(",", "_")}
        #        ]
        #    }
        
        # Only add "Genres(s)" if it exists
        #authors = book_data["book"].get("authors", None)
        
        #if authors:
        #    properties["Author(s)"] = { 
        #        "multi_select": [
        #            {"name": author.replace(",", "_")} for author in book_data["book"]["authors"]
        #        ]
        #    }
        
        # Only add title_long as "Name" if it exists
        #book_title = book_data["book"].get("title_long", None)
        
        #if book_title:
        #    properties["Name"] = {
        #            "title": [
        #                {
        #                    "text": {
        #                        "content": book_data["book"]["title_long"]
        #                    }
        #                }
        #            ]
        #        }
        #else:
        #    book_title = book_data["book"].get("title", None)
        #    
        #    if book_title:
        #        properties["Name"] = {
        #                "title": [
        #                    {
        #                        "text": {
        #                            "content": book_data["book"]["title"]
        #                        }
        #                    }
        #                ]
        #            }
        
        # Only add "Genres(s)" if it exists
        #genres = book_data["book"].get("subjects", None)
        
        #if genres:
        #    properties["Genre(s)"] = {
        #        "multi_select": [
        #            {"name": genre.replace(",", "_")} for genre in genres
        #        ]
        #    }
        
        # Only add "Type(s)" if it exists
        #book_type = book_data["book"].get("binding", None)
        
        #if book_type:
        #    properties["Type(s)"] = {
        #        "multi_select": [
        #            {"name": book_type}
        #        ]
        #    }
        
        
        # Only add "Page Count" if it exists
        #page_count = book_data["book"].get("pages", None)
        
        
        #if page_count:
        #    properties["Page Count"] = {
        #        "number": page_count
        #    }
        
        
        # Only add "Edition" if it exists
        #edition = book_data["book"].get("edition", None)
        
        # Check if the edition is an integer, and if so, convert it to a string
        #if isinstance(edition, int):
        #    edition = str(edition)
        
        #if edition:
        #    properties["Edition"] = {
        #        "rich_text": [
        #            {
        #                "text": {
        #                    "content": edition
        #                }
        #            }
        #        ]
        #    }
            
        # Safely get the "date_published" field, and default to None if it doesn't exist
        #publication_date = book_data["book"].get("date_published", None)
        
        # Check if the publication date is an integer (just a year), and if so, convert it to a string
        #if isinstance(publication_date, int):
        #    publication_date = str(publication_date)

        # Only add the "Publication Date" property if the date is more than just a 4-digit year
        #if publication_date and len(publication_date) > 4:
        #    properties["Publication Date"] = {
        #        "date": {
        #            "start": publication_date  # Make sure this is in the correct YYYY-MM-DD format
        #        }
        #    }
        
        # Only add "ISBN 10" if it exists
        #isbn_10 = book_data["book"].get("isbn10", None)
        
        #if isbn_10:
        #    properties["ISBN 10"] = {
        #    "rich_text": [
        #        {
        #            "text": {
        #                "content": isbn_10
        #            }
        #        }
        #    ]
        #}
        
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
        
        # Book Properties
        #properties = {
        #    "ISBN 13": {
        #        "rich_text": [
        #            {
        #                "text": {
        #                    "content": book_data["book"]["isbn13"]
        #                }
        #            }
        #        ]
        #    },
        #    "MSRP": {
        #        "number": msrp_number
        #    },
        #    "For Future Review": {
        #        "checkbox": True
        #    },
        
        ## Conditional Properties for New Database Entries
        # Set new books as "Ready to Start"
        properties["Status"] = {
            "status": {
                "name": "Ready to Start"
            }
        }
        
        # Set number of copies to one
        properties["Number of Copies"] = {
            "number": 1
        }
        
     
        # Only add "Publisher(s)" if it exists
        #publishers = book_data["book"].get("publisher", None)
        
        #if publishers:
        #    properties["Publisher(s)"] = {
        #        "multi_select": [
        #            {"name": book_data["book"]["publisher"].replace(",", "_")}
        #        ]
        #    }
        
        # Only add "Genres(s)" if it exists
        #authors = book_data["book"].get("authors", None)
        
        #if authors:
        #    properties["Author(s)"] = { 
        #        "multi_select": [
        #            {"name": author.replace(",", "_")} for author in book_data["book"]["authors"]
        #        ]
        #    }
        
        # Only add title_long as "Name" if it exists
        #book_title = book_data["book"].get("title_long", None)
        
        #if book_title:
        #    properties["Name"] = {
        #            "title": [
        #                {
        #                    "text": {
        #                        "content": book_data["book"]["title_long"]
        #                    }
        #                }
        #            ]
        #        }
        #else:
        #    book_title = book_data["book"].get("title", None)
        #    
        #    if book_title:
        #        properties["Name"] = {
        #                "title": [
        #                    {
        #                        "text": {
        #                            "content": book_data["book"]["title"]
        #                        }
        #                    }
        #                ]
        #            }
        
        # Only add "Genres(s)" if it exists
        #genres = book_data["book"].get("subjects", None)
        
        #if genres:
        #    properties["Genre(s)"] = {
        #        "multi_select": [
        #            {"name": genre.replace(",", "_")} for genre in genres
        #        ]
        #    }
        
        # Only add "Type(s)" if it exists
        #book_type = book_data["book"].get("binding", None)
        
        #if book_type:
        #    properties["Type(s)"] = {
        #        "multi_select": [
        #            {"name": book_type}
        #        ]
        #    }
        
        
        # Only add "Page Count" if it exists
        #page_count = book_data["book"].get("pages", None)
        
        
        #if page_count:
        #    properties["Page Count"] = {
        #        "number": page_count
        #    }
        
        
        # Only add "Edition" if it exists
        #edition = book_data["book"].get("edition", None)
        
        # Check if the edition is an integer, and if so, convert it to a string
        #if isinstance(edition, int):
        #    edition = str(edition)
        
        #if edition:
        #    properties["Edition"] = {
        #        "rich_text": [
        #            {
        #                "text": {
        #                    "content": edition
        #                }
        #            }
        #        ]
        #    }
            
        # Safely get the "date_published" field, and default to None if it doesn't exist
        #publication_date = book_data["book"].get("date_published", None)
        
        # Check if the publication date is an integer (just a year), and if so, convert it to a string
        #if isinstance(publication_date, int):
        #    publication_date = str(publication_date)

        # Only add the "Publication Date" property if the date is more than just a 4-digit year
        #if publication_date and len(publication_date) > 4:
        #    properties["Publication Date"] = {
        #        "date": {
        #            "start": publication_date  # Make sure this is in the correct YYYY-MM-DD format
        #        }
        #    }
        
        # Only add "ISBN 10" if it exists
        #isbn_10 = book_data["book"].get("isbn10", None)
        
        #if isbn_10:
        #    properties["ISBN 10"] = {
        #    "rich_text": [
        #        {
        #            "text": {
        #                "content": isbn_10
        #            }
        #        }
        #    ]
        #}
        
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
                        "url": book_data["book"]["image"]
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

## CLEAR SCANNER INPUT FILE FOR FUTURE SCANS
open(input_file_path, 'w').close()

print(f"Input file cleared for new input.")
