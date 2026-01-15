import numpy as np
import pandas as pd
from typing import List, Dict
import json
from datetime import datetime
import asyncio

from trziste.trziste import Trziste
from agenti.kupac import Kupac, Preferencije
from agenti.prodavac import Prodavac
from agenti.strategije import (
    FiksnaCijenaStrategija,
    KonkurentskaCijenaStrategija,
    DinamickaStrategija,
    PremiumStrategija,
    AdaptivnaStrategija,
    PsihološkaCijenaStrategija,
    AgresivnaSnizenaStrategija
)

# SPADE wrapperi
from trziste.trziste import TrzisteAgent
from agenti.kupac import KupacAgent
from agenti.prodavac import ProdavacAgent


class Simulacija:
    
    def __init__(self, naziv: str = "Simulacija tržišta", spade_server: str = "localhost"):
        self.naziv = naziv
        self.spade_server = spade_server
        self.trziste = Trziste(naziv)
        self.prodavaci: List[Prodavac] = []
        self.kupci: List[Kupac] = []
        self.povijest_statistika = []
        
        # SPADE agenti
        self.trziste_agent = None
        self.prodavaci_agents = []
        self.kupci_agents = []
        
    def dodaj_prodavaca(self, prodavac: Prodavac):
        """Dodaje prodavača u simulaciju"""
        self.prodavaci.append(prodavac)
        self.trziste.registriraj_prodavaca(prodavac)
        
    def dodaj_kupca(self, kupac: Kupac):
        """Dodaje kupca u simulaciju"""
        self.kupci.append(kupac)
        self.trziste.registriraj_kupca(kupac)
        
    def stvori_prodavace(self, broj: int = 7, tip_proizvoda: str = "Opći proizvod"):
        strategije = [
            FiksnaCijenaStrategija(100.0),
            KonkurentskaCijenaStrategija(0.05),
            DinamickaStrategija(),
            PremiumStrategija(1.25),
            AdaptivnaStrategija(),
            PsihološkaCijenaStrategija(),
            AgresivnaSnizenaStrategija()
        ]
        
        for i in range(min(broj, len(strategije))):
            # Varijabilnost u troškovima i kvaliteti
            troskovi = np.random.uniform(50, 80)
            kvaliteta = np.random.uniform(0.5, 0.95)
            kapacitet = np.random.uniform(80, 120)
            
            # SPECIJALNO: Agresivna snižena strategija ima niže troškove i nižu kvalitetu
            if strategije[i].naziv == "Agresivna sniženа":
                troskovi = np.random.uniform(35, 50)  # Mnogo niži troškovi
                kvaliteta = np.random.uniform(0.3, 0.55)  # Niža kvaliteta
            
            # Neki prodavači nude dodatne usluge
            dodatne_usluge = {}
            if np.random.random() > 0.5:
                dodatne_usluge['garancija'] = True
            if np.random.random() > 0.7:
                dodatne_usluge['dostava'] = True
            
            prodavac = Prodavac(
                strategija=strategije[i],
                troskovi_proizvodnje=troskovi,
                kapacitet_proizvodnje=kapacitet,
                kvaliteta=kvaliteta,
                tip_proizvoda=tip_proizvoda,
                dodatne_usluge=dodatne_usluge,
                ime=f"{strategije[i].naziv} Prodavač"
            )
            
            self.dodaj_prodavaca(prodavac)
    
    def stvori_kupce(self, broj: int = 30, tip_proizvoda: str = "Opći proizvod"):
        for i in range(broj):
            budzet = np.random.uniform(1500, 3500)
            
            # Raznolike preferencije kupaca
            preferencije = Preferencije(
                max_cijena=np.random.uniform(80, 150),
                preferirana_kvaliteta=np.random.uniform(0.4, 0.95),
                osjetljivost_na_cijenu=np.random.uniform(0.3, 0.9),
                preferira_dodatne_usluge={
                    'garancija': np.random.uniform(0.1, 0.3),
                    'dostava': np.random.uniform(0.1, 0.3)
                },
                tip_proizvoda=tip_proizvoda
            )
            
            kupac = Kupac(budzet, preferencije, ime=f"Kupac_{i}")
            self.dodaj_kupca(kupac)
    
    async def _setup_spade_agents(self):
        print("Postavljanje SPADE agenata...")
        
        # Stvori tržište agent
        trziste_jid = f"trziste@{self.spade_server}"
        self.trziste_agent = TrzisteAgent(trziste_jid, "trziste123", self.trziste)
        await self.trziste_agent.start(auto_register=True)
        print(f"✓ Tržište agent pokrenut: {trziste_jid}")
        
        # Stvori prodavače agente
        for i, prodavac in enumerate(self.prodavaci):
            jid = f"prodavac{i}@{self.spade_server}"
            agent = ProdavacAgent(jid, f"prod{i}123", prodavac)
            await agent.start(auto_register=True)
            self.prodavaci_agents.append(agent)
            self.trziste_agent.registriraj_prodavaca(jid)
        print(f"✓ {len(self.prodavaci)} prodavača pokrenuto")
        
        # Stvori kupce agente
        for i, kupac in enumerate(self.kupci):
            jid = f"kupac{i}@{self.spade_server}"
            agent = KupacAgent(jid, f"kup{i}123", kupac)
            await agent.start(auto_register=True)
            self.kupci_agents.append(agent)
            self.trziste_agent.registriraj_kupca(jid)
        print(f"✓ {len(self.kupci)} kupaca pokrenuto")
        print()
    
    async def _stop_spade_agents(self):
        """Zaustavlja sve SPADE agente"""
        print("\nZaustavljanje SPADE agenata...")
        
        for agent in self.kupci_agents:
            await agent.stop()
        
        for agent in self.prodavaci_agents:
            await agent.stop()
        
        if self.trziste_agent:
            await self.trziste_agent.stop()
        
        print("✓ Svi agenti zaustavljeni")
    
    async def pokreni_async(self, broj_koraka: int = 200, verbose: bool = True):
        if verbose:
            print(f"Pokretanje SPADE simulacije '{self.naziv}'...")
            print(f"Broj prodavača: {len(self.prodavaci)}")
            print(f"Broj kupaca: {len(self.kupci)}")
            print(f"Broj koraka: {broj_koraka}")
            print(f"SPADE server: {self.spade_server}\n")
        
        # Postavi i pokreni SPADE agente
        await self._setup_spade_agents()
        
        # Izračunaj trajanje (1 sekunda po ciklusu)
        trajanje = broj_koraka * 1
        
        if verbose:
            print(f"Simulacija će trajati ~{trajanje} sekundi ({trajanje/60:.1f} minuta)")
            print("Pritisni Ctrl+C za prijevremeni kraj\n")
        
        try:
            # Čekaj dok se simulacija izvršava
            start_time = datetime.now()
            
            while self.trziste.vrijeme < broj_koraka:
                await asyncio.sleep(1)
                
                # VAŽNO: Resetuj korak za sve prodavače
                for prodavac in self.prodavaci:
                    prodavac.resetuj_korak()
                
                # Spremi statistiku nakon svakog koraka
                self._spremi_statistiku()
                
                if verbose and (self.trziste.vrijeme % 10 == 0):
                    elapsed = (datetime.now() - start_time).seconds
                    print(f"Korak {self.trziste.vrijeme}/{broj_koraka} | "
                          f"Transakcija: {len(self.trziste.transakcije)} | "
                          f"Vrijeme: {elapsed}s")
                    # DEBUG: Provjeri broj ponuda
                    for p in self.prodavaci:
                        stats = p.dohvati_statistiku()
                        if verbose and self.trziste.vrijeme == 10:
                            print(f"  DEBUG {stats['strategija']}: ponuda={stats['broj_ponuda']}, prodaja={stats['broj_prodaja']}")
        
        except KeyboardInterrupt:
            print("\n\nSimulacija prekinuta!")
        
        # Zaustavi agente
        await self._stop_spade_agents()
        
        if verbose:
            print("\n" + "="*60)
            print("SIMULACIJA ZAVRŠENA")
            print("="*60)
            self._ispisi_konacnu_statistiku()
    
    def izvrsi_korak(self):
        # 0. NOVO: Resetuj flag za novi korak
        for prodavac in self.prodavaci:
            prodavac.resetuj_korak()
        
        # 1. Proizvodnja
        for prodavac in self.prodavaci:
            prodavac.proizvedi()
        
        # 2. Ponude na tržištu
        self.trziste.ocisti_ponude()
        for prodavac in self.prodavaci:
            prodavac.ponudi_na_trzistu(self.trziste)
        
        # 3. Kupci kupuju (slučajnim redoslijedom)
        kupci_shuffled = self.kupci.copy()
        np.random.shuffle(kupci_shuffled)
        
        prodaje_po_prodavacu = {p.id: 0 for p in self.prodavaci}
        
        for kupac in kupci_shuffled:
            # Ne kupuju svi kupci svaki korak
            if np.random.random() < 0.75:  # 75% šanse da će kupac biti aktivan
                if kupac.kupi(self.trziste):
                    # Obavijesti prodavača o prodaji
                    zadnja_kupovina = kupac.povijest_kupovina[-1]
                    prodavac_id = zadnja_kupovina.prodavac_id
                    prodavac = next((p for p in self.prodavaci if p.id == prodavac_id), None)
                    if prodavac:
                        prodavac.obavijesti_o_prodaji(zadnja_kupovina)
                        prodaje_po_prodavacu[prodavac_id] += 1
        
        # 4. Obavijesti o neuspješnim ponudama i prilagodi strategije
        for prodavac in self.prodavaci:
            if prodaje_po_prodavacu[prodavac.id] == 0:
                prodavac.obavijesti_o_neuspjehu(self.trziste)
            prodavac.prilagodi_strategiju(self.trziste)
        
        # 5. Neki kupci dobivaju dodatni budžet (simulacija prihoda)
        for kupac in self.kupci:
            if np.random.random() < 0.3:  # 30% šanse
                kupac.ponovi_budzet(np.random.uniform(200, 500))
        
        # 6. Napreduj vrijeme
        self.trziste.napreduj_vrijeme()
        
        # 7. Spremi statistiku
        self._spremi_statistiku()
    
    def pokreni(self, broj_koraka: int = 200, verbose: bool = True):

        if verbose:
            print(f"Pokretanje simulacije '{self.naziv}'...")
            print(f"Broj prodavača: {len(self.prodavaci)}")
            print(f"Broj kupaca: {len(self.kupci)}")
            print(f"Broj koraka: {broj_koraka}\n")
        
        for korak in range(broj_koraka):
            self.izvrsi_korak()
            
            if verbose and (korak + 1) % 50 == 0:
                print(f"Korak {korak + 1}/{broj_koraka} završen")
                self._ispisi_statistiku()
        
        if verbose:
            print("\n" + "="*60)
            print("SIMULACIJA ZAVRŠENA")
            print("="*60)
            self._ispisi_konacnu_statistiku()
    
    def _spremi_statistiku(self):
        """Sprema statistiku trenutnog koraka"""
        statistika = {
            'vrijeme': self.trziste.vrijeme,
            'trziste': self.trziste.dohvati_statistiku(),
            'prodavaci': [p.dohvati_statistiku() for p in self.prodavaci],
            'kupci_statistika': self._dohvati_statistiku_kupaca()
        }
        self.povijest_statistika.append(statistika)
    
    def _dohvati_statistiku_kupaca(self) -> Dict:
        """Dohvaća agregatnu statistiku kupaca"""
        return {
            'ukupno_kupovina': sum(len(k.povijest_kupovina) for k in self.kupci),
            'prosjecno_zadovoljstvo': np.mean([k.prosjecno_zadovoljstvo() for k in self.kupci]),
            'ukupno_potroseno': sum(k.ukupno_potroseno() for k in self.kupci),
            'prosjecan_budzet': np.mean([k.budzet for k in self.kupci])
        }
    
    def _ispisi_statistiku(self):
        """Ispisuje trenutnu statistiku"""
        stats = self.trziste.dohvati_statistiku()
        print(f"\nStatistika (vrijeme {stats['vrijeme']}):")
        print(f"  Ukupno transakcija: {stats['broj_transakcija']}")
        
        for tip, info in stats['tipovi_proizvoda'].items():
            print(f"  {tip}:")
            print(f"    Prosječna cijena: {info['prosjecna_cijena']:.2f}")
            print(f"    Trend: {info['trend']}")
    
    def _ispisi_konacnu_statistiku(self):
        """Ispisuje konačnu statistiku simulacije"""
        print("\nUSPJEH PRODAVAČA:")
        print("-" * 60)
        
        # Sortiraj prodavače po dobiti
        prodavaci_sortirano = sorted(self.prodavaci, key=lambda p: p.dobit(), reverse=True)
        
        for i, prodavac in enumerate(prodavaci_sortirano, 1):
            stats = prodavac.dohvati_statistiku()
            print(f"{i}. {stats['ime']} ({stats['strategija']})")
            print(f"   Dobit: {stats['dobit']:.2f} | "
                  f"Zarada: {stats['ukupna_zarada']:.2f} | "
                  f"Prodaje: {stats['broj_prodaja']} | "
                  f"Ponude: {stats['broj_ponuda']}")  # DODANO
            print(f"   Stopa uspjeha: {stats['stopa_uspjeha']:.1f}% | "
                  f"Prosječna cijena: {stats['prosjecna_cijena']:.2f} | "
                  f"Marža: {stats['marza']:.1f}%")
            print()
        
        print("\nSTATISTIKA KUPACA:")
        print("-" * 60)
        stats_kupci = self._dohvati_statistiku_kupaca()
        print(f"Ukupno kupovina: {stats_kupci['ukupno_kupovina']}")
        print(f"Prosječno zadovoljstvo: {stats_kupci['prosjecno_zadovoljstvo']:.2%}")
        print(f"Ukupno potrošeno: {stats_kupci['ukupno_potroseno']:.2f}")
        print(f"Prosječan preostali budžet: {stats_kupci['prosjecan_budzet']:.2f}")
    
    def spremi_rezultate(self, ime_datoteke: str = "rezultati_simulacije.json"):
        """Sprema rezultate simulacije u JSON datoteku"""
        rezultati = {
            'naziv': self.naziv,
            'vrijeme_izvrsavanja': datetime.now().isoformat(),
            'broj_koraka': self.trziste.vrijeme,
            'statistika_prodavaca': [p.dohvati_statistiku() for p in self.prodavaci],
            'povijest_statistika': self.povijest_statistika[-100:]  # Zadnjih 100 koraka
        }
        
        with open(ime_datoteke, 'w', encoding='utf-8') as f:
            json.dump(rezultati, f, ensure_ascii=False, indent=2)
        
        print(f"\nRezultati spremljeni u: {ime_datoteke}")
    
    def dohvati_dataframe_prodavaca(self) -> pd.DataFrame:
        """Vraća DataFrame sa statistikom prodavača kroz vrijeme"""
        podaci = []
        
        for stat in self.povijest_statistika:
            vrijeme = stat['vrijeme']
            for prodavac_stat in stat['prodavaci']:
                podaci.append({
                    'vrijeme': vrijeme,
                    'prodavac_id': prodavac_stat['id'],
                    'prodavac_ime': prodavac_stat['ime'],
                    'strategija': prodavac_stat['strategija'],
                    'dobit': prodavac_stat['dobit'],
                    'broj_prodaja': prodavac_stat['broj_prodaja'],
                    'broj_ponuda': prodavac_stat['broj_ponuda'],  # DODANO
                    'prosjecna_cijena': prodavac_stat['prosjecna_cijena'],
                    'stopa_uspjeha': prodavac_stat['stopa_uspjeha']
                })
        
        return pd.DataFrame(podaci)
    
    def dohvati_dataframe_trzista(self) -> pd.DataFrame:
        """Vraća DataFrame sa statistikom tržišta kroz vrijeme"""
        podaci = []
        
        for stat in self.povijest_statistika:
            vrijeme = stat['vrijeme']
            trziste_stat = stat['trziste']
            
            for tip, info in trziste_stat['tipovi_proizvoda'].items():
                podaci.append({
                    'vrijeme': vrijeme,
                    'tip_proizvoda': tip,
                    'prosjecna_cijena': info['prosjecna_cijena'],
                    'min_cijena': info['min_cijena'],
                    'max_cijena': info['max_cijena'],
                    'volatilnost': info['volatilnost'],
                    'trend': info['trend'],
                    'broj_transakcija': info['broj_transakcija']
                })
        
        return pd.DataFrame(podaci)


