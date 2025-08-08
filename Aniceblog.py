import asyncio
import httpx
from bs4 import BeautifulSoup
from urllib.parse import urljoin

BASE_URL = "https://blogs.mediapart.fr"
BLOG_URL_TEMPLATE = "https://blogs.mediapart.fr/anice-lajnef/blog?page={}"
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_10_1) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/39.0.2171.95 Safari/537.36'
}
MAX_PAGES = 13
CONCURRENCY_LIMIT = 10
TIMEOUT = 30.0

async def get_article_urls_from_page(session, page_num, semaphore):
    """Fetches article URLs from a single blog page, respecting the concurrency limit."""
    page_url = BLOG_URL_TEMPLATE.format(page_num)
    urls = []
    async with semaphore:
        try:
            print(f"Fetching URLs from page: {page_num}")
            response = await session.get(page_url, headers=HEADERS)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")
            post_list = soup.find("ul", {"class": "post-list"})
            if post_list:
                for link in post_list.find_all("a"):
                    href = link.get("href")
                    if href and "mediapart.fr" not in href:
                        full_url = urljoin(BASE_URL, href)
                        urls.append(full_url)
        except httpx.HTTPStatusError as e:
            print(f"Error fetching page {page_url}: {e}")
        except httpx.RequestError as e:
            print(f"Request error for page {page_url}: {e}")
    return urls

async def download_article(session, url, semaphore):
    """Downloads a single article and saves it as an HTML file, respecting the concurrency limit."""
    async with semaphore:
        try:
            response = await session.get(url, headers=HEADERS)
            response.raise_for_status()
            html = response.text
            filename = url.split('/')[-1] + ".html"
            with open(filename, "w", encoding="utf-8") as f:
                f.write(html)
            print(f"Downloaded: {url} -> {filename}")
        except httpx.HTTPStatusError as e:
            print(f"Error downloading {url}: {e}")
        except httpx.RequestError as e:
            print(f"Request error downloading {url}: {e}")
        except IOError as e:
            print(f"Error saving file for {url}: {e}")

async def main():
    """Main function to orchestrate the scraping process."""
    semaphore = asyncio.Semaphore(CONCURRENCY_LIMIT)
    async with httpx.AsyncClient(timeout=TIMEOUT) as session:
        # Fetch all article URLs concurrently
        page_tasks = [get_article_urls_from_page(session, i, semaphore) for i in range(1, MAX_PAGES + 1)]
        results = await asyncio.gather(*page_tasks)

        # Flatten the list of lists into a single list of URLs
        all_article_urls = [url for sublist in results for url in sublist]

        print(f"Found {len(all_article_urls)} articles to download.")

        # Download all articles concurrently
        download_tasks = [download_article(session, url, semaphore) for url in all_article_urls]
        await asyncio.gather(*download_tasks)

        print("All articles have been downloaded.")

if __name__ == "__main__":
    asyncio.run(main())
