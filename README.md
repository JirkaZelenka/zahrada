# Zahrada – evidence rostlin

Webová aplikace pro evidenci rostlin, péče, kalendáře úkolů a editoru rozmístění na balkonu či zahradě.

## Stack

- **Backend:** Django 4.2, PostgreSQL (SQLite pro rychlý lokální start)
- **Frontend:** Bootstrap 5, HTMX, Alpine.js (editor layoutu)
- **Obrázky:** Pillow

## Rychlý start (SQLite)

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo     # volitelně – ukázková data
python manage.py seed_species_catalog  # katalog ~50 druhů + ikony/fotky
python manage.py runserver
```

Otevřete [http://127.0.0.1:8000](http://127.0.0.1:8000) a přihlaste se.

## Katalog druhů

Příkaz `seed_species_catalog` načte bylinky, zeleninu, pokojovky, sukulenty a okrasné rostliny vhodné na balkon / do interiéru. Ke každému druhu vygeneruje:

- **profilovou fotku** (zelený rámeček = katalog)
- **stylizovanou ikonu** pro editor lokací

Větší druhy mají výchozí stopu na mřížce `1×2` nebo `2×2`. Velikost lze v editoru změnit; uloží se do profilu rostliny.

## PostgreSQL

```bash
docker compose up -d
copy .env.example .env          # Windows
python manage.py migrate
python manage.py runserver
```

Nastavte v `.env` proměnné `POSTGRES_*` (viz `.env.example`).

## Moduly

| Modul | Účel |
|-------|------|
| `apps/plants` | Druhy, rostliny, události, fotografie |
| `apps/garden` | Lokace, plány, editor mřížky |
| `apps/calendar_app` | Plánované úkoly |
| `apps/dashboard` | Přehled dne |

## Architektura

- UUID primární klíče
- Soft delete u `Plant`, `Location`, `CalendarTask`
- Business logika ve **service vrstvě** (`apps/*/services/`)
- Django CBV pro CRUD
- Připraveno na budoucí moduly (QR, AI, sdílení) bez zásahu do jádra

## Hlavní funkce MVP

- Dashboard – dnešní/zpožděné úkoly, poslední události a fotky
- CRUD rostlin s rychlými akcemi (Zalito, Hnojeno, Přesazeno…)
- Timeline historie a galerie fotek
- Měsíční kalendář úkolů
- Editor rozmístění – mřížka s drag & drop

## Potenciální funkce:
- QR kódy na květináče
- AI rozpoznávání nemocí
- Automatické připomínky podle počasí
- Sdílení zahrad
- Komunitní galerie
- Sdílení layoutů
- Nabídka rostlin k výměně
- Statistiky sklizní
- Export dat
- Mobilní aplikace
- Veřejné profily rostlin
- sociální síť
- marketplace
- statistiky
- notifikace přes e-mail
- mobilní aplikace
- více uživatelů nad jednou zahradou