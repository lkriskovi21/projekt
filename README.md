
# Struktura projekta


projekt/
├── simulacija.py              # Glavni modul za pokretanje simulacije
├── agenti/                    # Paket agenata
│   ├── kupac.py              # Implementacija kupca
│   ├── prodavac.py           # Implementacija prodavača
│   ├── strategije.py         # Prodajne strategije
│   └── __pycache__/
├── trziste/                   # Paket tržišta
│   ├── trziste.py            # Tržište i transakcije
│   └── __pycache__/
├── analiza.ipynb             # Jupyter notebook za analizu rezultata
├── requirements.txt          # Python ovisnosti
├── rezultati_simulacije.json # Izlazni rezultati (generirani)
├── prodavaci_povijest.csv    # Povijest prodavača (generirano)
└── trziste_povijest.csv      # Povijest tržišta (generirano)




### 1. Modul: Tržište (`trziste/trziste.py`)

#### Klasa `Trziste`

Tržište predstavlja centralno mjesto razmjene gdje se odvijaju sve transakcije.

**Ključne odgovornosti:**
- Održavanje liste aktivnih ponuda
- Izvršavanje transakcija
- Praćenje povijesti cijena
- Analiza tržišnih trendova

**Glavne metode:**
```python
# Registracija agenata
registriraj_prodavaca(prodavac)
registriraj_kupca(kupac)

# Upravljanje ponudama
dodaj_ponudu(ponuda)
dohvati_ponude(tip_proizvoda)

# Transakcije
izvrsi_transakciju(ponuda, kupac_id, kolicina)

# Statistika
dohvati_prosjecnu_cijenu(tip_proizvoda, zadnjih_n)
dohvati_trend(tip_proizvoda, zadnjih_n)
dohvati_volatilnost(tip_proizvoda, zadnjih_n)
```

#### Klasa `Ponuda` (dataclass)

Enkapsulira sve informacije o proizvodu:
- `prodavac_id`: Identifikator prodavača
- `cijena`: Cijena proizvoda
- `kolicina`: Dostupna količina
- `kvaliteta`: Kvaliteta (0-1)
- `tip_proizvoda`: Kategorija proizvoda
- `dodatne_usluge`: Dict usluga (garancija, dostava, itd.)

#### Klasa `Transakcija` (dataclass)

Bilježi izvršenu kupoprodaju:
- `vrijeme`: Vremenski korak simulacije
- `prodavac_id`, `kupac_id`: Sudionici
- `cijena`, `kolicina`: Detalji transakcije
- `tip_proizvoda`: Tip proizvoda

---

### 2. Modul: Prodavač (`agenti/prodavac.py`)

#### Klasa `Prodavac`

Autonomni agent koji upravlja proizvodnjom i prodajom proizvoda.

**Atributi:**
- `strategija`: Strategija određivanja cijena
- `troskovi_proizvodnje`: Trošak po jedinici
- `kapacitet_proizvodnje`: Maksimalna proizvodnja
- `kvaliteta`: Kvaliteta proizvoda (0-1)
- `dodatne_usluge`: Dict dodatnih usluga
- `trenutna_zaliha`: Dostupna količina

**Ključne metode:**
```python
proizvedi()                    # Proizvodnja novih jedinica
ponudi_na_trzistu(trziste)     # Stvaranje ponude
obavijesti_o_prodaji(trans)    # Ažuriranje nakon prodaje
obavijesti_o_neuspjehu(trz)    # Bilježenje neuspjeha
prilagodi_strategiju(trziste)  # Adaptacija strategije
```

**Ograničenje trenutne implementacije:** Prodavači prate samo je li ponuda prodana (uspjeh/neuspjeh), ali **ne prate stvarnu dobit**. To znači da neke strategije (npr. AgresivnaSnizenaStrategija) mogu imati visok broj prodaja ali negativnu dobit jer ne uzimaju u obzir troškove proizvodnje. Prilagodba strategije temelji se isključivo na tome je li došlo do prodaje, ne na profitabilnosti.

---

### 3. Modul: Prodajne strategije (`agenti/strategije.py`)

Implementirano je **7 različitih strategija** određivanja cijena.

#### Apstraktna klasa `Strategija`

Definira interface:
```python
odredi_cijenu(trziste, prodavac, tip_proizvoda) -> float
prilagodi_strategiju(trziste, prodavac, uspjeh: bool)
```

#### Implementirane strategije:

| Strategija | Opis | Karakteristike |
|------------|------|----------------|
| **FiksnaCijenaStrategija** | Konstantna cijena | Ne prilagođava se, najjednostavnija |
| **KonkurentskaCijenaStrategija** | Ispod prosjeka | Postavlja cijenu 5% ispod tržišta |
| **DinamickaStrategija** | Praćenje trenda | Prilagođava se rastu/padu tržišta |
| **PremiumStrategija** | Visoke cijene | 130% prosjeka, fokus na kvalitetu |
| **AdaptivnaStrategija** | Učenje iz povijesti | Najkompleksnija, koristi sve podatke |
| **PsihološkaCijenaStrategija** | Psihološke cijene | 99.99, 149.99, itd. |
| **AgresivnaSnizenaStrategija** | Prodor na tržište | Niske početne cijene, postupno raste |

