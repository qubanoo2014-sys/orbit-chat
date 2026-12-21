# Orbit Chat

Osobna aplikacja okienkowa na Windows, Linux i macOS. Znajomi łączą się
ze wspólnym serwerem przez internet. Nie muszą być w tej samej sieci.

## Klient

Wymagany jest Python 3 z Tkinterem.

- Windows — uruchom Windows.bat lub wpisz `py -3 client.py`.
- Linux — wpisz `sh Linux.sh`. W Debianie pakiet Tkintera to python3-tk.
- macOS — otwórz macOS.command lub wpisz `sh macOS.command`.

W oknie wpisz adres opublikowanego serwera, swój nick i nazwę pokoju.
Wybierz Połącz. Wszyscy znajomi muszą użyć tego samego adresu i pokoju.

## Serwer w internecie

Serwer trzeba opublikować na hostingu. Sam plik ZIP nie tworzy adresu
internetowego. Przykładowa publikacja na Render

1. Utwórz repozytorium na GitHubie i umieść w jego głównym folderze
   zawartość tej paczki, w tym katalogi static i templates.
2. W Render wybierz New → Web Service i połącz repozytorium.
3. Wybierz Python i plan Free, jeśli jest dostępny.
4. Build Command — `pip install -r requirements.txt`.
5. Start Command — `gunicorn --workers 1 --threads 4 --bind 0.0.0.0:$PORT app:application`.
6. Po publikacji skopiuj adres strony z Render do pola Adres serwera
   w aplikacji. Przekaż ten adres znajomym.

Możesz też użyć render.yaml w opcji Blueprint. Bezpłatna usługa może
usypiać po bezczynności. Pierwsze połączenie może potrwać około minuty.
Dokumentacja https://render.com/docs/your-first-deploy
Limity https://render.com/docs/free

## Test lokalny

Uruchom `python app.py` na Windows lub `python3 app.py` na Linux/macOS.
W drugim terminalu uruchom client.py. Domyślny adres klienta
http://127.0.0.1:5000 działa tylko na tym samym komputerze.

## O wiadomościach

Pokoje są dostępne dla każdego, kto zna ich nazwę. Nazwa pokoju
nie jest hasłem. Nie wysyłaj danych osobowych, haseł ani poufnych treści.
Nie ma kont użytkowników. Serwer przechowuje do 500 ostatnich wiadomości
łącznie. Klient pokazuje do 100 z wybranego pokoju. Wiadomości znikają
po restarcie serwera. Opcjonalnie można też otworzyć adres serwera w przeglądarce.
