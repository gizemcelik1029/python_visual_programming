import os
import sys
import PyQt5
from pathlib import Path

dirname = os.path.dirname(PyQt5.__file__)
plugin_path = os.path.join(dirname, 'Qt5', 'plugins', 'platforms')
os.environ['QT_QPA_PLATFORM_PLUGIN_PATH'] = plugin_path

import sys
from PyQt5 import uic
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QMessageBox,
    QTableWidgetItem, QInputDialog, QAbstractItemView
)
from database import Database
from weather_api import WeatherAPI

QSS_STYLE = """
QMainWindow {
    background-color: #f4f6f9;
}
QTabWidget::pane {
    border: 1px solid #d0d7de;
    background: #ffffff;
    border-radius: 6px;
}
QTabBar::tab {
    background: #e9ecef;
    padding: 8px 18px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    font-weight: bold;
    color: #333333;
}
QTabBar::tab:selected {
    background: #ffffff;
    color: #0d6efd;
}
QPushButton {
    background-color: #0d6efd;
    color: white;
    border-radius: 5px;
    padding: 7px 14px;
    font-weight: bold;
}
QPushButton:hover {
    background-color: #0b5ed7;
}
QPushButton#btnSil {
    background-color: #dc3545;
}
QPushButton#btnSil:hover {
    background-color: #bb2d3b;
}
QLabel {
    font-size: 13px;
    color: #212529;
}
QComboBox, QDateEdit, QTextEdit, QTableWidget {
    border: 1px solid #ced4da;
    border-radius: 4px;
    padding: 4px;
    background-color: #ffffff;
}
"""

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        uic.loadUi(str(Path(__file__).parent / "ui" / "main.ui"), self)
        self.setStyleSheet(QSS_STYLE)

        try:
            self.db = Database()
        except ConnectionError as e:
            QMessageBox.critical(self, "Veritabanı Hatası", str(e))
            sys.exit(1)

        self.api = WeatherAPI()
        self.guncel_hava_verisi = None  # Başarılı API verisini tutar

        # Başlangıç ayarları
        self.dateGidis.setDate(QDate.currentDate())
        self.dateDonus.setDate(QDate.currentDate().addDays(1))
        self.tblPlanlar.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tblPlanlar.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tblPlanlar.setEditTriggers(QAbstractItemView.NoEditTriggers)

        # Sinyaller
        self.cmbSehir.currentIndexChanged.connect(self.hava_verisini_sifirla)
        self.btnGetir.clicked.connect(self.hava_durumu_getir)
        self.btnKaydet.clicked.connect(self.plan_kaydet)
        self.btnListele.clicked.connect(self.planlari_listele)
        self.btnGuncelle.clicked.connect(self.plan_guncelle)
        self.btnSil.clicked.connect(self.plan_sil)

        self.sehirleri_yukle()
        self.planlari_listele()

    def sehirleri_yukle(self):
        self.cmbSehir.clear()
        sehirler = self.db.sehirleri_getir()
        for sehir in sehirler:
            self.cmbSehir.addItem(sehir["name"], sehir["_id"])

    def hava_verisini_sifirla(self):
        self.guncel_hava_verisi = None
        self.lblSicaklik.setText("Sıcaklık: -")
        self.lblNem.setText("Nem: -")
        self.lblRuzgar.setText("Rüzgâr: -")

    def hava_durumu_getir(self):
        sehir_id = self.cmbSehir.currentData()
        if not sehir_id:
            return

        try:
            sehir = self.db.sehir_getir(sehir_id)
            if not sehir:
                QMessageBox.warning(self, "Hata", "Şehir veritabanında bulunamadı.")
                return

            veri = self.api.get_weather(sehir["latitude"], sehir["longitude"])
            current = veri.get("current", {})

            sicaklik = current.get("temperature_2m")
            nem = current.get("relative_humidity_2m")
            ruzgar = current.get("wind_speed_10m")
            zaman = current.get("time", "")

            self.lblSicaklik.setText(f"Sıcaklık: {sicaklik} °C")
            self.lblNem.setText(f"Nem: %{nem}")
            self.lblRuzgar.setText(f"Rüzgâr: {ruzgar} km/s")

            self.guncel_hava_verisi = {
                "city_id": sehir_id,
                "temperature": sicaklik,
                "humidity": nem,
                "wind_speed": ruzgar,
                "weather_time": zaman
            }
        except Exception as e:
            self.hava_verisini_sifirla()
            QMessageBox.critical(self, "API / Bağlantı Hatası", f"Hava durumu alınamadı:\n{e}")

    def plan_kaydet(self):
        secili_sehir_id = self.cmbSehir.currentData()

        # Sorgu yapılmamışsa veya başka şehir seçildiyse engelle
        if not self.guncel_hava_verisi or self.guncel_hava_verisi["city_id"] != secili_sehir_id:
            QMessageBox.warning(self, "Uyarı", "Lütfen önce seçili şehir için hava durumu bilgisini getiriniz.")
            return

        gidis = self.dateGidis.date()
        donus = self.dateDonus.date()

        if donus < gidis:
            QMessageBox.warning(self, "Tarih Hatası", "Dönüş tarihi gidiş tarihinden önce olamaz!")
            return

        plan = {
            "city_id": secili_sehir_id,
            "start_date": gidis.toString("yyyy-MM-dd"),
            "end_date": donus.toString("yyyy-MM-dd"),
            "temperature": self.guncel_hava_verisi["temperature"],
            "humidity": self.guncel_hava_verisi["humidity"],
            "wind_speed": self.guncel_hava_verisi["wind_speed"],
            "weather_time": self.guncel_hava_verisi["weather_time"],
            "note": self.txtNot.toPlainText().strip()
        }

        try:
            self.db.plan_ekle(plan)
            QMessageBox.information(self, "Başarılı", "Seyahat planı veritabanına kaydedildi.")
            self.txtNot.clear()
            self.planlari_listele()
        except Exception as e:
            QMessageBox.critical(self, "Kayıt Hatası", f"Plan kaydedilemedi:\n{e}")

    def planlari_listele(self):
        planlar = self.db.planlari_getir()
        basliklar = ["Şehir", "Gidiş", "Dönüş", "Sıcaklık (°C)", "Nem (%)", "Rüzgâr (km/s)", "Not"]
        self.tblPlanlar.setColumnCount(len(basliklar))
        self.tblPlanlar.setHorizontalHeaderLabels(basliklar)
        self.tblPlanlar.setRowCount(len(planlar))

        for satir, plan in enumerate(planlar):
            sehir = self.db.sehir_getir(plan.get("city_id"))
            sehir_adi = sehir["name"] if sehir else "Bilinmiyor"

            hucreler = [
                sehir_adi,
                plan.get("start_date", ""),
                plan.get("end_date", ""),
                str(plan.get("temperature", "")),
                str(plan.get("humidity", "")),
                str(plan.get("wind_speed", "")),
                plan.get("note", "")
            ]

            for sutun, deger in enumerate(hucreler):
                item = QTableWidgetItem(deger)
                if sutun == 0:
                    item.setData(Qt.UserRole, plan["_id"])
                self.tblPlanlar.setItem(satir, sutun, item)

    def _secili_plan_id_al(self):
        secili_satir = self.tblPlanlar.currentRow()
        if secili_satir < 0:
            QMessageBox.warning(self, "Seçim Yok", "Lütfen tablodan bir plan seçiniz.")
            return None
        return self.tblPlanlar.item(secili_satir, 0).data(Qt.UserRole)

    def plan_guncelle(self):
        plan_id = self._secili_plan_id_al()
        if not plan_id:
            return

        secili_satir = self.tblPlanlar.currentRow()
        mevcut_not = self.tblPlanlar.item(secili_satir, 6).text()

        yeni_not, ok = QInputDialog.getText(
            self, "Not Güncelle", "Yeni seyahat notunu giriniz:", text=mevcut_not
        )
        if ok:
            self.db.plan_guncelle(plan_id, yeni_not.strip())
            QMessageBox.information(self, "Güncellendi", "Seyahat notu güncellendi.")
            self.planlari_listele()

    def plan_sil(self):
        plan_id = self._secili_plan_id_al()
        if not plan_id:
            return

        onay = QMessageBox.question(
            self, "Silme Onayı",
            "Seçili seyahat planını silmek istediğinize emin misiniz?",
            QMessageBox.Yes | QMessageBox.No
        )
        if onay == QMessageBox.Yes:
            self.db.plan_sil(plan_id)
            QMessageBox.information(self, "Silindi", "Seyahat planı silindi.")
            self.planlari_listele()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    pencere = MainWindow()
    pencere.show()
    sys.exit(app.exec_())