**Primjer - AdaptivnaStrategija:**
```python
class AdaptivnaStrategija(Strategija):
    def odredi_cijenu(self, trziste, prodavac, tip_proizvoda):
        # Analizira: prosjek, trend, volatilnost, min/max cijene
        # Uči iz uspješnih/neuspješnih cijena
        # Dinamički se prilagođava
```

---

### 4. Modul: Kupac (`agenti/kupac.py`)

#### Klasa `Preferencije` (dataclass)

Definira preferencije kupca:
```python
max_cijena: float                           # Budžetsko ograničenje
preferirana_kvaliteta: float                # Željeni nivo (0-1)
osjetljivost_na_cijenu: float              # Težina cijene (0-1)
preferira_dodatne_usluge: Dict[str, float] # Vrijednost usluga
tip_proizvoda: str                          # Traženi proizvod
```

#### Klasa `Kupac`

Autonomni agent koji donosi odluke o kupovini koristeći funkciju ocjenjivanja ponuda.

**Atributi:**
- `budzet`: Raspoloživi novac
- `preferencije`: Osobne preferencije
- `povijest_kupovina`: Lista transakcija
- `zadovoljstvo`: Povijest zadovoljstva

**Funkcija ocjenjivanja ponuda:**

$$\text{score} = \underbrace{(1 - \frac{p}{p_{max}}) \cdot s_{p}}_{\text{cijena}} + \underbrace{(1 - |q - q_{pref}|) \cdot (1 - s_{p})}_{\text{kvaliteta}} + \underbrace{0.3 \cdot \sum u_{i}}_{\text{usluge}} + \mathcal{N}(0, 0.05)$$

gdje je:
- $p$ = cijena ponude
- $p_{max}$ = maksimalna prihvatljiva cijena
- $s_p$ = osjetljivost na cijenu
- $q$ = kvaliteta ponude
- $q_{pref}$ = preferirana kvaliteta
- $u_i$ = bodovi za dodatne usluge

**Ključne metode:**
```python
ocijeni_ponudu(ponuda) -> float      # Višekriterijska evaluacija
odaberi_ponudu(ponude) -> Ponuda     # Odabir najbolje ponude
izvrsi_kupovinu(trziste, ponuda)     # Izvršavanje transakcije
```

---

### 5. Modul: Simulacija (`simulacija.py`)

#### Klasa `Simulacija`

Glavni upravljački modul koji orchestrira cijelu simulaciju.

**Odgovornosti:**
- Inicijalizacija tržišta i agenata
- Postavljanje SPADE infrastrukture
- Izvršavanje simulacijskih koraka
- Prikupljanje i spremanje statistike

**Ključne metode:**
```python
stvori_prodavace(broj, tip_proizvoda)   # Generira raznolike prodavače
stvori_kupce(broj, tip_proizvoda)       # Generira raznolike kupce
pokreni_async(broj_koraka, verbose)     # SPADE simulacija
pokreni_sinkrono(broj_koraka, verbose)  # Sinkrona simulacija (brža)
```

#### SPADE integracija

Svaki agent (Kupac, Prodavač, Tržište) ima SPADE wrapper klasu koja omogućava asinkronu komunikaciju.

**Životni ciklus komunikacije:**

```
1. Prodavač → Tržište: Šalje ponudu (svakih 5s)
2. Tržište: Prima i čuva ponude
3. Kupac → Tržište: Traži dostupne ponude (svakih 3s)
4. Kupac: Ocjenjuje i bira najbolju ponudu
5. Kupac → Tržište: Šalje zahtjev za kupovinu
6. Tržište: Izvršava transakciju
7. Tržište → Prodavač: Obavještava o prodaji
8. Prodavač & Kupac: Ažuriraju svoja stanja
```

**Klase SPADE wrapera:**
- `TrzisteAgent`: Upravlja ponudama i transakcijama
- `ProdavacAgent`: Periodički proizvodi i nudi proizvode
- `KupacAgent`: Periodički traži i kupuje proizvode

---

## 🚀 Instalacija i pokretanje

### Preduvjeti

- Python 3.8+
- pip paket menadžer

### Instalacija

```bash
# Kloniraj ili preuzmi projekt
cd projekt

# Instaliraj ovisnosti
pip install -r requirements.txt
```

### Pokretanje simulacije

#### Sinkrona simulacija (brža, bez SPADE):

```bash
python simulacija.py
```

#### Asinkrona simulacija (s SPADE):

```python
# U simulacija.py, koristi async verziju
await simulacija.pokreni_async(broj_koraka=200)
```

### Analiza rezultata

```bash
# Otvori Jupyter notebook
jupyter notebook analiza.ipynb
```

---

## 📊 Rezultati

