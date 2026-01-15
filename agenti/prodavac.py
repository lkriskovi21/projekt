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
        self.broj_ponuda = 0  # NOVO: Ukupan broj pokušaja prodaje
        self.povijest_cijena: List[float] = []
        self.zadnja_ponudena_cijena: Optional[float] = None
        self.trenutna_zaliha = kapacitet_proizvodnje
        self.ponuda_u_ovom_koraku = False  # NOVO: Da li je ponudio u ovom koraku
        
    def proizvedi(self):
        if self.trenutna_zaliha < self.kapacitet_proizvodnje * 0.5:
            proizvedeno = self.kapacitet_proizvodnje
            trosak = proizvedeno * self.troskovi_proizvodnje
            self.ukupni_troskovi += trosak
            self.trenutna_zaliha += proizvedeno
        
    def ponudi_na_trzistu(self, trziste):
        if self.trenutna_zaliha <= 0:
            self.ponuda_u_ovom_koraku = False
            return None
        
        cijena = self.strategija.odredi_cijenu(trziste, self, self.tip_proizvoda)
        self.zadnja_ponudena_cijena = cijena
        self.povijest_cijena.append(cijena)
        
        # IZMIJENJENO: Bilježi da je napravio ponudu
        self.ponuda_u_ovom_koraku = True
        self.broj_ponuda += 1
        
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
        
    def obavijesti_o_neuspjehu(self, trziste):
        """
        IZMIJENJENO: Ne radi ništa, brojač ponuda se ažurira u ponudi_na_trzistu
        """
        pass
    
    def resetuj_korak(self):
        """Resetuje flag za novi korak - NE resetira broj_ponuda!"""
        self.ponuda_u_ovom_koraku = False
        # broj_ponuda je kumulativna statistika kroz cijelu simulaciju
        
    def prilagodi_strategiju(self, trziste):
        """
        Prilagođava strategiju na temelju nedavnog uspjeha.
        """
        # IZMIJENJENO: Uspjeh se mjeri po tome da li je bilo prodaje u koraku kad je ponudio
        if self.ponuda_u_ovom_koraku:
            zadnji_uspjeh = self.broj_prodaja > 0  # Da li je bilo ikakve prodaje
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
        """IZMIJENJENO: Vraća postotak uspješnih ponuda (prodaja / ukupno ponuda)"""
        if self.broj_ponuda == 0:
            return 0.0
        return (self.broj_prodaja / self.broj_ponuda) * 100
    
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
            'broj_ponuda': self.broj_ponuda,  # NOVO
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
        self.broj_ponuda = 0  # NOVO
        self.povijest_cijena.clear()
        self.trenutna_zaliha = self.kapacitet_proizvodnje
        self.ponuda_u_ovom_koraku = False  # NOVO


# ========== SPADE INTEGRACIJA ==========

from spade.agent import Agent
from spade.behaviour import CyclicBehaviour
from spade.message import Message
from spade.template import Template
import json


class ProdavacAgent(Agent):
    """SPADE agent wrapper oko standardnog prodavača"""
    
    def __init__(self, jid: str, password: str, prodavac: Prodavac):
        super().__init__(jid, password)
        self.prodavac = prodavac
        
    async def setup(self):
        """Postavlja behaviour za ponudu"""
        print(f"ProdavacAgent {self.jid} setup započet")
        
        # Template za OFFER_REQUEST poruke
        template_offer = Template()
        template_offer.body = "OFFER_REQUEST"
        b_offer = PonudaBehaviour()
        self.add_behaviour(b_offer, template_offer)
        
        # Template za INFORM poruke (prodaja/neuspjeh)
        template_inform = Template()
        template_inform.set_metadata("performative", "inform")
        b_inform = InformBehaviour()
        self.add_behaviour(b_inform, template_inform)
        
        print(f"✓ ProdavacAgent {self.jid} spreman")


class PonudaBehaviour(CyclicBehaviour):
    """Behaviour za stvaranje i slanje ponuda"""
    
    async def run(self):
        """Čeka zahtjev za ponudu i odgovara"""
        msg = await self.receive(timeout=10)
        
        if msg:
            prodavac = self.agent.prodavac
            
            # Proizvedi ako treba
            prodavac.proizvedi()
            
            if prodavac.trenutna_zaliha > 0:
                # Dohvati tržišne informacije
                trziste_info_str = msg.get_metadata("trziste_info")
                trziste_info = json.loads(trziste_info_str) if trziste_info_str else {}
                
                # Odredi cijenu prema strategiji
                mock_trziste = MockTrziste(trziste_info)
                cijena = prodavac.strategija.odredi_cijenu(mock_trziste, prodavac, prodavac.tip_proizvoda)
                
                prodavac.zadnja_ponudena_cijena = cijena
                prodavac.povijest_cijena.append(cijena)
                prodavac.ponuda_u_ovom_koraku = True
                prodavac.broj_ponuda += 1
                
                # Pošalji ponudu tržištu
                reply = Message(to=str(msg.sender))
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


class InformBehaviour(CyclicBehaviour):
    """Behaviour za primanje obavijesti o prodaji/neuspjehu"""
    
    async def run(self):
        """Prima obavijesti od tržišta"""
        msg = await self.receive(timeout=10)
        
        if msg:
            data = json.loads(msg.body)
            prodavac = self.agent.prodavac
            
            if data.get("tip") == "prodaja":
                # Ažuriraj statistiku
                zarada = data["cijena"] * data["kolicina"]
                prodavac.ukupna_zarada += zarada
                prodavac.broj_prodaja += 1
                prodavac.trenutna_zaliha -= data["kolicina"]
                print(f"✓ [{self.agent.jid}] PRODAJA! Zarada: {zarada:.2f}")
            
            elif data.get("tip") == "neuspjeh":
                # Prilagodi strategiju
                trziste_info = data.get("trziste_info", {})
                mock_trziste = MockTrziste(trziste_info)
                prodavac.strategija.prilagodi_strategiju(mock_trziste, prodavac, False)
                print(f"[{self.agent.jid}] Neuspješna ponuda, prilagođavam strategiju")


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
