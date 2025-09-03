import requests
from bs4 import BeautifulSoup
import json
import firebase_admin
from firebase_admin import credentials, firestore
import re
from datetime import datetime

# --- Firestore Connection Setup ---
# Initialize Firestore using your service account key.
# IMPORTANT: Replace 'path/to/your/serviceAccountKey.json' with the actual path.
try:
    cred = credentials.Certificate("firestore-key.json")
    firebase_admin.initialize_app(cred)
    db = firestore.client()
    print("Successfully connected to Firestore.")
except Exception as e:
    print(f"Error connecting to Firestore: {e}")
    # Exit if we can't connect to the database
    exit()

def save_to_firestore(product_list, source):
    """
    Saves a list of products to the Firestore database.
    Each product is saved as a new document in the 'products' collection.
    """
    if not product_list:
        print(f"No products to save for {source}.")
        return

    print(f"\n--- Saving {len(product_list)} products from {source} to Firestore ---")

    products_ref = db.collection('products')

    for product in product_list:
        try:
            doc_data = {
                'title': product.get('title', 'N/A'),
                'price': product.get('price', 'N/A'),
                'source': source,
                'timestamp': datetime.now()
            }
            # Add a new document to the 'products' collection
            products_ref.add(doc_data)
            print(f"Saved: {doc_data['title']}")
        except Exception as e:
            print(f"Failed to save product to Firestore: {e}")

# --- Scraping Functions ---

def scrape_supreme():
    """Scrapes product titles and prices from the Supreme website."""
    url = "https://us.supreme.com/collections/new"
    print(f"\n--- Fetching content from Supreme: {url} ---")
    products = []
    try:
        response = requests.get(url)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')

        product_grid = soup.find('div', class_='product-list')
        if product_grid:
            product_elements = product_grid.find_all('a', class_='item-list-item')
            if product_elements:
                print(f"Found {len(product_elements)} Supreme products.")
                for product_element in product_elements:
                    title_element = product_element.find('div', class_='item-list-title')
                    price_element = product_element.find('span', class_='item-list-price')

                    title = title_element.get_text(strip=True) if title_element else "Title not found"
                    price = price_element.get_text(strip=True) if price_element else "Price not found"

                    products.append({'title': title, 'price': price})

            else:
                print("No Supreme product elements found.")
        else:
            print("Supreme product grid container not found.")
    except requests.exceptions.RequestException as e:
        print(f"Supreme scrape failed: {e}")

    save_to_firestore(products, "Supreme")
    return products


def scrape_bape():
    """
    Fetches product data from a Bape product URL, cleans it, and returns it as a dictionary.
    """
    url = "https://us.bape.com/products/1l80-114-006"
    print(f"--- Fetching content from Bape: {url} ---")
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3'
    }

    products = []
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        product_json_tag = soup.find('script', {'id': 'ProductJson-product-template'})

        if product_json_tag:
            product_data_str = product_json_tag.string
            cleaned_json_str = re.sub(r'\[(\d+,\d+,\d+,\d+,\d+,\d+,\d+,\d+,true,"[A-Z]{3}")\]', r'"\1"', product_data_str)

            product_data = json.loads(cleaned_json_str)
            title = product_data.get('title', 'N/A')
            price = f"${product_data['price'] / 100:.2f}"

            products.append({'title': title, 'price': price})

        else:
            print("Product JSON not found.")
            return None

    except requests.exceptions.RequestException as e:
        print(f"An error occurred while fetching data: {e}")
        return None
    except json.JSONDecodeError as e:
        print(f"Bape JSON parsing failed: {e}")
        return None

    save_to_firestore(products, "Bape")
    return products

def scrape_palace():
    """Scrapes product titles from Palace Skateboards."""
    url = "https://shop-usa.palaceskateboards.com/collections/new"
    print(f"\n--- Fetching content from Palace: {url} ---")
    products = []
    try:
        response = requests.get(url)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')

        product_containers = soup.find_all('div', class_='product-item')
        if product_containers:
            print(f"Found {len(product_containers)} Palace products.")
            for container in product_containers:
                title_element = container.find('h3', class_='m-0')
                price_element = container.find('div', class_='price-container') # Updated selector

                title = title_element.get_text(strip=True) if title_element else "Title not found"
                price = price_element.get_text(strip=True) if price_element else "Price not found"

                products.append({'title': title, 'price': price})

        else:
            print("No Palace product containers found with the specified class.")
    except requests.exceptions.RequestException as e:
        print(f"Palace scrape failed: {e}")
    except Exception as e:
        print(f"An error occurred during Palace scraping: {e}")

    save_to_firestore(products, "Palace")
    return products

# --- Main execution block ---
if __name__ == "__main__":
    scrape_supreme()
    scrape_bape()
    scrape_palace()



