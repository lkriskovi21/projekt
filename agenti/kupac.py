from __future__ import annotations
import numpy as np
from typing import List, Optional, Dict, TYPE_CHECKING
from dataclasses import dataclass

if TYPE_CHECKING:
    from trziste.trziste import Trziste, Ponuda


@dataclass
class Preferencije:
    max_cijena: float
    preferirana_kvaliteta: float
    osjetljivost_na_cijenu: float
    preferira_dodatne_usluge: Dict[str, float]
    tip_proizvoda: str


class Kupac:
    _id_counter = 0
    
    def __init__(self, budzet: float, preferencije: Preferencije, ime: Optional[str] = None):
        self.id = Kupac._id_counter
        Kupac._id_counter += 1
        self.ime = ime or f"Kupac_{self.id}"
        self.pocetni_budzet = budzet
        self.budzet = budzet
        self.preferencije = preferencije
        self.povijest_kupovina: List = []
        self.zadovoljstvo: List[float] = []
        self._ukupno_potroseno = 0.0
        
    def ocijeni_ponudu(self, ponuda) -> float:
        if ponuda.cijena > self.preferencije.max_cijena:
            return -np.inf
        if ponuda.cijena > self.budzet:
            return -np.inf
        
        cijena_normalizirana = ponuda.cijena / self.preferencije.max_cijena
        score_cijena = (1 - cijena_normalizirana) * self.preferencije.osjetljivost_na_cijenu
        
        razlika_kvalitete = abs(ponuda.kvaliteta - self.preferencije.preferirana_kvaliteta)
        score_kvaliteta = (1 - razlika_kvalitete) * (1 - self.preferencije.osjetljivost_na_cijenu)
        
        score_usluge = 0
        if ponuda.dodatne_usluge and self.preferencije.preferira_dodatne_usluge:
            for usluga, ima_uslugu in ponuda.dodatne_usluge.items():
                if ima_uslugu and usluga in self.preferencije.preferira_dodatne_usluge:
                    score_usluge += self.preferencije.preferira_dodatne_usluge[usluga]
        
        ukupan_score = score_cijena + score_kvaliteta + score_usluge * 0.3
        ukupan_score += np.random.normal(0, 0.05)
        
        return ukupan_score
    
    def odaberi_ponudu(self, ponude: List) -> Optional:
        if not ponude:
            return None
        
        relevantne_ponude = [p for p in ponude if p.tip_proizvoda == self.preferencije.tip_proizvoda]
        if not relevantne_ponude:
            return None
        
        ocijenjena = [(ponuda, self.ocijeni_ponudu(ponuda)) for ponuda in relevantne_ponude]
        prihvatljive = [(p, s) for p, s in ocijenjena if s > -np.inf]
        
        if not prihvatljive:
            return None
        
        najbolja_ponuda, najbolji_score = max(prihvatljive, key=lambda x: x[1])
        
        prag_odluke = 0.3
        if najbolji_score < prag_odluke:
            return None
        
        return najbolja_ponuda
    
    def kupi(self, trziste, kolicina: float = 1.0) -> bool:
        ponude = trziste.dohvati_ponude(self.preferencije.tip_proizvoda)
        odabrana_ponuda = self.odaberi_ponudu(ponude)
        
        if odabrana_ponuda is None:
            return False
        
        kolicina_za_kupnju = min(kolicina, odabrana_ponuda.kolicina)
        ukupna_cijena = odabrana_ponuda.cijena * kolicina_za_kupnju
        
        if ukupna_cijena > self.budzet:
            return False
        
        transakcija = trziste.izvrsi_transakciju(odabrana_ponuda, self.id, kolicina_za_kupnju)
        
        self.budzet -= ukupna_cijena
        self._ukupno_potroseno += ukupna_cijena
        self.povijest_kupovina.append(transakcija)
        
        zadovoljstvo = self._izracunaj_zadovoljstvo(odabrana_ponuda)
        self.zadovoljstvo.append(zadovoljstvo)
        
        return True
    
    def _izracunaj_zadovoljstvo(self, ponuda) -> float:
        cijena_faktor = 1 - (ponuda.cijena / self.preferencije.max_cijena)
        kvaliteta_faktor = ponuda.kvaliteta
        
        zadovoljstvo = (cijena_faktor * self.preferencije.osjetljivost_na_cijenu + 
                       kvaliteta_faktor * (1 - self.preferencije.osjetljivost_na_cijenu))
        
        return np.clip(zadovoljstvo, 0, 1)
    
    def prosjecno_zadovoljstvo(self) -> float:
        if not self.zadovoljstvo:
            return 0.0
        return np.mean(self.zadovoljstvo)
    
    def ukupno_potroseno(self) -> float:
        return self._ukupno_potroseno
    
    def ponovi_budzet(self, dodatni_iznos: float):
        self.budzet += dodatni_iznos
    
    def dohvati_statistiku(self) -> Dict:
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


