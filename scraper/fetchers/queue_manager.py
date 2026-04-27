import asyncio
from typing import List
from scraper.fetchers.obscura_cli import ObscuraFetcher

async def worker_task(url: str, semaphore: asyncio.Semaphore, fetcher: ObscuraFetcher):
    """
    Tâche individuelle qui respecte la limite de concurrence.
    """
    async with semaphore:
        print(f"[QUEUE] Extraction en cours : {url}")
        # On utilise loop.run_in_executor car fetch_dynamic est bloquant (subprocess)
        loop = asyncio.get_event_loop()
        try:
            result = await loop.run_in_executor(None, fetcher.fetch_dynamic, url)
            return result
        except Exception as e:
            print(f"[ERREUR] Échec sur {url} : {e}")
            return None

async def process_ba7ath_queue(urls: List[str]):
    """
    Gère la file d'attente massive (ex: 100+ articles).
    """
    fetcher = ObscuraFetcher()
    # Limite à 4 pour correspondre à : obscura serve --workers 4
    semaphore = asyncio.Semaphore(4) 
    
    tasks = [worker_task(url, semaphore, fetcher) for url in urls]
    results = await asyncio.gather(*tasks)
    
    successful = [r for r in results if r]
    print(f"\n[OK] Fin du traitement massif : {len(successful)} articles récupérés.")
    return successful

# Pour tester :
# if __name__ == "__main__":
#     urls_list = ["https://url1.com", "https://url2.com", ...] # Ta liste de 100+ URLs
#     asyncio.run(process_ba7ath_queue(urls_list))