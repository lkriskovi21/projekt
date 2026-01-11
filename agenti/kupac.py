"""
Modul za kupce - autonomne agente koji biraju ponude prema cijeni i preferencijama.
"""

from __future__ import annotations
import numpy as np
from typing import List, Optional, Dict, TYPE_CHECKING
from dataclasses import dataclass

if TYPE_CHECKING:
    from trziste.trziste import Trziste, Ponuda


@dataclass
class Preferencije:
    """Preferencije kupca"""
    max_cijena: float  # Maksimalna cijena koju je spreman platiti
    preferirana_kvaliteta: float  # 0-1, koliko cijeni kvalitetu
    osjetljivost_na_cijenu: float  # 0-1, koliko je osjetljiv na cijenu
    preferira_dodatne_usluge: Dict[str, float]  # Koliko vrednuje dodatne usluge
    tip_proizvoda: str  # Koji tip proizvoda traži


class Kupac:
    """
    Autonomni agent kupca koji donosi odluke o kupovini na temelju:
    - Cijene
    - Kvalitete
    - Vlastitih preferencija
    - Povijesnog iskustva
    """
    
    _id_counter = 0
    
    def __init__(self, budzet: float, preferencije: Preferencije, ime: Optional[str] = None):
        self.id = Kupac._id_counter
        Kupac._id_counter += 1
        self.ime = ime or f"Kupac_{self.id}"
        self.pocetni_budzet = budzet
        self.budzet = budzet
        self.preferencije = preferencije
        self.povijest_kupovina: List = []
        self.zadovoljstvo: List[float] = []  # Povijest zadovoljstva po transakciji
        
    def ocijeni_ponudu(self, ponuda) -> float:
        """
        Ocjenjuje ponudu prema vlastitim preferencijama.
        Vraća score (veći = bolji)
        """
        # Ako je cijena iznad maksimalne, ponuda nije prihvatljiva
        if ponuda.cijena > self.preferencije.max_cijena:
            return -np.inf
        
        # Ako kupac nema dovoljno novca
        if ponuda.cijena > self.budzet:
            return -np.inf
        
        # Komponenta cijene (normalizirana, veća cijena = manji score)
        cijena_normalizirana = ponuda.cijena / self.preferencije.max_cijena
        score_cijena = (1 - cijena_normalizirana) * self.preferencije.osjetljivost_na_cijenu
        
        # Komponenta kvalitete
        razlika_kvalitete = abs(ponuda.kvaliteta - self.preferencije.preferirana_kvaliteta)
        score_kvaliteta = (1 - razlika_kvalitete) * (1 - self.preferencije.osjetljivost_na_cijenu)
        
        # Dodatne usluge
        score_usluge = 0
        if ponuda.dodatne_usluge and self.preferencije.preferira_dodatne_usluge:
            for usluga, ima_uslugu in ponuda.dodatne_usluge.items():
                if ima_uslugu and usluga in self.preferencije.preferira_dodatne_usluge:
                    score_usluge += self.preferencije.preferira_dodatne_usluge[usluga]
        
        # Ukupan score
        ukupan_score = score_cijena + score_kvaliteta + score_usluge * 0.3
        
        # Dodaj malo slučajnosti za realističnije ponašanje
        ukupan_score += np.random.normal(0, 0.05)
        
        return ukupan_score
    
    def odaberi_ponudu(self, ponude: List) -> Optional[Ponuda]:
        """
        Odabire najbolju ponudu prema svojim preferencijama.
        Vraća None ako nijedna ponuda nije zadovoljavajuća.
        """
        if not ponude:
            return None
        
        # Filtriraj ponude prema tipu proizvoda
        relevantne_ponude = [p for p in ponude if p.tip_proizvoda == self.preferencije.tip_proizvoda]
        
        if not relevantne_ponude:
            return None
        
        # Ocijeni sve ponude
        ocijenjena = [(ponuda, self.ocijeni_ponudu(ponuda)) for ponuda in relevantne_ponude]
        
        # Filtriraj neprihvatljive ponude
        prihvatljive = [(p, s) for p, s in ocijenjena if s > -np.inf]
        
        if not prihvatljive:
            return None
        
        # Odaberi najbolju ponudu
        najbolja_ponuda, najbolji_score = max(prihvatljive, key=lambda x: x[1])
        
        # Možda neće kupiti čak i ako postoji najbolja ponuda (prag odluke)
        prag_odluke = 0.3  # Minimalni score da bi kupio
        if najbolji_score < prag_odluke:
            return None
        
        return najbolja_ponuda
    
    def kupi(self, trziste, kolicina: float = 1.0) -> bool:
        """
        Pokušava kupiti s tržišta.
        Vraća True ako je kupovina uspješna, False inače.
        """
        ponude = trziste.dohvati_ponude(self.preferencije.tip_proizvoda)
        odabrana_ponuda = self.odaberi_ponudu(ponude)
        
        if odabrana_ponuda is None:
            return False
        
        # Provjeri kolicinu
        kolicina_za_kupnju = min(kolicina, odabrana_ponuda.kolicina)
        ukupna_cijena = odabrana_ponuda.cijena * kolicina_za_kupnju
        
        if ukupna_cijena > self.budzet:
            return False
        
        # Izvrši transakciju
        transakcija = trziste.izvrsi_transakciju(odabrana_ponuda, self.id, kolicina_za_kupnju)
        
        # Ažuriraj budžet
        self.budzet -= ukupna_cijena
        
        # Zabilježi kupovinu
        self.povijest_kupovina.append(transakcija)
        
        # Izračunaj zadovoljstvo (veće = bolje)
        zadovoljstvo = self._izracunaj_zadovoljstvo(odabrana_ponuda)
        self.zadovoljstvo.append(zadovoljstvo)
        
        return True
    
    def _izracunaj_zadovoljstvo(self, ponuda) -> float:
        """Izračunava zadovoljstvo kupovinom (0-1)"""
        # Zadovoljstvo je obrnuto proporcionalno cijeni i direktno proporcionalno kvaliteti
        cijena_faktor = 1 - (ponuda.cijena / self.preferencije.max_cijena)
        kvaliteta_faktor = ponuda.kvaliteta
        
        zadovoljstvo = (cijena_faktor * self.preferencije.osjetljivost_na_cijenu + 
                       kvaliteta_faktor * (1 - self.preferencije.osjetljivost_na_cijenu))
        
        return np.clip(zadovoljstvo, 0, 1)
    
    def prosjecno_zadovoljstvo(self) -> float:
        """Vraća prosječno zadovoljstvo"""
        if not self.zadovoljstvo:
            return 0.0
        return np.mean(self.zadovoljstvo)
    
    def ukupno_potroseno(self) -> float:
        """Vraća ukupno potrošeni iznos"""
        return self.pocetni_budzet - self.budzet
    
    def ponovi_budzet(self, dodatni_iznos: float):
        """Dodaje novac budžetu (simulacija mjesečnog prihoda)"""
        self.budzet += dodatni_iznos
    
    def dohvati_statistiku(self) -> Dict:
        """Vraća statistiku kupca"""
        return {
            'id': self.id,
            'ime': self.ime,
            'budzet': self.budzet,
            'broj_kupovina': len(self.povijest_kupovina),
            'ukupno_potroseno': self.ukupno_potroseno(),
            'prosjecno_zadovoljstvo': self.prosjecno_zadovoljstvo(),
            'preferencije': {
                'max_cijena': self.preferencije.max_cijena,
                'osjetljivost_na_cijenu': self.preferencije.osjetljivost_na_cijenu,
                'preferirana_kvaliteta': self.preferencije.preferirana_kvaliteta
            }
        }
