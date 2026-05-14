import requests

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-IN,en;q=0.9",
}
resp = requests.get("https://shop.royalchallengers.com/ticket", headers=headers, timeout=20)
print("Status:", resp.status_code)
print("Length:", len(resp.text))
print("--- FULL CONTENT ---")
print(resp.text)