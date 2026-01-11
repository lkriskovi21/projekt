"""
Modul za prodavače - autonomne agente s različitim prodajnim strategijama.
"""

import numpy as np
from typing import Optional, Dict, List
from agenti.strategije import Strategija


class Prodavac:
    """
    Autonomni agent prodavača koji:
    - Koristi određenu prodajnu strategiju
    - Prilagođava ponašanje na temelju uspjeha
    - Donosi odluke o cijenama i količinama
    - Uči iz tržišnih uvjeta
    """
    
    _id_counter = 0
    
    def __init__(self, 
                 strategija: Strategija,
                 troskovi_proizvodnje: float,
                 kapacitet_proizvodnje: float,
                 kvaliteta: float = 0.7,
                 tip_proizvoda: str = "Opći proizvod",
                 dodatne_usluge: Optional[Dict[str, bool]] = None,
                 ime: Optional[str] = None):
        self.id = Prodavac._id_counter
        Prodavac._id_counter += 1
        self.ime = ime or f"Prodavac_{self.id}"
        self.strategija = strategija
        self.troskovi_proizvodnje = troskovi_proizvodnje
        self.kapacitet_proizvodnje = kapacitet_proizvodnje
        self.kvaliteta = kvaliteta  # 0-1
        self.tip_proizvoda = tip_proizvoda
        self.dodatne_usluge = dodatne_usluge or {}
        
        # Statistika
        self.ukupna_zarada = 0.0
        self.ukupni_troskovi = 0.0
        self.broj_prodaja = 0
        self.povijest_cijena: List[float] = []
        self.povijest_uspjeha: List[bool] = []
        self.zadnja_ponudena_cijena: Optional[float] = None
        self.trenutna_zaliha = kapacitet_proizvodnje
        
    def proizvedi(self):
        """Proizvodi samo ako je zaliha niska"""
        # Proizvedi samo ako je zaliha ispod 50% kapaciteta
        if self.trenutna_zaliha < self.kapacitet_proizvodnje * 0.5:
            proizvedeno = self.kapacitet_proizvodnje
            trosak = proizvedeno * self.troskovi_proizvodnje
            self.ukupni_troskovi += trosak
            self.trenutna_zaliha += proizvedeno
        
    def ponudi_na_trzistu(self, trziste):
        """
        Stvara ponudu i stavlja je na tržište prema svojoj strategiji.
        """
        if self.trenutna_zaliha <= 0:
            return None
        
        # Odredi cijenu prema strategiji
        cijena = self.strategija.odredi_cijenu(trziste, self, self.tip_proizvoda)
        self.zadnja_ponudena_cijena = cijena
        self.povijest_cijena.append(cijena)
        
        # Stvori ponudu
        from trziste.trziste import Ponuda
        ponuda = Ponuda(
            prodavac_id=self.id,
            cijena=cijena,
            kolicina=self.trenutna_zaliha,
            kvaliteta=self.kvaliteta,
            tip_proizvoda=self.tip_proizvoda,
            dodatne_usluge=self.dodatne_usluge.copy()
        )
        
        trziste.dodaj_ponudu(ponuda)
        return ponuda
    
    def obavijesti_o_prodaji(self, transakcija):
        """
        Poziva se kada se izvrši prodaja.
        Ažurira stanje prodavača.
        """
        zarada = transakcija.cijena * transakcija.kolicina
        self.ukupna_zarada += zarada
        self.broj_prodaja += 1
        self.trenutna_zaliha -= transakcija.kolicina
        
        # Zabilježi uspjeh
        self.povijest_uspjeha.append(True)
        
    def obavijesti_o_neuspjehu(self, trziste):
        """
        Poziva se ako ponuda nije prodana.
        """
        self.povijest_uspjeha.append(False)
        
    def prilagodi_strategiju(self, trziste):
        """
        Prilagođava strategiju na temelju nedavnog uspjeha.
        """
        if len(self.povijest_uspjeha) > 0:
            zadnji_uspjeh = self.povijest_uspjeha[-1]
            self.strategija.prilagodi_strategiju(trziste, self, zadnji_uspjeh)
    
    def dobit(self) -> float:
        """Izračunava trenutnu dobit"""
        return self.ukupna_zarada - self.ukupni_troskovi
    
    def marza(self) -> float:
        """Izračunava prosječnu maržu"""
        if not self.povijest_cijena:
            return 0.0
        prosjecna_cijena = np.mean(self.povijest_cijena)
        return ((prosjecna_cijena - self.troskovi_proizvodnje) / prosjecna_cijena) * 100
    
    def stopa_uspjeha(self) -> float:
        """Vraća postotak uspješnih ponuda"""
        if not self.povijest_uspjeha:
            return 0.0
        return sum(self.povijest_uspjeha) / len(self.povijest_uspjeha) * 100
    
    def prosjecna_cijena(self) -> float:
        """Vraća prosječnu cijenu"""
        if not self.povijest_cijena:
            return 0.0
        return np.mean(self.povijest_cijena)
    
    def dohvati_statistiku(self) -> Dict:
        """Vraća detaljnu statistiku prodavača"""
        return {
            'id': self.id,
            'ime': self.ime,
            'strategija': self.strategija.naziv,
            'ukupna_zarada': self.ukupna_zarada,
            'ukupni_troskovi': self.ukupni_troskovi,
            'dobit': self.dobit(),
            'broj_prodaja': self.broj_prodaja,
            'stopa_uspjeha': self.stopa_uspjeha(),
            'prosjecna_cijena': self.prosjecna_cijena(),
            'marza': self.marza(),
            'kvaliteta': self.kvaliteta,
            'trenutna_zaliha': self.trenutna_zaliha,
            'tip_proizvoda': self.tip_proizvoda
        }
    
    def reset_statistike(self):
        """Resetira statistike (za nove simulacije)"""
        self.ukupna_zarada = 0.0
        self.ukupni_troskovi = 0.0
        self.broj_prodaja = 0
        self.povijest_cijena.clear()
        self.povijest_uspjeha.clear()
        self.trenutna_zaliha = self.kapacitet_proizvodnje
