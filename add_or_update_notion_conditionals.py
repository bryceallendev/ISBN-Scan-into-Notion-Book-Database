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

        # Update the properties (example: updating a text and a number property)
        try:
            response = notion.pages.update(
                **{
                    "page_id": page_id,
                    "properties": {
                        "Name": {
                            "title": [
                                {
                                    "text": {
                                        "content": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["title_long"]
                                    }
                                }
                            ]
                        },
                        "Author(s)": { 
                            "multi_select": [
                                {"name": author} for author in pd.steps["ISBNDB_Call"]["$return_value"]["book"]["authors"]
                            ]
                        },
                        "Type(s)": {
                            "multi_select": [
                                {"name": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["binding"]}
                            ]
                        },
                        "Genre(s)": {
                            "multi_select": [
                                {"name": genre} for genre in pd.steps["ISBNDB_Call"]["$return_value"]["book"]["subjects"]
                            ]
                        },
                        "Publisher(s)": {
                            "multi_select": [
                                {"name": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["publisher"]}
                            ]
                        },
                        "Publication Date": {
                            "date": {
                                "start": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["date_published"]  # Make sure this is in YYYY-MM-DD format
                            }
                        },
                        "Edition": {
                            "rich_text": [
                                {
                                    "text": {
                                        "content": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["edition"]
                                    }
                                }
                            ]
                        },
                        "ISBN 10": {
                            "rich_text": [
                                {
                                    "text": {
                                        "content": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["isbn10"]
                                    }
                                }
                            ]
                        },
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
                        "Page Count": {
                            "number": pd.steps["ISBNDB_Call"]["$return_value"]["book"]["pages"]
                        }
                    }
                }
            )
            print("Update successful: ", response)
        except Exception as e:
            print("Error updating page: ", e)
    #If a Notion page is not found with the right ISBN
    else:
        print("No results found in Search_Book_Library_Database step.")