# ========== SPADE INTEGRACIJA ==========

from spade.agent import Agent
from spade.behaviour import CyclicBehaviour
from spade.message import Message
from spade.template import Template
import json


class KupacAgent(Agent):
    def __init__(self, jid: str, password: str, kupac: Kupac):
        super().__init__(jid, password)
        self.kupac = kupac
        
    async def setup(self):
        print(f"KupacAgent {self.jid} setup započet")
        
        template_cfp = Template()
        template_cfp.set_metadata("performative", "cfp")
        b_kupovina = KupovnaBehaviour()
        self.add_behaviour(b_kupovina, template_cfp)
        
        template_inform = Template()
        template_inform.set_metadata("performative", "inform")
        b_inform = InformBehaviour()
        self.add_behaviour(b_inform, template_inform)
        
        print(f"✓ KupacAgent {self.jid} spreman")


class KupovnaBehaviour(CyclicBehaviour):
    async def run(self):
        msg = await self.receive(timeout=10)
        
        if msg:
            data = json.loads(msg.body)
            ponude_data = data.get("ponude", [])
            
            from trziste.trziste import Ponuda
            ponude = []
            for p_data in ponude_data:
                ponuda = Ponuda(
                    prodavac_id=p_data["prodavac_id"],
                    cijena=p_data["cijena"],
                    kolicina=p_data["kolicina"],
                    kvaliteta=p_data["kvaliteta"],
                    tip_proizvoda=p_data["tip_proizvoda"],
                    dodatne_usluge=p_data.get("dodatne_usluge", {})
                )
                ponude.append(ponuda)
            
            odabrana = self.agent.kupac.odaberi_ponudu(ponude)
            
            if odabrana:
                reply = Message(to=str(msg.sender))
                reply.set_metadata("performative", "accept-proposal")
                reply.body = json.dumps({
                    "kupac_id": self.agent.kupac.id,
                    "prodavac_id": odabrana.prodavac_id,
                    "cijena": odabrana.cijena,
                    "kolicina": 1.0,
                    "tip_proizvoda": odabrana.tip_proizvoda
                })
                await self.send(reply)
                print(f"✓ [{self.agent.jid}] Kupujem od prodavača {odabrana.prodavac_id} za {odabrana.cijena:.2f}")


class InformBehaviour(CyclicBehaviour):
    async def run(self):
        msg = await self.receive(timeout=10)
        
        if msg:
            data = json.loads(msg.body)
            
            if data.get("tip") == "transakcija":
                ukupna_cijena = data["cijena"] * data["kolicina"]
                self.agent.kupac.budzet -= ukupna_cijena
                self.agent.kupac._ukupno_potroseno += ukupna_cijena
                
                from trziste.trziste import Transakcija, Ponuda
                transakcija = Transakcija(
                    vrijeme=data["vrijeme"],
                    prodavac_id=data["prodavac_id"],
                    kupac_id=self.agent.kupac.id,
                    cijena=data["cijena"],
                    kolicina=data["kolicina"],
                    tip_proizvoda=data["tip_proizvoda"]
                )
                self.agent.kupac.povijest_kupovina.append(transakcija)
                
                ponuda = Ponuda(
                    prodavac_id=data["prodavac_id"],
                    cijena=data["cijena"],
                    kolicina=data["kolicina"],
                    kvaliteta=data["kvaliteta"],
                    tip_proizvoda=data["tip_proizvoda"],
                    dodatne_usluge=data.get("dodatne_usluge", {})
                )
                zadovoljstvo = self.agent.kupac._izracunaj_zadovoljstvo(ponuda)
                self.agent.kupac.zadovoljstvo.append(zadovoljstvo)
                print(f"✓ [{self.agent.jid}] Transakcija uspješna! Zadovoljstvo: {zadovoljstvo:.2f}")
            
            elif data.get("tip") == "budzet":
                self.agent.kupac.ponovi_budzet(data["iznos"])
                print(f"✓ [{self.agent.jid}] Primio dodatni budžet: {data['iznos']:.2f}")