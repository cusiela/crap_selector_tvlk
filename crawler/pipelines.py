# pipelines.py

import re

class TravelokaCleaningPipeline:
    def process_item(self, item, spider):
        # 1. Pastikan Harga adalah Integer
        if 'harga_min' in item and item['harga_min']:
            if isinstance(item['harga_min'], str):
                clean_price = re.sub(r'[^\d]', '', item['harga_min'])
                item['harga_min'] = int(clean_price) if clean_price else 0
        
        # 2. Bersihkan Fasilitas (Hapus string kosong/spasi berlebih)
        if 'fasilitas' in item and isinstance(item['fasilitas'], dict):
            cleaned_facs = {}
            for key, values in item['fasilitas'].items():
                # Filter list kosong dan strip whitespace
                valid_vals = [v.strip() for v in values if v.strip()]
                cleaned_facs[key] = list(set(valid_vals)) # Hapus duplikat
            item['fasilitas'] = cleaned_facs

        # 3. Standarisasi Koordinat (Pastikan Float)
        if 'koordinat' in item and isinstance(item['koordinat'], dict):
            item['koordinat']['lat'] = float(item['koordinat'].get('lat', 0))
            item['koordinat']['lon'] = float(item['koordinat'].get('lon', 0))

        # 4. Validasi Teks Deskripsi
        if 'deskripsi_akomodasi' in item:
            # Hapus newline berlebihan
            desc = item['deskripsi_akomodasi']
            item['deskripsi_akomodasi'] = re.sub(r'\s+', ' ', desc).strip()

        return item