def main():

    async def run_simulation():
        # Postavi seed za ponovljivost
        np.random.seed(42)
        
        # Stvori simulaciju
        simulacija = Simulacija("Analiza prodajnih strategija SPADE", spade_server="localhost")
        
        # Stvori agente
        simulacija.stvori_prodavace(broj=7, tip_proizvoda="Proizvod")
        simulacija.stvori_kupce(broj=15, tip_proizvoda="Proizvod")
        
        try:
            # Pokreni SPADE simulaciju - PROMIJENJEN broj koraka na 50
            await simulacija.pokreni_async(broj_koraka=50, verbose=True)
            
            # Spremi rezultate
            simulacija.spremi_rezultate("rezultati_simulacije.json")
            
            # Spremi DataFrame-ove za analizu
            df_prodavaci = simulacija.dohvati_dataframe_prodavaca()
            df_prodavaci.to_csv("prodavaci_povijest.csv", index=False, encoding='utf-8')
            print(f"✓ Spremljeno {len(df_prodavaci)} redaka u prodavaci_povijest.csv")
            
            df_trziste = simulacija.dohvati_dataframe_trzista()
            df_trziste.to_csv("trziste_povijest.csv", index=False, encoding='utf-8')
            
            print("\n" + "="*60)
            print("PODACI SPREMLJENI ZA ANALIZU:")
            print("="*60)
            print("  ✓ rezultati_simulacije.json")
            print("  ✓ prodavaci_povijest.csv")
            print("  ✓ trziste_povijest.csv")
            print("\nPokreni analizu u Jupyter notebooku: analiza.ipynb")
        
        except KeyboardInterrupt:
            print("\n\nGašenje programa...")
            await simulacija._stop_spade_agents()
            print("Program zaustavljen.")
    
    # Pokreni async simulaciju
    try:
        asyncio.run(run_simulation())
    except KeyboardInterrupt:
        print("\nProgram prekinut.")


if __name__ == "__main__":
    print("="*60)
    print("SPADE SIMULACIJA TRŽIŠTA")
    print("="*60)
    print("\nPAŽNJA: Prije pokretanja, pokreni 'spade run' u drugom terminalu!\n")
    
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nProgram zaustavljen korisničkom.")
        import sys
        sys.exit(0)

