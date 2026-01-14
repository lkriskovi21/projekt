import numpy as np
from typing import Optional, Dict, List
from agenti.strategije import Strategija


class Prodavac:
    _id_counter = 0
    
    def __init__(self, 
                 strategija: Strategija,
                 troskovi_proizvodnje: float,
                 kapacitet_proizvodnje: float,
                 kvaliteta: float,
                 tip_proizvoda: str = "Opći proizvod",
                 dodatne_usluge: Optional[Dict[str, bool]] = None,
                 ime: Optional[str] = None):
        self.id = Prodavac._id_counter
        Prodavac._id_counter += 1
        self.ime = ime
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
        if self.trenutna_zaliha < self.kapacitet_proizvodnje * 0.5:
            proizvedeno = self.kapacitet_proizvodnje
            trosak = proizvedeno * self.troskovi_proizvodnje
            self.ukupni_troskovi += trosak
            self.trenutna_zaliha += proizvedeno
        
    def ponudi_na_trzistu(self, trziste):
        if self.trenutna_zaliha <= 0:
            return None
        
        cijena = self.strategija.odredi_cijenu(trziste, self, self.tip_proizvoda)
        self.zadnja_ponudena_cijena = cijena
        self.povijest_cijena.append(cijena)
        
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


# ========== SPADE INTEGRACIJA ==========

from spade.agent import Agent
from spade.behaviour import CyclicBehaviour
from spade.message import Message
import json


class ProdavacAgent(Agent):
    """SPADE agent wrapper oko standardnog prodavača"""
    
    def __init__(self, jid: str, password: str, prodavac: Prodavac):
        super().__init__(jid, password)
        self.prodavac = prodavac
        
    async def setup(self):
        """Postavlja behaviour za ponudu"""
        b = PonudaBehaviour()
        self.add_behaviour(b)


class PonudaBehaviour(CyclicBehaviour):
    """Behaviour za stvaranje i slanje ponuda"""
    
    async def run(self):
        """Čeka zahtjev za ponudu i odgovara"""
        msg = await self.receive(timeout=10)
        
        if msg and msg.body == "OFFER_REQUEST":
            prodavac = self.agent.prodavac
            
            # Proizvedi ako treba
            prodavac.proizvedi()
            
            if prodavac.trenutna_zaliha > 0:
                # Dohvati tržišne informacije
                trziste_info_str = msg.get_metadata("trziste_info")
                trziste_info = json.loads(trziste_info_str) if trziste_info_str else {}
                
                # Odredi cijenu prema strategiji (koristi standardnu metodu)
                # Napravit ćemo mock tržište s potrebnim metodama
                mock_trziste = MockTrziste(trziste_info)
                cijena = prodavac.strategija.odredi_cijenu(mock_trziste, prodavac, prodavac.tip_proizvoda)
                
                prodavac.zadnja_ponudena_cijena = cijena
                prodavac.povijest_cijena.append(cijena)
                
                # Pošalji ponudu tržištu
                reply = Message(to=msg.sender)
                reply.set_metadata("performative", "propose")
                reply.body = json.dumps({
                    "prodavac_id": prodavac.id,
                    "cijena": cijena,
                    "kolicina": prodavac.trenutna_zaliha,
                    "kvaliteta": prodavac.kvaliteta,
                    "tip_proizvoda": prodavac.tip_proizvoda,
                    "dodatne_usluge": prodavac.dodatne_usluge
                })
                await self.send(reply)
        
        elif msg and msg.get_metadata("performative") == "inform":
            # Obavijest o prodaji
            data = json.loads(msg.body)
            prodavac = self.agent.prodavac
            
            if data.get("tip") == "prodaja":
                # Ažuriraj statistiku
                zarada = data["cijena"] * data["kolicina"]
                prodavac.ukupna_zarada += zarada
                prodavac.broj_prodaja += 1
                prodavac.trenutna_zaliha -= data["kolicina"]
                prodavac.povijest_uspjeha.append(True)
                
                # Prilagodi strategiju
                trziste_info = data.get("trziste_info", {})
                mock_trziste = MockTrziste(trziste_info)
                prodavac.strategija.prilagodi_strategiju(mock_trziste, prodavac, True)
            
            elif data.get("tip") == "neuspjeh":
                # Neuspješna ponuda
                prodavac.povijest_uspjeha.append(False)
                trziste_info = data.get("trziste_info", {})
                mock_trziste = MockTrziste(trziste_info)
                prodavac.strategija.prilagodi_strategiju(mock_trziste, prodavac, False)


class MockTrziste:
    """Mock objekt koji omogućava strategijama pristup tržišnim podacima"""
    
    def __init__(self, trziste_info: dict):
        self.info = trziste_info
        self.cijene_po_tipu = trziste_info.get("cijene_po_tipu", {})
    
    def dohvati_prosjecnu_cijenu(self, tip_proizvoda: str, zadnjih_n: int = 10):
        if tip_proizvoda in self.cijene_po_tipu:
            return self.cijene_po_tipu[tip_proizvoda].get("prosjecna")
        return None
    
    def dohvati_min_max_cijenu(self, tip_proizvoda: str, zadnjih_n: int = 10):
        if tip_proizvoda in self.cijene_po_tipu:
            return (
                self.cijene_po_tipu[tip_proizvoda].get("min"),
                self.cijene_po_tipu[tip_proizvoda].get("max")
            )
        return None, None
    
    def dohvati_volatilnost(self, tip_proizvoda: str, zadnjih_n: int = 10):
        if tip_proizvoda in self.cijene_po_tipu:
            return self.cijene_po_tipu[tip_proizvoda].get("volatilnost")
        return None
    
    def dohvati_trend(self, tip_proizvoda: str, zadnjih_n: int = 10):
        if tip_proizvoda in self.cijene_po_tipu:
            return self.cijene_po_tipu[tip_proizvoda].get("trend")
        return None
