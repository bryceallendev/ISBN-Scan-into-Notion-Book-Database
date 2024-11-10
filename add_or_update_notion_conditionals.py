import requests
from notion_client import Client

def handler(pd: "pipedream"):
    token = f'{pd.inputs["notion"]["$auth"]["oauth_access_token"]}'
    authorization = f'Bearer {token}'
    headers = {"Authorization": authorization, "Notion-Version": '2022-06-28'}
    r = requests.get('https://api.notion.com/v1/users/me', headers=headers)
    notion = Client(auth=token)


    #If a Notion page is found with the right ISBN
    search_results = pd.steps["Search_Book_Library_Database"]["$return_value"].get("results", [])
    if search_results:
    #if pd.steps["Search_Book_Library_Database"]["$return_value"]["results[0]"]["id"] is not None:
        #msrp_string = pd.steps["ISBNDB_Call"]["$return_value"]["book"]["msrp"]
        #msrp_number = float(msrp_string) if msrp_string else 0.00

        #return {"foo": {"msrp": msrp_number}}
        
        # Specify the page ID of the page you want to update
        #page_id = pd.steps["Search_Book_Library_Database"]["$return_value.results[0]"]["id"]
        page_id = search_results[0]["id"]
        print("Page ID: ", page_id)
        
        # Book Properties (excluding Edition)
        properties = {
            #"Name": {
            #    "title": [
            #        {
            #            "text": {
            #                "content": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["title_long"]
            #            }
            #        }
            #    ]
            #},
            #"Author(s)": { 
            #    "multi_select": [
            #        {"name": author.replace(",", "_")} for author in pd.steps["ISBNDB_Call"]["$return_value"]["book"]["authors"]
            #    ]
            #},
            #"Type(s)": {
            #    "multi_select": [
            #        {"name": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["binding"]}
            #    ]
            #},
            #"Genre(s)": {
            #    "multi_select": [
            #        {"name": genre.replace(",", "_")} for genre in pd.steps["ISBNDB_Call"]["$return_value"]["book"]["subjects"]
            #    ]
            #},
            #"Publisher(s)": {
            #    "multi_select": [
            #        {"name": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["publisher"].replace(",", "_")}
            #    ]
            #},
            #"Publication Date": {
            #    "date": {
            #        "start": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["date_published"]  # Make sure this is in YYYY-MM-DD format
            #    }
            #},
            #"Edition": {
            #    "rich_text": [
            #        {
            #            "text": {
            #                "content": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["edition"] or "N/A"
            #            }
            #        }
            #    ]
            #},
            #"ISBN 10": {
            #    "rich_text": [
            #        {
            #            "text": {
            #                "content": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["isbn10"]
            #            }
            #        }
            #    ]
            #},
            "ISBN 13": {
                "rich_text": [
                    {
                        "text": {
                            "content": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["isbn13"]
                        }
                    }
                ]
            },
            "MSRP": {
                "number": pd.steps["MSRP_Check"]["$return_value"]["foo"]["msrp"]
            },
            "For Future Review": {
                "checkbox": True
            }
            #"Page Count": {
            #    "number": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["pages"]
            #}
        
        }
        
        
        # Only add "Publisher(s)" if it exists
        publishers = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("publisher", None)
        
        if publishers:
            properties["Publisher(s)"] = {
                "multi_select": [
                    {"name": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["publisher"].replace(",", "_")}
                ]
            }
        
        # Only add "Genres(s)" if it exists
        authors = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("authors", None)
        
        if authors:
            properties["Author(s)"] = { 
                "multi_select": [
                    {"name": author.replace(",", "_")} for author in pd.steps["ISBNDB_Call"]["$return_value"]["book"]["authors"]
                ]
            }
        
        # Only add title_long as "Name" if it exists
        book_title = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("title_long", None)
        
        if book_title:
            properties["Name"] = {
                    "title": [
                        {
                            "text": {
                                "content": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["title_long"]
                            }
                        }
                    ]
                }
        else:
            book_title = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("title", None)
            
            if book_title:
                properties["Name"] = {
                        "title": [
                            {
                                "text": {
                                    "content": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["title"]
                                }
                            }
                        ]
                    }
        
        # Only add "Genres(s)" if it exists
        genres = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("subjects", None)
        
        if genres:
            properties["Genre(s)"] = {
                "multi_select": [
                    {"name": genre.replace(",", "_")} for genre in genres
                ]
            }
        
        # Only add "Type(s)" if it exists
        book_type = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("binding", None)
        
        if book_type:
            properties["Type(s)"] = {
                "multi_select": [
                    {"name": book_type}
                ]
            }
        
        
        # Only add "Page Count" if it exists
        page_count = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("pages", None)
        
        
        if page_count:
            properties["Page Count"] = {
                "number": page_count
            }
        
        
        # Only add "Edition" if it exists
        edition = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("edition", None)
        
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
        publication_date = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("date_published", None)
        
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
        isbn_10 = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("isbn10", None)
        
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
                                "contains": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["authors"][0]
                            }
                        },
                        {
                            "property": "Name",
                            "title": {
                                "contains": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["title_long"]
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
                #"Name": {
                #    "title": [
                #        {
                #            "text": {
                #                "content": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["title_long"]
                #            }
                #        }
                #    ]
                #},
                #"Author(s)": { 
                #    "multi_select": [
                #        {"name": author.replace(",", "_")} for author in pd.steps["ISBNDB_Call"]["$return_value"]["book"]["authors"]
                #    ]
                #},
                #"Type(s)": {
                #    "multi_select": [
                #        {"name": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["binding"]}
                #    ]
                #},
                #"Genre(s)": {
                #    "multi_select": [
                #        {"name": genre.replace(",", "_")} for genre in pd.steps["ISBNDB_Call"]["$return_value"]["book"]["subjects"]
                #    ]
                #},
                #"Publisher(s)": {
                #    "multi_select": [
                #        {"name": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["publisher"].replace(",", "_")}
                #    ]
                #},
                #"Publication Date": {
                #    "date": {
                #        "start": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["date_published"]  # Make sure this is in YYYY-MM-DD format
                #    }
                #},
                #"Edition": {
                #    "rich_text": [
                #        {
                #            "text": {
                #                "content": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["edition"] or "N/A"
                #            }
                #        }
                #    ]
                #},
                #"ISBN 10": {
                #    "rich_text": [
                #        {
                #            "text": {
                #                "content": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["isbn10"]
                #            }
                #        }
                #    ]
                #},
                "ISBN 13": {
                    "rich_text": [
                        {
                            "text": {
                                "content": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["isbn13"]
                            }
                        }
                    ]
                },
                "MSRP": {
                    "number": pd.steps["MSRP_Check"]["$return_value"]["foo"]["msrp"]
                },
                "For Future Review": {
                    "checkbox": True
                }
                #"Page Count": {
                #    "number": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["pages"]
                #}
            
            }
            
            # Only add "Publisher(s)" if it exists
            publishers = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("publisher", None)
            
            if publishers:
                properties["Publisher(s)"] = {
                    "multi_select": [
                        {"name": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["publisher"].replace(",", "_")}
                    ]
                }
            
            # Only add "Genres(s)" if it exists
            authors = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("authors", None)
            
            if authors:
                properties["Author(s)"] = { 
                    "multi_select": [
                        {"name": author.replace(",", "_")} for author in pd.steps["ISBNDB_Call"]["$return_value"]["book"]["authors"]
                    ]
                }
            
            # Only add title_long as "Name" if it exists
            book_title = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("title_long", None)
            
            if book_title:
                properties["Name"] = {
                        "title": [
                            {
                                "text": {
                                    "content": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["title_long"]
                                }
                            }
                        ]
                    }
            else:
                book_title = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("title", None)
                
                if book_title:
                    properties["Name"] = {
                            "title": [
                                {
                                    "text": {
                                        "content": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["title"]
                                    }
                                }
                            ]
                        }
            
            # Only add "Genres(s)" if it exists
            genres = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("subjects", None)
            
            if genres:
                properties["Genre(s)"] = {
                    "multi_select": [
                        {"name": genre.replace(",", "_")} for genre in genres
                    ]
                }
            
            # Only add "Type(s)" if it exists
            book_type = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("binding", None)
            
            if book_type:
                properties["Type(s)"] = {
                    "multi_select": [
                        {"name": book_type}
                    ]
                }
            
            
            # Only add "Page Count" if it exists
            page_count = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("pages", None)
            
            
            if page_count:
                properties["Page Count"] = {
                    "number": page_count
                }
            
            # Only add "Edition" if it exists
            edition = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("edition", None)
            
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
            publication_date = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("date_published", None)
            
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
            isbn_10 = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("isbn10", None)
            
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
                #"Name": {
                #    "title": [
                #        {
                #            "text": {
                #                "content": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["title_long"]
                #            }
                #        }
                #    ]
                #},
                #"Author(s)": { 
                #    "multi_select": [
                #        {"name": author.replace(",", "_")} for author in pd.steps["ISBNDB_Call"]["$return_value"]["book"]["authors"]
                #    ]
                #},
                #"Type(s)": {
                #    "multi_select": [
                #        {"name": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["binding"]}
                #    ]
                #},
                #"Genre(s)": {
                #    "multi_select": [
                #        {"name": genre.replace(",", "_")} for genre in genres
                #    ]
                #},
                #"Publisher(s)": {
                #    "multi_select": [
                #        {"name": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["publisher"].replace(",", "_")}
                #    ]
                #},
                #"Publication Date": {
                #    "date": {
                #        "start": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["date_published"]  # Make sure this is in YYYY-MM-DD format
                #    }
                #},
                #"Edition": {
                #    "rich_text": [
                #        {
                #            "text": {
                #                "content": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["edition"] or "N/A"
                #            }
                #        }
                #    ]
                #},
                #"ISBN 10": {
                #    "rich_text": [
                #        {
                #            "text": {
                #                "content": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["isbn10"]
                #            }
                #        }
                #    ]
                #},
                "ISBN 13": {
                    "rich_text": [
                        {
                            "text": {
                                "content": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["isbn13"]
                            }
                        }
                    ]
                },
                "MSRP": {
                    "number": pd.steps["MSRP_Check"]["$return_value"]["foo"]["msrp"]
                },
                "For Future Review": {
                    "checkbox": True
                },
                #"Page Count": {
                #    "number": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["pages"]
                #},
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
            publishers = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("publisher", None)
            
            if publishers:
                properties["Publisher(s)"] = {
                    "multi_select": [
                        {"name": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["publisher"].replace(",", "_")}
                    ]
                }
            
            # Only add "Genres(s)" if it exists
            authors = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("authors", None)
            
            if authors:
                properties["Author(s)"] = { 
                    "multi_select": [
                        {"name": author.replace(",", "_")} for author in pd.steps["ISBNDB_Call"]["$return_value"]["book"]["authors"]
                    ]
                }
            
            # Only add title_long as "Name" if it exists
            book_title = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("title_long", None)
            
            if book_title:
                properties["Name"] = {
                        "title": [
                            {
                                "text": {
                                    "content": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["title_long"]
                                }
                            }
                        ]
                    }
            else:
                book_title = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("title", None)
                
                if book_title:
                    properties["Name"] = {
                            "title": [
                                {
                                    "text": {
                                        "content": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["title"]
                                    }
                                }
                            ]
                        }
            
            # Only add "Genres(s)" if it exists
            genres = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("subjects", None)
            
            if genres:
                properties["Genre(s)"] = {
                    "multi_select": [
                        {"name": genre.replace(",", "_")} for genre in genres
                    ]
                }
            
            
            # Only add "Type(s)" if it exists
            book_type = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("binding", None)
            
            if book_type:
                properties["Type(s)"] = {
                    "multi_select": [
                        {"name": book_type}
                    ]
                }
            
            # Only add "Page Count" if it exists
            page_count = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("pages", None)
            
            
            if page_count:
                properties["Page Count"] = {
                    "number": page_count
                }
            
            # Only add "Edition" if it exists
            edition = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("edition", None)
            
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
            publication_date = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("date_published", None)
            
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
            isbn_10 = pd.steps["ISBNDB_Call"]["$return_value"]["book"].get("isbn10", None)
            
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
                            "url": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["image"]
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

