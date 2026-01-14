import numpy as np
from abc import ABC, abstractmethod
from typing import Optional, Dict


class Strategija(ABC):
    def __init__(self, naziv: str):
        self.naziv = naziv
        
    @abstractmethod
    def odredi_cijenu(self, trziste, prodavac, tip_proizvoda: str) -> float:
        pass
    
    @abstractmethod
    def prilagodi_strategiju(self, trziste, prodavac, uspjeh: bool):
        pass


class FiksnaCijenaStrategija(Strategija):

    def __init__(self, fiksna_cijena: float):
        super().__init__("Fiksna cijena")
        self.fiksna_cijena = fiksna_cijena
        
    def odredi_cijenu(self, trziste, prodavac, tip_proizvoda: str) -> float:
        return self.fiksna_cijena
    
    def prilagodi_strategiju(self, trziste, prodavac, uspjeh: bool):
        pass  # Ne prilagođava se


class KonkurentskaCijenaStrategija(Strategija):
    def __init__(self, postotak_ispod_prosjeka: float = 0.05):
        super().__init__("Konkurentska cijena")
        self.postotak_ispod_prosjeka = postotak_ispod_prosjeka
        self.bazna_cijena = 100.0  #Početna cijena (ako nema tržišnih podataka)
        
    def odredi_cijenu(self, trziste, prodavac, tip_proizvoda: str) -> float:
        prosjecna = trziste.dohvati_prosjecnu_cijenu(tip_proizvoda, zadnjih_n=20)
        
        if prosjecna is None:
            return self.bazna_cijena
        cijena = prosjecna * (1 - self.postotak_ispod_prosjeka)
        
        # Osiguraj minimalnu maržu
        minimalna_cijena = prodavac.troskovi_proizvodnje * 1.05
        return max(cijena, minimalna_cijena)
    
    def prilagodi_strategiju(self, trziste, prodavac, uspjeh: bool):
        # Ako prodaja uspije, smanji postotak (budi agresivniji)
        # Ako ne uspije, povećaj postotak (budi konzervativniji)
        if uspjeh:
            self.postotak_ispod_prosjeka = min(0.15, self.postotak_ispod_prosjeka + 0.01)
        else:
            self.postotak_ispod_prosjeka = max(0.01, self.postotak_ispod_prosjeka - 0.01)


class DinamickaStrategija(Strategija):
    def __init__(self):
        super().__init__("Dinamička")
        self.bazna_cijena = 100.0
        self.faktor_prilagodbe = 1.0
        
    def odredi_cijenu(self, trziste, prodavac, tip_proizvoda: str) -> float:
        prosjecna = trziste.dohvati_prosjecnu_cijenu(tip_proizvoda, zadnjih_n=15)
        trend = trziste.dohvati_trend(tip_proizvoda, zadnjih_n=15)
        volatilnost = trziste.dohvati_volatilnost(tip_proizvoda, zadnjih_n=15)
        
        if prosjecna is None:
            return self.bazna_cijena * self.faktor_prilagodbe
        
        cijena = prosjecna * self.faktor_prilagodbe
        
        if trend == 'rast':
            cijena *= 1.05
        elif trend == 'pad':
            cijena *= 0.95

        minimalna_cijena = prodavac.troskovi_proizvodnje * 1.1
        return max(cijena, minimalna_cijena)
    
    def prilagodi_strategiju(self, trziste, prodavac, uspjeh: bool):
        if uspjeh:
            self.faktor_prilagodbe *= 1.02
        else:
            self.faktor_prilagodbe *= 0.98

        self.faktor_prilagodbe = np.clip(self.faktor_prilagodbe, 0.7, 1.3)


class PremiumStrategija(Strategija):
    def __init__(self, premium_faktor: float = 1.3):
        super().__init__("Premium")
        self.premium_faktor = premium_faktor
        self.bazna_cijena = 100.0
        
    def odredi_cijenu(self, trziste, prodavac, tip_proizvoda: str) -> float:
        prosjecna = trziste.dohvati_prosjecnu_cijenu(tip_proizvoda, zadnjih_n=20)
        
        if prosjecna is None:
            return self.bazna_cijena * self.premium_faktor
        
        return prosjecna * self.premium_faktor
    
    def prilagodi_strategiju(self, trziste, prodavac, uspjeh: bool):
        if not uspjeh:
            self.premium_faktor = max(1.15, self.premium_faktor - 0.02)


