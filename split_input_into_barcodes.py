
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

# Function to write each entry from an array to separate .txt files
#def write_isbn_to_txt(entries):
    # Loop through the entries and write each to a separate file
    for entry in entries:
        # Remove invalid characters from the filename (like slashes or spaces)
        valid_file_name = re.sub(r'[^\w\-_\. ]', '_', entry)  # Replaces invalid characters with underscores

        # Define the file name for each entry using the ISBN
        file_name = f'{valid_file_name}.txt'

        # Open the file in write mode and save the entry
        with open(file_name, 'w') as file:
            file.write(entry)
        
        # Print confirmation
        print(f'Written entry to {file_name}')


def handler(pd: "pipedream"):
    # Reference data from previous steps
    print(pd.steps["trigger"]["context"]["id"])

    isbn_array = read_isbn_from_file(pd.steps["Download_Scanner_Input"]["$return_value"]["filePath"])
  
    # Return data for use in future steps
    return {"foo": {"isbn": isbn_array}}

