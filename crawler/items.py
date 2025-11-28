# items.py

import scrapy

class AkomodasiItem(scrapy.Item):
    # --- Identitas ---
    hotel_id = scrapy.Field()
    nama_akomodasi = scrapy.Field()
    tipe_akomodasi = scrapy.Field()
    sumber_url = scrapy.Field()
    
    # --- Geografis ---
    alamat_lengkap = scrapy.Field()
    kota = scrapy.Field()
    region = scrapy.Field()
    koordinat = scrapy.Field()  # Dict {lat, lon}
    
    # --- Statistik & Harga ---
    bintang_rating = scrapy.Field()
    rating_review = scrapy.Field()
    jumlah_ulasan = scrapy.Field()
    teks_rating = scrapy.Field() # Misal: Mengesankan
    harga_min = scrapy.Field()
    
    # --- Data Detail ---
    fasilitas = scrapy.Field()      # Dict
    kamar = scrapy.Field()          # List of Dicts
    kebijakan = scrapy.Field()      # List
    lokasi_sekitar = scrapy.Field() # List of Dicts
    
    # --- RAG / LLM ---
    deskripsi_akomodasi = scrapy.Field()
    konteks_rag = scrapy.Field()