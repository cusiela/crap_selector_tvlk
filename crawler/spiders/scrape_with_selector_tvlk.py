import scrapy
import yaml
import re
import time
import json
from scrapy_selenium import SeleniumRequest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from parsel import Selector

class TvlkYamlSpider(scrapy.Spider):
    name = "tvlk_yaml"
    config_file = 'config/akomodasi.yaml' # Pastikan path ini benar sesuai lokasi file yaml
    
    # Mencegah duplikasi URL
    seen_urls = set()

    custom_settings = {
        'DOWNLOAD_DELAY': 2,
        'RANDOMIZE_DOWNLOAD_DELAY': True,
        'CONCURRENT_REQUESTS': 1,
        'FEEDS': {
            'data/output/final_result.jsonl': {'format': 'jsonlines', 'overwrite': True}
        },
        'LOG_LEVEL': 'INFO'
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Load konfigurasi YAML
        try:
            with open(self.config_file, "r", encoding="utf-8") as f:
                self.config = yaml.safe_load(f)
            self.logger.info(f"✓ Konfigurasi dimuat dari {self.config_file}")
        except Exception as e:
            self.logger.error(f"GAGAL MEMUAT YAML: {e}")
            self.config = {}

    def start_requests(self):
        if not self.config:
            return

        start_url = self.config.get('target_url')
        yield SeleniumRequest(
            url=start_url,
            callback=self.parse_list,
            wait_time=5,
            meta={'page_type': 'list', 'page_num': 1}
        )

    # ======================================================================
    # 1. PARSE LIST PAGE (Hanya ambil URL)
    # ======================================================================
    def parse_list(self, response):
        driver = response.meta['driver']
        selectors = self.config['selectors']['list_page']
        page_num = response.meta['page_num']

        # Scroll untuk lazy load image & pagination
        self.scroll_page(driver)

        # Parsing HTML
        sel = Selector(text=driver.page_source)
        
        # Scoping: Hanya ambil dari container list utama
        list_container = sel.css(selectors['list_container'])
        
        if list_container:
            cards = list_container.css(selectors['card_container'])
            self.logger.info(f"[LIST] Halaman {page_num}: Ditemukan {len(cards)} hotel.")

            for card in cards:
                # Ambil link
                raw_link = card.css(selectors['link']).get()
                if raw_link:
                    full_url = response.urljoin(raw_link).split('?')[0] # Bersihkan parameter
                    
                    if full_url not in self.seen_urls:
                        self.seen_urls.add(full_url)
                        yield SeleniumRequest(
                            url=full_url,
                            callback=self.parse_detail,
                            wait_time=10, # Wait lebih lama untuk detail
                            meta={'page_type': 'detail'}
                        )
        else:
            self.logger.warning("[LIST] Container hotel tidak ditemukan!")

        # --- Pagination Logic ---
        pagination = sel.css(selectors['pagination_container'])
        if pagination:
            next_page_num = page_num + 1
            # Cari apakah ada link di pagination yang mengandung nomor halaman berikutnya
            # Regex sederhana mencari /city/subang-123456/2
            next_link = pagination.xpath(f'.//a[contains(@href, "/{next_page_num}")]/@href').get()
            
            # Fallback: Jika di halaman 1, biasanya urlnya belum ada angka, jadi kita construct manual
            if not next_link and page_num == 1:
                 next_link = response.url + "/2"

            if next_link:
                full_next_url = response.urljoin(next_link)
                self.logger.info(f"[PAGINATION] Lanjut ke halaman {next_page_num}")
                yield SeleniumRequest(
                    url=full_next_url,
                    callback=self.parse_list,
                    wait_time=5,
                    meta={'page_type': 'list', 'page_num': next_page_num}
                )
            else:
                self.logger.info("[PAGINATION] Selesai.")


    # ======================================================================
    # 2. PARSE DETAIL PAGE (Mengambil Data)
    # ======================================================================
    def parse_detail(self, response):
        driver = response.meta['driver']
        css = self.config['selectors']['detail_page']

        # 1. Explicit Wait (Kunci Kestabilan Code 1)
        # Tunggu sampai Nama Hotel (H1) muncul
        try:
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, css['wait_element']))
            )
            # Scroll bertahap untuk memicu loading komponen Room & Review
            self.scroll_page(driver)
        except:
            self.logger.warning(f"[SKIP] Gagal memuat detail: {response.url}")
            return

        # Buat Selector dari source yang sudah full loaded
        sel = Selector(text=driver.page_source)

        # --- Mulai Ekstraksi ---
        item = {}
        item['hotel_id'] = self.extract_id_from_url(response.url)
        item['sumber_url'] = response.url

        # 1. Identitas
        item['nama_akomodasi'] = self.clean(sel.css(css['nama_akomodasi']).get())
        item['tipe_akomodasi'] = self.clean(sel.css(css['tipe_akomodasi']).get())
        item['bintang_rating'] = float(len(sel.css(css['bintang_container']).getall()))

        # 2. Review
        # Perbaikan: Gunakan xpath contains text untuk mencari review angka karena class sering acak
        rating_str = sel.css(css['rating_review']).get()
        item['rating_review'] = float(rating_str.replace(',', '.')) if rating_str else 0.0
        
        # Cari text rating (misal: Mengesankan) di sekitar area review
        # Menggunakan fallback jika selector spesifik gagal
        item['teks_rating'] = "-"
        review_texts = sel.css('div[data-testid="summary-review-ugc"] div[dir="auto"]::text').getall()
        for txt in review_texts:
            if txt in ["Mengesankan", "Istimewa", "Baik", "Nyaman", "Memuaskan", "Mengecewakan"]:
                item['teks_rating'] = txt
                break
                
        # Jumlah ulasan (regex dari text "167 ulasan")
        rev_count_raw = "".join(sel.css('div[data-testid="summary-review-ugc"]::text').getall())
        rev_match = re.search(r'(\d+)\s+ulasan', rev_count_raw) # Fallback regex global di area review
        item['jumlah_ulasan'] = int(rev_match.group(1)) if rev_match else 0

        # 3. Lokasi & Koordinat
        loc_section = sel.css(css['section_location'])
        item['alamat_lengkap'] = self.clean(loc_section.css(css['alamat_text']).get())
        
        # Parsing Kota/Region dari alamat
        parts = item['alamat_lengkap'].split(',')
        if len(parts) > 2:
            item['kota'] = parts[-3].strip()
            item['region'] = parts[-2].strip()
        else:
            item['kota'] = "Unknown"
            item['region'] = "Unknown"

        # Koordinat
        map_src = loc_section.css(css['static_map_img']).get()
        item['koordinat'] = {'lat': 0.0, 'lon': 0.0}
        if map_src:
            coords = re.search(r'center=([\d\.-]+),([\d\.-]+)', map_src)
            if coords:
                item['koordinat'] = {
                    'lat': float(coords.group(1)),
                    'lon': float(coords.group(2))
                }
        
        # Landmarks (Lokasi Sekitar)
        nearby_list = []
        # Cari row landmark di dalam section location
        landmark_rows = loc_section.css(css['landmark_row'])
        for row in landmark_rows:
            # Biasanya row punya 2 anak div: Nama dan Jarak
            texts = row.css('div::text').getall()
            # Filter text kosong
            texts = [t for t in texts if t.strip()]
            if len(texts) >= 2:
                name = texts[0]
                dist_str = texts[1]
                dist_val = 0.0
                if 'km' in dist_str:
                    dist_val = float(re.sub(r'[^\d\.]', '', dist_str))
                elif 'm' in dist_str:
                    dist_val = float(re.sub(r'[^\d\.]', '', dist_str)) / 1000
                
                nearby_list.append({"nama": name, "jarak_km": dist_val})
        item['lokasi_sekitar'] = nearby_list

        # 4. Deskripsi
        about_sec = sel.css(css['section_about'])
        desc = " ".join(about_sec.css(css['about_content']).getall())
        if not desc:
            desc = self.clean(sel.css(css['about_fallback']).get())
        item['deskripsi_akomodasi'] = self.clean(desc)

        # 5. Fasilitas (Parsing List)
        fac_sec = sel.css(css['section_facility'])
        facilities = []
        if fac_sec:
            raw_facs = fac_sec.css(css['facility_items']).getall()
            ignore = ["Fasilitas Utama", "Selengkapnya", "Lihat Detail", "Semua Fasilitas"]
            facilities = list(set([f.strip() for f in raw_facs if f.strip() and f.strip() not in ignore]))
        
        # Strukturkan fasilitas (Sederhana)
        item['fasilitas'] = {"Umum": facilities}

        # 6. Kebijakan
        pol_sec = sel.css(css['section_policy'])
        policies = []
        if pol_sec:
            # Ambil baris tabel
            rows = pol_sec.css(css['policy_rows'])
            for r in rows:
                # Ambil td pertama (key) dan kedua (value)
                cols = r.css('td::text').getall()
                if len(cols) >= 2:
                    policies.append(f"{cols[0].strip()}: {cols[1].strip()}")
        item['kebijakan'] = policies

        # 7. KAMAR (Strict Scoping)
        # Hanya cari di section room search
        room_sec = sel.css(css['section_room'])
        rooms_list = []
        min_price = float('inf')

        if room_sec:
            # Loop Group
            groups = room_sec.css(css['room_group'])
            for grp in groups:
                cat_name = self.clean(grp.css(css['room_group_name']).get()) or "Standard"
                
                # Loop Cards dalam group
                cards = grp.css(css['room_card'])
                for card in cards:
                    r_data = {}
                    r_data['kategori_kamar'] = cat_name
                    r_data['tipe_kamar'] = self.clean(card.css(css['room_name']).get()) or cat_name
                    
                    # Harga
                    p_str = card.css(css['room_price']).get()
                    if not p_str:
                        p_str = card.css(css['room_price_original']).get()
                    
                    p_val = self.parse_currency(p_str)
                    r_data['harga'] = p_val
                    if p_val > 0 and p_val < min_price:
                        min_price = p_val

                    r_data['makan'] = self.clean(card.css(css['room_breakfast']).get()) or "Tanpa info"
                    r_data['kebijakan'] = self.clean(card.css(css['room_policy']).get()) or "-"
                    r_data['luas'] = "-" # Default
                    r_data['kasur'] = "-" # Default
                    
                    rooms_list.append(r_data)

        item['kamar'] = rooms_list
        item['harga_min'] = min_price if min_price != float('inf') else 0

        # 8. Konteks RAG
        fac_str = ", ".join(facilities[:5])
        near_str = ", ".join([x['nama'] for x in nearby_list[:3]])
        item['konteks_rag'] = (
            f"{item['nama_akomodasi']} adalah {item['tipe_akomodasi']} bintang {item['bintang_rating']} di {item['kota']}. "
            f"Alamat: {item['alamat_lengkap']}. "
            f"Harga mulai: {item['harga_min']:,}. "
            f"Fasilitas: {fac_str}. Dekat: {near_str}. "
            f"Deskripsi: {item['deskripsi_akomodasi'][:200]}..."
        )

        yield item

    # --- HELPERS ---
    def scroll_page(self, driver):
        # Scroll 3 tahap
        driver.execute_script("window.scrollTo(0, 500);")
        time.sleep(0.5)
        driver.execute_script("window.scrollTo(0, 1500);")
        time.sleep(0.5)
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1.5)

    def clean(self, text):
        if not text: return ""
        return ' '.join(text.split())

    def parse_currency(self, value):
        if not value: return 0
        clean = re.sub(r'[^\d]', '', str(value))
        return int(clean) if clean else 0
    
    def extract_id_from_url(self, url):
        match = re.search(r'-(\d+)$', url.split('?')[0])
        return int(match.group(1)) if match else 0