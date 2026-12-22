# ecommerce-csv-cleaner

Aplikacja Streamlit do porządkowania eksportów produktów w Pandas. Cała logika i interfejs mieszczą się w `app.py`. Po uruchomieniu zobaczysz przykładowy katalog i możesz pobrać go jako CSV.

## Uruchomienie lokalne

W katalogu projektu użyj Pythona 3.12. Na Windows w PowerShell wykonaj

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Na macOS lub Linux użyj

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Otwórz [localhost:8501](http://localhost:8501).

## Przepływ danych

1. Wgraj CSV z unikalnymi nagłówkami. Sprawdź liczbę kolumn i polskie znaki. Jeśli automat źle rozpozna separator, wybierz go ręcznie. Dostępne kodowania to UTF-8, Windows-1250 i ISO-8859-2.
2. Wybierz reguły. Aplikacja przycina odstępy, rozpoznaje puste pola i zachowuje pierwszy z identycznych wierszy. Pomija całkowicie puste linie. Dopiero potem wstawia wskazany tekst w wybranych kolumnach. Identyczne wiersze powstałe wskutek uzupełnienia pozostają w wyniku.
3. Porównaj oryginał z wynikiem i sprawdź usunięte kopie oraz raport braków. W przykładzie z ośmiu wierszy pozostaje sześć. Dwie kategorie dostają wartość „Brak danych”, a brakująca cena i stan pozostają puste.
4. Pobierz CSV (UTF-8 z BOM), JSON (tablica obiektów) albo XML (elementy product z polami field i atrybutem name). Wartości pozostają tekstem, aby zachować zera w SKU i przecinki w cenach. Braki są puste w CSV i XML, a w JSON mają wartość null.

Przetwarzanie odbywa się w pamięci serwera Streamlit. Przy uruchomieniu lokalnym pliki pozostają na komputerze. Kod nie zapisuje katalogu na dysku. Przy imporcie CSV do arkusza wybierz typ tekstowy dla identyfikatorów i wyłącz interpretację formuł dla niezaufanych danych.

## Testy

W środowisku z zainstalowanymi zależnościami uruchom `python -m unittest -v`. Testy obejmują działanie interfejsu, błędy wejścia, deduplikację i eksport do trzech formatów.
