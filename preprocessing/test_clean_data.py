"""Ön işleme fonksiyonları için basit testler. Çalıştırma: python preprocessing/test_clean_data.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clean_data import malzeme_adini_temizle, malzeme_listesi_cikar, turkce_kucuk_harf


def test_turkce_kucuk_harf():
    assert turkce_kucuk_harf("IŞIK İNCİR") == "ışık incir"


def test_malzeme_adi():
    assert malzeme_adini_temizle("2 adet Kuru Soğan") == "soğan"
    assert malzeme_adini_temizle("1 su bardağı kırmızı mercimek") == "mercimek"
    assert malzeme_adini_temizle("3 adet domatesi") == "domates"
    assert malzeme_adini_temizle("1 yemek kaşığı sıvıyağ") == "sıvı yağ"


def test_malzeme_listesi():
    liste = malzeme_listesi_cikar("2 adet yumurta, 1 adet soğan, 3 adet yumurta")
    assert liste == ["yumurta", "soğan"]          # tekrar eden malzeme bir kez
    assert malzeme_listesi_cikar(None) == []


if __name__ == "__main__":
    test_turkce_kucuk_harf()
    test_malzeme_adi()
    test_malzeme_listesi()
    print("Tüm testler geçti ✔")