### Izlazne datoteke

Simulacija generira tri datoteke:

1. **`rezultati_simulacije.json`** - Agregirana statistika:
   - Ukupan broj transakcija
   - Prosjeke cijene po strategijama
   - Zarade prodavača
   - Potrošnja kupaca

2. **`prodavaci_povijest.csv`** - Detaljna povijest prodavača:
   - ID, ime, strategija
   - Ukupna zarada i troškovi
   - Broj prodaja
   - Povijest cijena

3. **`trziste_povijest.csv`** - Povijest tržišta po koracima:
   - Vrijeme
   - Broj transakcija
   - Prosječna cijena
   - Trendovi

### Analiza

Jupyter notebook `analiza.ipynb` sadrži:
- ✅ Učitavanje i obrada podataka
- 📈 Vizualizacija trenda cijena
- 🏆 Usporedba uspješnosti strategija
- 👥 Analiza ponašanja kupaca
- 📊 Statistika transakcija

### Eksperimentalna postava

**Standardni parametri:**
- Broj prodavača: **7** (svaki s različitom strategijom)
- Broj kupaca: **30**
- Broj koraka: **200**
- Trajanje koraka: 1s (SPADE) ili trenutno (sinkrono)

**Inicijalizacija agenata:**
- Prodavači:
  - Troškovi: 50-80 jedinica (nasumično)
  - Kapacitet: 80-120 jedinica
  - Kvaliteta: 0.5-0.95
- Kupci:
  - Budžet: 1500-3500 jedinica
  - Preferencije: Nasumične u realističnim rasponima

---

## 🛠️ Tehnologije

### Korištene biblioteke

| Biblioteka | Verzija | Namjena |
|------------|---------|---------|
| **NumPy** | ≥2.0.0 | Numeričke operacije i statistika |
| **Pandas** | ≥2.0.0 | Obrada i analiza podataka |
| **SPADE** | ≥3.3.0 | Višeagentni framework |
| **Matplotlib** | ≥3.8.0 | Vizualizacija podataka |
| **Seaborn** | ≥0.13.0 | Statistička vizualizacija |
| **Jupyter** | ≥6.25.0 | Interaktivna analiza |

### Arhitekturni obrasci

- **Strategy Pattern**: Za strategije određivanja cijena
- **Observer Pattern**: SPADE behaviour-i
- **Dataclass Pattern**: Za ponude, transakcije, preferencije
- **Type Checking**: `TYPE_CHECKING` za izbjegavanje kružnih importa

---

## 📈 Ključna zapažanja

### Uspješnost strategija

Različite strategije pokazuju različite performanse ovisno o tržišnim uvjetima:
- **AdaptivnaStrategija**: Najstabilnija, dobra dugoročna profitabilnost
- **KonkurentskaCijenaStrategija**: Visok broj prodaja, niža marža
- **PremiumStrategija**: Niži broj prodaja, visoka marža po transakciji
- **FiksnaCijenaStrategija**: Nestabilna, ovisi o postavci cijene

### Tržišna dinamika

- Cijene teže ravnoteži nakon početne volatilnosti
- Konkurencija među prodavačima snižava prosječnu cijenu
- Kupci s višim budžetom preferiraju kvalitetu
- Dodatne usluge povećavaju privlačnost ponude

---

## 🔮 Mogućnosti proširenja

### Dodatne značajke

- [ ] **Machine learning strategije**: Duboko učenje za optimizaciju cijena
- [ ] **Više tipova proizvoda**: Različite kategorije i tržišta
- [ ] **Sezonalnost**: Vremenski faktori (blagdani, ljetne sale, itd.)
- [ ] **Reputacijski sustav**: Ocjene prodavača od kupaca
- [ ] **Koalicije**: Sporazumi između prodavača
- [ ] **Dinamički ulaz/izlaz**: Agenti koji se pridružuju/napuštaju tržište
- [ ] **Geografski faktori**: Troškovi dostave prema lokaciji

### Tehnička poboljšanja

- [ ] Optimizacija performansi za veće simulacije
- [ ] Real-time dashboard za praćenje simulacije
- [ ] Parametrizirana konfiguracija (YAML/JSON)
- [ ] Unit testovi i CI/CD
- [ ] Docker kontejnerizacija

---

## 📖 Praktična primjena

- **Edukacija**: Učenje o tržišnoj dinamici i ekonomskim principima
- **Istraživanje**: Testiranje ekonomskih hipoteza u kontroliranom okruženju
- **Poslovno planiranje**: Simulacija različitih poslovnih strategija
- **Testiranje algoritama**: Razvoj i evaluacija pricing algoritama

---

## 👥 Autor

Laura

---

## 📄 Licenca

Ovaj projekt je izrađen u edukacijske svrhe.

---

## 🙏 Zahvale

- SPADE framework zajednici
- Python znanstvenoj zajednici
- Svim koji doprinose razvoju open-source alata

---

**Verzija:** 1.0  
**Datum:** Siječanj 2026
