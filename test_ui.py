"""Uji asap UI dengan Streamlit AppTest; bukan pengganti uji manual di browser.

Jalankan:  python -m unittest test_ui -v   (butuh streamlit terpasang)
"""
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parent / 'app.py')
# urutan menu di sidebar -> kunci tombol btn_nav_<indeks>
MENU_KEY = {
    '🏠 Dashboard': 'btn_nav_0',
    '📁 Manajemen Proyek': 'btn_nav_1',
    '📝 Data Aktivitas': 'btn_nav_2',
    '🔗 Jaringan Proyek': 'btn_nav_3',
    '📊 Analisis CPM': 'btn_nav_4',
    '🎲 Analisis PERT': 'btn_nav_5',
    '📅 Gantt Chart': 'btn_nav_6',
    '🔄 Simulasi': 'btn_nav_7',
    '📄 Laporan': 'btn_nav_8',
}


def buka(at, menu):
    at.sidebar.button(key=MENU_KEY[menu]).click().run()


class UITests(unittest.TestCase):
    def test_semua_menu_tanpa_error(self):
        at = AppTest.from_file(APP, default_timeout=60).run()
        self.assertFalse(at.exception)
        for menu in MENU_KEY:
            buka(at, menu)
            self.assertFalse(at.exception, menu)

    def test_tiga_skenario_uas(self):
        """S1 nonkritis diperpanjang (H+2), S2 kritis diperpanjang (A+2), S3 kritis dipercepat (G-3)."""
        at = AppTest.from_file(APP, default_timeout=60).run()
        for key, durasi in [('ex_btn_1', '24.00'), ('ex_btn_2', '26.00'), ('ex_btn_3', '22.00')]:
            buka(at, '🔄 Simulasi')
            at.button(key=key).click().run()
            self.assertFalse(at.exception, key)
            nilai = {m.label: m.value for m in at.metric}
            self.assertEqual(nilai['Durasi Simulasi'], durasi, key)
            buka(at, '📄 Laporan')
            self.assertFalse(at.exception, key)


if __name__ == '__main__':
    unittest.main()
