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
    vrijeme: int
    prodavac_id: int
    kupac_id: int
    cijena: float
    kolicina: float
    tip_proizvoda: str

@dataclass
class Ponuda:
    prodavac_id: int
    cijena: float
    kolicina: float
    kvaliteta: float  #0-1
    tip_proizvoda: str
    dodatne_usluge: Dict[str, bool] = field(default_factory=dict)


class Trziste:
    
    def __init__(self, naziv: str = "Opće tržište"):
        self.naziv = naziv
        self.vrijeme = 0
        self.transakcije: List[Transakcija] = []
        self.ponude: List[Ponuda] = []
        self.povijest_cijena: Dict[str, List[float]] = {}
        self.aktivni_prodavaci: Dict[int, 'Prodavac'] = {}
        self.aktivni_kupci: Dict[int, 'Kupac'] = {}
        
    def registriraj_prodavaca(self, prodavac):
        self.aktivni_prodavaci[prodavac.id] = prodavac
        
    def registriraj_kupca(self, kupac):
        self.aktivni_kupci[kupac.id] = kupac
        
    def dodaj_ponudu(self, ponuda: Ponuda):
        self.ponude.append(ponuda)
        
    def dohvati_ponude(self, tip_proizvoda: Optional[str] = None) -> List[Ponuda]:
        if tip_proizvoda:
            return [p for p in self.ponude if p.tip_proizvoda == tip_proizvoda]
        return self.ponude.copy()
    
    def izvrsi_transakciju(self, ponuda: Ponuda, kupac_id: int, kolicina: float):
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
        if tip_proizvoda not in self.povijest_cijena or not self.povijest_cijena[tip_proizvoda]:
            return None
        cijene = self.povijest_cijena[tip_proizvoda][-zadnjih_n:]
        return np.mean(cijene) if cijene else None
    
    def dohvati_min_max_cijenu(self, tip_proizvoda: str, zadnjih_n: int = 10) -> Tuple[Optional[float], Optional[float]]:
        if tip_proizvoda not in self.povijest_cijena or not self.povijest_cijena[tip_proizvoda]:
            return None, None
        
        cijene = self.povijest_cijena[tip_proizvoda][-zadnjih_n:]
        return (min(cijene), max(cijene)) if cijene else (None, None)
    
    def dohvati_volatilnost(self, tip_proizvoda: str, zadnjih_n: int = 10) -> Optional[float]:
        if tip_proizvoda not in self.povijest_cijena or not self.povijest_cijena[tip_proizvoda]:
            return None
        
        cijene = self.povijest_cijena[tip_proizvoda][-zadnjih_n:]
        return np.std(cijene) if len(cijene) > 1 else 0.0
    
    def dohvati_trend(self, tip_proizvoda: str, zadnjih_n: int = 10) -> Optional[str]:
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
        self.ponude.clear()
    
    def napreduj_vrijeme(self):
        self.vrijeme += 1
    
    def dohvati_statistiku(self) -> Dict:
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


# ========== SPADE INTEGRACIJA ==========

from spade.agent import Agent
from spade.behaviour import CyclicBehaviour, PeriodicBehaviour
from spade.message import Message
from spade.template import Template
import json
import asyncio
from datetime import timedelta


class TrzisteAgent(Agent):
    
    def __init__(self, jid: str, password: str, trziste: Trziste):
        super().__init__(jid, password)
        self.trziste = trziste
        self.prodavaci_jid = []
        self.kupci_jid = []
        self.trenutne_ponude = []
        
    def registriraj_prodavaca(self, jid: str):
        self.prodavaci_jid.append(jid)
    
    def registriraj_kupca(self, jid: str):
        self.kupci_jid.append(jid)
    
    def dohvati_trziste_info(self):
        info = {
            "vrijeme": self.trziste.vrijeme,
            "cijene_po_tipu": {}
        }
        for tip, cijene in self.trziste.povijest_cijena.items():
            if cijene:
                zadnjih_20 = cijene[-20:]
                info["cijene_po_tipu"][tip] = {
                    "prosjecna": float(np.mean(zadnjih_20)),
                    "min": float(np.min(zadnjih_20)),
                    "max": float(np.max(zadnjih_20)),
                    "volatilnost": float(np.std(zadnjih_20)) if len(zadnjih_20) > 1 else 0.0,
                    "trend": self.trziste.dohvati_trend(tip, 20)
                }
        return info
    
    async def setup(self):
        # Periodični trgovački ciklusi
        trading = TradingBehaviour(period=1.0, start_at=datetime.now() + timedelta(seconds=1))
        self.add_behaviour(trading)
        
        # Template za primanje ponuda
        template_propose = Template()
        template_propose.set_metadata("performative", "propose")
        ponude = PonudePrimanjeBehaviour()
        self.add_behaviour(ponude, template_propose)
        
        # Template za primanje accept-proposal poruka
        template_accept = Template()
        template_accept.set_metadata("performative", "accept-proposal")
        transakcije = TransakcijeBehaviour()
        self.add_behaviour(transakcije, template_accept)


