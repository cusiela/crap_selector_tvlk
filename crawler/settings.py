# settings.py

import shutil

BOT_NAME = 'traveloka_bot'

SPIDER_MODULES = ['crawler.spiders'] # Sesuaikan dengan nama folder spider Anda
NEWSPIDER_MODULE = 'crawler.spiders'

# --- 1. KONFIGURASI SELENIUM ---
from shutil import which

SELENIUM_DRIVER_NAME = 'chrome'
SELENIUM_DRIVER_EXECUTABLE_PATH = which('chromedriver') 
# Pastikan 'chromedriver' ada di PATH Environment Variable Windows/Linux Anda.
# Jika belum di PATH, isi path lengkapnya, misal: 'C:/driver/chromedriver.exe'

# Argumen Browser (Agar tidak berat & tidak terdeteksi)
SELENIUM_DRIVER_ARGUMENTS = [
    # '--headless',  # Aktifkan jika sudah di server (tanpa GUI). Matikan saat debug.
    '--no-sandbox',
    '--disable-gpu',
    '--disable-dev-shm-usage',
    '--window-size=1920,1080',
    '--disable-blink-features=AutomationControlled', # Anti-bot detection
    '--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
]

# --- 2. MIDDLEWARES ---
DOWNLOADER_MIDDLEWARES = {
    # Aktifkan Scrapy Selenium
    'scrapy_selenium.SeleniumMiddleware': 800,
    
    # Matikan UserAgent default scrapy, kita pakai yg di Selenium atau custom
    'scrapy.downloadermiddlewares.useragent.UserAgentMiddleware': None,
}

# --- 3. PIPELINES ---
ITEM_PIPELINES = {
   'crawler.pipelines.TravelokaCleaningPipeline': 300, # Sesuaikan path import
}

# --- 4. REQUEST POLITENESS (Etika Bot) ---
ROBOTSTXT_OBEY = False # Traveloka mungkin memblokir bot di robots.txt
CONCURRENT_REQUESTS = 1 # Jaga tetap 1 agar urut dan tidak diblokir
DOWNLOAD_DELAY = 3 # Jeda 3 detik antar request
RANDOMIZE_DOWNLOAD_DELAY = True

# --- 5. HEADER & COOKIES ---
COOKIES_ENABLED = True
DEFAULT_REQUEST_HEADERS = {
   'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
   'Accept-Language': 'en-US,en;q=0.9,id;q=0.8',
}

# --- 6. OUTPUT ---
FEED_EXPORT_ENCODING = 'utf-8'