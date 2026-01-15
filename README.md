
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



