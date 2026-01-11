"""
Modul za tržište - dinamično okružje za višeagentnu simulaciju.
Tržište omogućava transakcije između kupaca i prodavača te prati tržišne cijene.
"""

from __future__ import annotations
import numpy as np
from typing import List, Dict, Tuple, Optional, TYPE_CHECKING
from dataclasses import dataclass, field
from datetime import datetime

if TYPE_CHECKING:
    from agenti.prodavac import Prodavac
    from agenti.kupac import Kupac


@dataclass
class Transakcija:
    """Podaci o izvršenoj transakciji"""
    vrijeme: int
    prodavac_id: int
    kupac_id: int
    cijena: float
    kolicina: float
    tip_proizvoda: str


@dataclass
class Ponuda:
    """Ponuda prodavača"""
    prodavac_id: int
    cijena: float
    kolicina: float
    kvaliteta: float  # 0-1
    tip_proizvoda: str
    dodatne_usluge: Dict[str, bool] = field(default_factory=dict)


class Trziste:
    """
    Dinamično tržište koje omogućava interakciju između kupaca i prodavača.
    Prati povijesne cijene i omogućava formiranje tržišnih obrazaca.
    """
    
    def __init__(self, naziv: str = "Opće tržište"):
        self.naziv = naziv
        self.vrijeme = 0
        self.transakcije: List[Transakcija] = []
        self.ponude: List[Ponuda] = []
        self.povijest_cijena: Dict[str, List[float]] = {}
        self.aktivni_prodavaci: Dict[int, 'Prodavac'] = {}
        self.aktivni_kupci: Dict[int, 'Kupac'] = {}
        
    def registriraj_prodavaca(self, prodavac):
        """Registrira prodavača na tržištu"""
        self.aktivni_prodavaci[prodavac.id] = prodavac
        
    def registriraj_kupca(self, kupac):
        """Registrira kupca na tržištu"""
        self.aktivni_kupci[kupac.id] = kupac
        
    def dodaj_ponudu(self, ponuda: Ponuda):
        """Dodaje novu ponudu na tržište"""
        self.ponude.append(ponuda)
        
    def dohvati_ponude(self, tip_proizvoda: Optional[str] = None) -> List[Ponuda]:
        """Vraća sve dostupne ponude (opcionalno filtrirane po tipu)"""
        if tip_proizvoda:
            return [p for p in self.ponude if p.tip_proizvoda == tip_proizvoda]
        return self.ponude.copy()
    
    def izvrsi_transakciju(self, ponuda: Ponuda, kupac_id: int, kolicina: float):
        """Izvršava transakciju između kupca i prodavača"""
        transakcija = Transakcija(
            vrijeme=self.vrijeme,
            prodavac_id=ponuda.prodavac_id,
            kupac_id=kupac_id,
            cijena=ponuda.cijena,
            kolicina=kolicina,
            tip_proizvoda=ponuda.tip_proizvoda
        )
        
        self.transakcije.append(transakcija)
        
        # Ažuriraj povijest cijena
        if ponuda.tip_proizvoda not in self.povijest_cijena:
            self.povijest_cijena[ponuda.tip_proizvoda] = []
        self.povijest_cijena[ponuda.tip_proizvoda].append(ponuda.cijena)
        
        # Ukloni ili smanji ponudu
        if ponuda.kolicina <= kolicina:
            self.ponude.remove(ponuda)
        else:
            ponuda.kolicina -= kolicina
            
        return transakcija
    
    def dohvati_prosjecnu_cijenu(self, tip_proizvoda: str, zadnjih_n: int = 10) -> Optional[float]:
        """Vraća prosječnu cijenu za tip proizvoda iz posljednjih N transakcija"""
        if tip_proizvoda not in self.povijest_cijena or not self.povijest_cijena[tip_proizvoda]:
            return None
        
        cijene = self.povijest_cijena[tip_proizvoda][-zadnjih_n:]
        return np.mean(cijene) if cijene else None
    
    def dohvati_min_max_cijenu(self, tip_proizvoda: str, zadnjih_n: int = 10) -> Tuple[Optional[float], Optional[float]]:
        """Vraća minimalnu i maksimalnu cijenu za tip proizvoda"""
        if tip_proizvoda not in self.povijest_cijena or not self.povijest_cijena[tip_proizvoda]:
            return None, None
        
        cijene = self.povijest_cijena[tip_proizvoda][-zadnjih_n:]
        return (min(cijene), max(cijene)) if cijene else (None, None)
    
    def dohvati_volatilnost(self, tip_proizvoda: str, zadnjih_n: int = 10) -> Optional[float]:
        """Vraća volatilnost (standardnu devijaciju) cijena"""
        if tip_proizvoda not in self.povijest_cijena or not self.povijest_cijena[tip_proizvoda]:
            return None
        
        cijene = self.povijest_cijena[tip_proizvoda][-zadnjih_n:]
        return np.std(cijene) if len(cijene) > 1 else 0.0
    
    def dohvati_trend(self, tip_proizvoda: str, zadnjih_n: int = 10) -> Optional[str]:
        """Vraća trend cijena: 'rast', 'pad', 'stabilan'"""
        if tip_proizvoda not in self.povijest_cijena or len(self.povijest_cijena[tip_proizvoda]) < 2:
            return None
        
        cijene = self.povijest_cijena[tip_proizvoda][-zadnjih_n:]
        if len(cijene) < 2:
            return 'stabilan'
        
        # Jednostavna linearna regresija
        x = np.arange(len(cijene))
        koeficijent = np.polyfit(x, cijene, 1)[0]
        
        prag = 0.01
        if koeficijent > prag:
            return 'rast'
        elif koeficijent < -prag:
            return 'pad'
        else:
            return 'stabilan'
    
    def ocisti_ponude(self):
        """Briše sve trenutne ponude (poziva se na početku svakog koraka)"""
        self.ponude.clear()
    
    def napreduj_vrijeme(self):
        """Pomak vremena za jedan korak"""
        self.vrijeme += 1
    
    def dohvati_statistiku(self) -> Dict:
        """Vraća statistiku tržišta"""
        statistika = {
            'vrijeme': self.vrijeme,
            'broj_transakcija': len(self.transakcije),
            'broj_aktivnih_prodavaca': len(self.aktivni_prodavaci),
            'broj_aktivnih_kupaca': len(self.aktivni_kupci),
            'tipovi_proizvoda': {}
        }
        
        for tip in self.povijest_cijena.keys():
            if self.povijest_cijena[tip]:
                statistika['tipovi_proizvoda'][tip] = {
                    'prosjecna_cijena': self.dohvati_prosjecnu_cijenu(tip),
                    'min_cijena': self.dohvati_min_max_cijenu(tip)[0],
                    'max_cijena': self.dohvati_min_max_cijenu(tip)[1],
                    'volatilnost': self.dohvati_volatilnost(tip),
                    'trend': self.dohvati_trend(tip),
                    'broj_transakcija': len([t for t in self.transakcije if t.tip_proizvoda == tip])
                }
        
        return statistika
    
    def dohvati_uspjeh_prodavaca(self) -> Dict[int, Dict]:
        """Vraća statistiku uspjeha prodavača"""
        uspjeh = {}
        
        for prodavac_id in self.aktivni_prodavaci.keys():
            transakcije_prodavaca = [t for t in self.transakcije if t.prodavac_id == prodavac_id]
            
            uspjeh[prodavac_id] = {
                'broj_transakcija': len(transakcije_prodavaca),
                'ukupna_zarada': sum(t.cijena * t.kolicina for t in transakcije_prodavaca),
                'prosjecna_cijena': np.mean([t.cijena for t in transakcije_prodavaca]) if transakcije_prodavaca else 0,
                'ukupna_kolicina': sum(t.kolicina for t in transakcije_prodavaca)
            }
        
        return uspjeh