class AdaptivnaStrategija(Strategija):  
    def __init__(self):
        super().__init__("Adaptivna")
        self.bazna_cijena = 100.0
        self.uspjesne_cijene: list = []
        self.neuspjesne_cijene: list = []
        self.learning_rate = 0.1
      
    def odredi_cijenu(self, trziste, prodavac, tip_proizvoda: str) -> float:
        prosjecna = trziste.dohvati_prosjecnu_cijenu(tip_proizvoda, zadnjih_n=30)
        min_c, max_c = trziste.dohvati_min_max_cijenu(tip_proizvoda, zadnjih_n=30)
        volatilnost = trziste.dohvati_volatilnost(tip_proizvoda, zadnjih_n=30)
        trend = trziste.dohvati_trend(tip_proizvoda, zadnjih_n=30)
        
        if prosjecna is None:
            cijena_osnova = self.bazna_cijena
        else:
            cijena_osnova = prosjecna
        
        # Uči iz povijesti
        if self.uspjesne_cijene and self.neuspjesne_cijene:
            optimalna = np.mean(self.uspjesne_cijene[-10:])
            cijena_osnova = (cijena_osnova + optimalna) / 2
        elif self.uspjesne_cijene:
            optimalna = np.mean(self.uspjesne_cijene[-10:])
            cijena_osnova = optimalna
        
        # Prilagodi trendu
        if trend == 'rast':
            cijena_osnova *= 1.08
        elif trend == 'pad':
            cijena_osnova *= 0.92
        
        # Prilagodi volatilnosti
        if volatilnost and volatilnost > 5:
            cijena_osnova *= 0.95

        cijena = cijena_osnova * np.random.uniform(0.98, 1.02)
        minimalna_cijena = prodavac.troskovi_proizvodnje * 1.08
        return max(cijena, minimalna_cijena)
    
    def prilagodi_strategiju(self, trziste, prodavac, uspjeh: bool):
        # Bilježi uspjehe i neuspjehe za učenje
        zadnja_cijena = prodavac.zadnja_ponudena_cijena
        
        if uspjeh:
            self.uspjesne_cijene.append(zadnja_cijena)
            if len(self.uspjesne_cijene) > 50:
                self.uspjesne_cijene.pop(0)
        else:
            self.neuspjesne_cijene.append(zadnja_cijena)
            if len(self.neuspjesne_cijene) > 50:
                self.neuspjesne_cijene.pop(0)


class PsihološkaCijenaStrategija(Strategija):
    def __init__(self):
        super().__init__("Psihološka cijena")
        self.bazna_cijena = 99.99
        
    def odredi_cijenu(self, trziste, prodavac, tip_proizvoda: str) -> float:
        prosjecna = trziste.dohvati_prosjecnu_cijenu(tip_proizvoda, zadnjih_n=20)
        
        if prosjecna is None:
            return self.bazna_cijena
        cijena_osnova = prosjecna * 0.98
        cijena_cjelobrojna = int(cijena_osnova)
        cijena = cijena_cjelobrojna + 0.99
        
        minimalna_cijena = prodavac.troskovi_proizvodnje * 1.05
        return max(cijena, minimalna_cijena)
    
    def prilagodi_strategiju(self, trziste, prodavac, uspjeh: bool):
        pass


class AgresivnaSnizenaStrategija(Strategija):
    def __init__(self):
        super().__init__("Agresivna sniženа")
        self.bazna_cijena = 95.0
        self.faktor_agresivnosti = 0.90
        
    def odredi_cijenu(self, trziste, prodavac, tip_proizvoda: str) -> float:
        min_c, max_c = trziste.dohvati_min_max_cijenu(tip_proizvoda, zadnjih_n=20)       
        if min_c is None:
            return self.bazna_cijena
        
        # Postavi cijenu ispod minimalne konkurentske cijene
        cijena = min_c * self.faktor_agresivnosti
        
        minimalna_cijena = prodavac.troskovi_proizvodnje * 1.03
        return max(cijena, minimalna_cijena)
    
    def prilagodi_strategiju(self, trziste, prodavac, uspjeh: bool):
        if uspjeh:
            self.faktor_agresivnosti = min(0.95, self.faktor_agresivnosti + 0.01)
        else:
            self.faktor_agresivnosti = max(0.85, self.faktor_agresivnosti - 0.01)