class TradingBehaviour(PeriodicBehaviour):
    async def run(self):
        """Izvršava trgovački ciklus"""
        trziste_agent = self.agent
        trziste_agent.trziste.ocisti_ponude()
        trziste_agent.trenutne_ponude.clear()
        trziste_agent.trziste.napreduj_vrijeme()
        
        print(f"\n--- Ciklus {trziste_agent.trziste.vrijeme} ---")
        
        # 1. Zatraži ponude od prodavača
        trziste_info = json.dumps(trziste_agent.dohvati_trziste_info())
        
        for prodavac_jid in trziste_agent.prodavaci_jid:
            msg = Message(to=prodavac_jid)
            msg.body = "OFFER_REQUEST"
            msg.set_metadata("trziste_info", trziste_info)
            await self.send(msg)
        
        # Čekaj da ponude stignu
        await asyncio.sleep(0.5)
        
        # 2. Pošalji ponude aktivnim kupcima
        if trziste_agent.trenutne_ponude:
            ponude_json = json.dumps({"ponude": trziste_agent.trenutne_ponude})
            
            for kupac_jid in trziste_agent.kupci_jid:
                if np.random.random() < 0.75:  # 75% aktivnosti
                    msg = Message(to=kupac_jid)
                    msg.set_metadata("performative", "cfp")
                    msg.body = ponude_json
                    await self.send(msg)
        
        # Čekaj na odluke kupaca
        await asyncio.sleep(0.5)
        
        # 3. Pošalji dodatni budžet nekim kupcima
        if trziste_agent.trziste.vrijeme % 5 == 0:
            for kupac_jid in trziste_agent.kupci_jid:
                if np.random.random() < 0.3:
                    msg = Message(to=kupac_jid)
                    msg.set_metadata("performative", "inform")
                    msg.body = json.dumps({
                        "tip": "budzet",
                        "iznos": float(np.random.uniform(200, 500))
                    })
                    await self.send(msg)


class PonudePrimanjeBehaviour(CyclicBehaviour):
    
    async def run(self):
        msg = await self.receive(timeout=5)
        
        if msg and msg.get_metadata("performative") == "propose":
            ponuda_data = json.loads(msg.body)
            self.agent.trenutne_ponude.append(ponuda_data)


class TransakcijeBehaviour(CyclicBehaviour):
    async def run(self):
        msg = await self.receive(timeout=5)
        
        if msg and msg.get_metadata("performative") == "accept-proposal":
            # Kupac želi kupiti
            data = json.loads(msg.body)
            prodavac_id = data["prodavac_id"]
            kupac_id = data["kupac_id"]
            cijena = data["cijena"]
            kolicina = data["kolicina"]
            tip_proizvoda = data["tip_proizvoda"]
            
            # Pronađi ponudu
            ponuda_data = next((p for p in self.agent.trenutne_ponude 
                               if p["prodavac_id"] == prodavac_id), None)
            
            if ponuda_data:
                # Zabilježi transakciju
                transakcija = Transakcija(
                    vrijeme=self.agent.trziste.vrijeme,
                    prodavac_id=prodavac_id,
                    kupac_id=kupac_id,
                    cijena=cijena,
                    kolicina=kolicina,
                    tip_proizvoda=tip_proizvoda
                )
                self.agent.trziste.transakcije.append(transakcija)
                
                # Ažuriraj povijest cijena
                if tip_proizvoda not in self.agent.trziste.povijest_cijena:
                    self.agent.trziste.povijest_cijena[tip_proizvoda] = []
                self.agent.trziste.povijest_cijena[tip_proizvoda].append(cijena)
                
                # Obavijesti prodavača
                prodavac_jid = self.agent.prodavaci_jid[prodavac_id]
                prodavac_msg = Message(to=prodavac_jid)
                prodavac_msg.set_metadata("performative", "inform")
                prodavac_msg.body = json.dumps({
                    "tip": "prodaja",
                    "cijena": cijena,
                    "kolicina": kolicina,
                    "trziste_info": self.agent.dohvati_trziste_info()
                })
                await self.send(prodavac_msg)
                
                # Obavijesti kupca
                kupac_msg = Message(to=msg.sender)
                kupac_msg.set_metadata("performative", "inform")
                kupac_msg.body = json.dumps({
                    "tip": "transakcija",
                    "vrijeme": self.agent.trziste.vrijeme,
                    "prodavac_id": prodavac_id,
                    "cijena": cijena,
                    "kolicina": kolicina,
                    "kvaliteta": ponuda_data["kvaliteta"],
                    "tip_proizvoda": tip_proizvoda,
                    "dodatne_usluge": ponuda_data.get("dodatne_usluge", {})
                })
                await self.send(kupac_msg)
                
                # Ukloni ponudu
                self.agent.trenutne_ponude.remove(ponuda_data)
