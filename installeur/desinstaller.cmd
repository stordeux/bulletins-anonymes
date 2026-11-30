@echo off
rem Désinstalle « Bulletins anonymes » (installation par utilisateur, sans droits administrateur).
rem L'appli ne garde aucune donnée : seuls ses fichiers et deux raccourcis sont retirés.
chcp 65001 >nul
setlocal
if not defined BA_RACINE set "BA_RACINE=%LOCALAPPDATA%\Programs\BulletinsAnonymes"
if not defined BA_MENU set "BA_MENU=%APPDATA%\Microsoft\Windows\Start Menu\Programs"
if not defined BA_BUREAU for /f "usebackq delims=" %%D in (`powershell -NoProfile -Command "[Environment]::GetFolderPath('Desktop')" 2^>nul`) do set "BA_BUREAU=%%D"
if not defined BA_BUREAU set "BA_BUREAU=%USERPROFILE%\Desktop"
del /q "%BA_BUREAU%\Bulletins anonymes.url" "%BA_BUREAU%\Bulletins anonymes.lnk" 2>nul
del /q "%BA_MENU%\Bulletins anonymes.url" "%BA_MENU%\Bulletins anonymes.lnk" 2>nul
for %%F in (bulletins.html LISEZMOI.html LICENCE.txt LICENCES.txt) do del /q "%BA_RACINE%\%%F" 2>nul
echo « Bulletins anonymes » est désinstallé.
if not defined BA_SANS_PAUSE pause
rem le dossier, qui contient ce script, est effacé juste après la fin du script
endlocal & start "" /b cmd /c "ping -n 3 127.0.0.1 >nul & rmdir /s /q "%BA_RACINE%""
