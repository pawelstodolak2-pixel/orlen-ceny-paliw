# Hurtowe ceny paliw ORLEN

Projekt pobiera publicznie dostępne dane z API wykorzystywanego przez stronę ORLEN i zapisuje historię w `data/orlen_prices.csv` oraz `data/prices.json`.

## Uruchomienie lokalne

Wymagany Python 3.10 lub nowszy.

```bash
python -m venv .venv
```

Windows:
```powershell
.venv\Scripts\activate
```

Instalacja:
```bash
python -m pip install -r requirements.txt
python update_prices.py
```

## GitHub Actions

1. Utwórz publiczne repozytorium GitHub.
2. Wgraj wszystkie pliki i foldery projektu.
3. Wejdź w Settings → Actions → General.
4. W sekcji Workflow permissions zaznacz `Read and write permissions`.
5. Wejdź w Actions → Codzienna aktualizacja cen ORLEN → Run workflow.
6. Włącz GitHub Pages: Settings → Pages → Deploy from a branch → `main` / `/ (root)`.

GitHub Actions ma dwa wpisy UTC, ponieważ Polska zmienia czas zimowy i letni. Skrypt sprawdza strefę `Europe/Warsaw` i wykonuje automatyczne pobranie tylko wtedy, gdy lokalnie jest godzina 00. Harmonogram GitHub może mieć opóźnienie i nie gwarantuje uruchomienia dokładnie o 00:05.

## Ważne informacje o zł/t

ORLEN publikuje wiele cen w PLN/m³. Przeliczenie na PLN/t wymaga gęstości produktu. W `update_prices.py` znajdują się orientacyjne gęstości dla popularnych paliw silnikowych i Ekotermu. Tak wyliczona cena za tonę jest szacunkowa. Dla pozostałych paliw bez zdefiniowanej gęstości strona pokaże „Brak przeliczenia”, zamiast zgadywać. Możesz edytować `DENSITIES_KG_M3`, jeśli posiadasz wiarygodne dane o gęstości.

Dane źródłowe i archiwizacja zależą od dostępności nieoficjalnego, publicznego API ORLEN. API może zostać zmienione lub czasowo blokować zapytania. Projekt nie jest oficjalnym produktem ORLEN.

## Pliki

- `update_prices.py` – pobieranie, konwersja i wyliczanie zmian.
- `index.html` – strona z tabelą i filtrami.
- `.github/workflows/update.yml` – automatyczne uruchamianie i zapis zmian.
- `data/prices.json` – dane odczytywane przez stronę.
- `data/orlen_prices.csv` – pełny plik archiwum tworzony po pierwszym pobraniu.
