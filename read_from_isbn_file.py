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

def handler(pd: "pipedream"):
    # Reference data from previous steps
    print(pd.steps["trigger"]["context"]["id"])

    isbn_array = read_isbn_from_file(pd.steps["download_file"]["$return_value"]["filePath"])
  
    # Return data for use in future steps
    return {"foo": {"isbn": isbn_array}}


# Example usage
#file_path = 'isbn_numbers.txt'  # Replace with the path to your .txt file
#isbn_array = read_isbn_from_file(file_path)
#print(isbn_array)
