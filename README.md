**backgammon-bot**

Aplikacja do gry w tryktraka wraz z botami (losowy, Expectiminimax, Monte Carlo) i modułem badawczym. Kod powstał na potrzeby pracy inżynierskiej.

**Wymagania:**
- JDK 25 zainstalowany lokalnie.
- Dostęp do internetu przy pierwszym uruchomieniu, gdy Gradle pobiera zależności (w tym JavaFX 25).
- Python 3 z pakietami pandas i matplotlib, wyłącznie do analizy wyników.

Gradle nie wymaga instalacji, bo w archiwum jest Gradle Wrapper (wersja 9.6.0). Na Windowsie używa się gradlew.bat zamiast ./gradlew.

**Struktura projektu**
- engine: model gry i silnik reguł,
- bots: interfejs bota, boty, kontrolery rozgrywki,
- gui: interfejs graficzny (JavaFX),
- benchmark: eksperymenty bez interfejsu graficznego,
- benchmark/analysis: skrypt analyze.py do analizy wyników.

**Uruchamianie gry**

Polecenie: ./gradlew :gui:run

W menu wybiera się typ każdego z graczy (człowiek lub bot) oraz parametry botów: głębokość dla Expectiminimax, liczbę symulacji dla Monte Carlo.

**Uruchamianie eksperymentów**

Polecenie: ./gradlew :benchmark:run

Program rozgrywa serie partii z pracy i dopisuje wyniki do pliku results/benchmark-results.csv po każdych 50 partiach. Pełny przebieg trwa kilkadziesiąt godzin (na opisanym w pracy sprzęcie ok. 28 h), a zestawienia z d=3 są najkosztowniejsze. Liczby partii i konfiguracje ustawia się w stałych klasy BenchmarkMain.

**Analiza wyników**

Instalacja zależności: pip install -r benchmark/analysis/requirments.txt

Uruchomienie: python benchmark/analysis/analyze.py ścieżka/do/benchmark-results.csv

Skrypt zapisuje obok pliku CSV zestawienia (*-summary.csv, *-colors.csv, *-wintypes.csv) oraz wykresy (PDF i PNG) w katalogu plots.