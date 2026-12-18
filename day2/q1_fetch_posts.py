import json
import requests

url = "https://jsonplaceholder.typicode.com/posts"
response = requests.get(url)

if response.status_code == 200:
    posts_data = response.json()
    output_file = "posts.json"
    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(posts_data, file, indent=4)
    print(f"Success! Fetched {len(posts_data)} posts and saved them to '{output_file}'.")
else:
    print(f"Failed to fetch data. Status code: {response.status_code}")