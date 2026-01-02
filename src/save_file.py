import os
import json

def save_to_file(content, file_name, file_path):
    # Ensure the content is parsed from the JSON string
    content_dict = json.loads(content.decode("utf-8"))
    
    # Create the file name with '.json' extension
    file_name = f'{file_name}.json'
    
    # Construct the full file path
    file_path = os.path.join(os.path.dirname(file_path), file_name)

    # Save the formatted JSON to the file
    with open(file_path, 'w', encoding='utf-8') as file:
        json.dump(content_dict, file, indent=4, ensure_ascii=False)
