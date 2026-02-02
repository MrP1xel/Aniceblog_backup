import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import concurrent.futures
import time

MEDIAPART_URL = "https://blogs.mediapart.fr"
BASE_BLOG_URL = "https://blogs.mediapart.fr/anice-lajnef/blog?page="
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_10_1) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/39.0.2171.95 Safari/537.36'
}
# Range is 1 to 13 inclusive, so range(1, 14)
MAX_PAGES = 14

def get_article_urls(session, page_url):
    """Fetches article URLs from a single blog page."""
    article_urls = set()
    try:
        response = session.get(page_url, headers=HEADERS, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        post_list = soup.find("ul", {"class": "post-list"})

        if post_list:
            article_links = [link.get("href") for link in post_list.find_all("a")]
            for article in article_links:
                if article:
                    # Logic from original script: exclude "mediapart" in path if that was the intent.
                    if "mediapart" not in article:
                        full_url = urljoin(MEDIAPART_URL, article.strip())
                        article_urls.add(full_url)
    except Exception as e:
        print(f"Error fetching {page_url}: {e}")

    return article_urls

def download_article(session, url):
    """Downloads a single article."""
    try:
        filename = url.split('/')[-1] + ".html"
        response = session.get(url, headers=HEADERS, timeout=10)
        response.raise_for_status()

        with open(filename, "w", encoding="utf-8") as f:
            f.write(response.text)
        print(f"Downloaded: {filename}")
        return True
    except Exception as e:
        print(f"Failed to download {url}: {e}")
        return False

def main():
    start_time = time.time()

    # Generate page URLs
    page_urls = [f"{BASE_BLOG_URL}{x}" for x in range(1, MAX_PAGES)]
    all_article_urls = set()

    with requests.Session() as session:
        # Step 1: Get all article URLs in parallel
        print("Fetching article list...")
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            future_to_url = {executor.submit(get_article_urls, session, url): url for url in page_urls}
            for future in concurrent.futures.as_completed(future_to_url):
                page_url = future_to_url[future]
                try:
                    urls = future.result()
                    all_article_urls.update(urls)
                except Exception as exc:
                    print(f'{page_url} generated an exception: {exc}')

        print(f"Found {len(all_article_urls)} unique articles.")

        # Step 2: Download articles in parallel
        print("Downloading articles...")
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            future_to_article = {executor.submit(download_article, session, url): url for url in all_article_urls}
            for future in concurrent.futures.as_completed(future_to_article):
                try:
                    future.result()
                except Exception as exc:
                    print(f'Download generated an exception: {exc}')

    end_time = time.time()
    print(f"Done in {end_time - start_time:.2f} seconds.")

if __name__ == "__main__":
    main()
