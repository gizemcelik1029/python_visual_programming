from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError

class Database:
    def __init__(self, uri="mongodb://localhost:27017/", db_name="seyahat_db"):
        self.client = None
        self.db = None
        try:
            self.client = MongoClient(uri, serverSelectionTimeoutMS=5000)
            self.client.admin.command("ping")
            self.db = self.client[db_name]
            self.collection_olustur()
            self.sehirleri_ekle()
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            raise ConnectionError(f"MongoDB bağlantısı kurulamadı: {e}")

    def collection_olustur(self):
        mevcut = self.db.list_collection_names()
        if "cities" not in mevcut:
            self.db.create_collection("cities")
        if "travel_plans" not in mevcut:
            self.db.create_collection("travel_plans")

    def sehirleri_ekle(self):
        baslangic_sehirleri = [
            {"name": "Kütahya", "latitude": 39.42, "longitude": 29.98},
            {"name": "İstanbul", "latitude": 41.01, "longitude": 28.98},
            {"name": "Ankara", "latitude": 39.93, "longitude": 32.86},
            {"name": "İzmir", "latitude": 38.42, "longitude": 27.14},
            {"name": "Bursa", "latitude": 40.19, "longitude": 29.06},
            {"name": "Antalya", "latitude": 36.90, "longitude": 30.70},
        ]
        for sehir in baslangic_sehirleri:
            if not self.db.cities.find_one({"name": sehir["name"]}):
                self.db.cities.insert_one(sehir)

    def sehirleri_getir(self):
        return list(self.db.cities.find())

    def sehir_getir(self, sehir_id):
        return self.db.cities.find_one({"_id": sehir_id})

    # Görev 7 & 8 için CRUD metotları
    def plan_ekle(self, plan):
        return self.db.travel_plans.insert_one(plan)

    def planlari_getir(self):
        return list(self.db.travel_plans.find())

    def plan_guncelle(self, plan_id, yeni_not):
        return self.db.travel_plans.update_one(
            {"_id": plan_id},
            {"$set": {"note": yeni_not}}
        )

    def plan_sil(self, plan_id):
        return self.db.travel_plans.delete_one({"_id": plan_id})