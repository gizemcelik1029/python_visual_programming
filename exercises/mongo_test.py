from pymongo import MongoClient

# Yerel MongoDB sunucusuna bağlanma
client = MongoClient("mongodb://localhost:27017/")

# Veritabanı seçimi (Yoksa otomatik oluşturur)
db = client["testdb"]

# Koleksiyon (Tablo) seçimi
collection = db["users"]

# Eklenecek veri (Sözlük / JSON formatında)
yeni_kayit = {
    "ad": "Gizem",
    "rol": "Developer",
    "durum": "Aktif"
}

# Veriyi ekleme
sonuc = collection.insert_one(yeni_kayit)
print(f"Kayıt başarıyla eklendi! Eklenen ID: {sonuc.inserted_id}")

# Eklenen veriyi geri okuma
print("\n--- Veritabanındaki Kayıtlar ---")
for doc in collection.find():
    print(doc)
