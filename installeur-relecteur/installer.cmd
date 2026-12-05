@echo off
rem Installe le « Relecteur » de Bulletins anonymes pour l'utilisateur courant, SANS droits administrateur :
rem copie relecteur.html et son modèle dans %LOCALAPPDATA%\Programs\BulletinsAnonymes-Relecteur et crée deux
rem raccourcis (Bureau et menu Démarrer). Le relecteur fonctionne hors ligne : les données restent sur ce poste.
chcp 65001 >nul
setlocal
set "SRC=%~dp0"
if not defined BA_RACINE set "BA_RACINE=%LOCALAPPDATA%\Programs\BulletinsAnonymes-Relecteur"
if not defined BA_MENU set "BA_MENU=%APPDATA%\Microsoft\Windows\Start Menu\Programs"
if not defined BA_BUREAU for /f "usebackq delims=" %%D in (`powershell -NoProfile -Command "[Environment]::GetFolderPath('Desktop')" 2^>nul`) do set "BA_BUREAU=%%D"
if not defined BA_BUREAU set "BA_BUREAU=%USERPROFILE%\Desktop"

if not exist "%SRC%relecteur.html" goto :manque
if not exist "%SRC%relecteur-modele\00.js" goto :manque

echo Installation du « Relecteur » (Bulletins anonymes) dans :
echo   %BA_RACINE%
echo Le relecteur fonctionne hors ligne : aucune donnée ne quitte cet ordinateur.
if not exist "%BA_RACINE%\relecteur-modele" mkdir "%BA_RACINE%\relecteur-modele"
for %%F in (relecteur.html LISEZMOI-relecteur.html LICENCE.txt LICENCES-relecteur.txt desinstaller.cmd) do (
  if exist "%SRC%%%F" copy /y "%SRC%%%F" "%BA_RACINE%\" >nul
)
copy /y "%SRC%relecteur-modele\*.js" "%BA_RACINE%\relecteur-modele\" >nul

set "CIBLE=file:///%BA_RACINE:\=/%/relecteur.html"
setlocal enabledelayedexpansion
set "CIBLE=!CIBLE: =%%20!"
endlocal & set "CIBLE=%CIBLE%"
for %%R in ("%BA_BUREAU%" "%BA_MENU%") do if exist "%%~R" call :raccourci "%%~R"
goto :suite

:raccourci
del /q "%~1\Relecteur (bulletins anonymes).lnk" "%~1\Relecteur (bulletins anonymes).url" 2>nul
set "BA_LNK=%~1\Relecteur (bulletins anonymes).lnk"
set "BA_HTML=%BA_RACINE%\relecteur.html"
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:BA_LNK); $s.TargetPath=$env:BA_HTML; $s.IconLocation=$env:SystemRoot+'\System32\shell32.dll,23'; $s.Description='Relecteur des bulletins anonymes : modèle de langue hors ligne, les données restent sur ce poste'; $s.Save()" >nul 2>&1
if exist "%BA_LNK%" exit /b 0
> "%~1\Relecteur (bulletins anonymes).url" (
  echo [InternetShortcut]
  echo URL=%CIBLE%
  echo IconFile=%SystemRoot%\System32\shell32.dll
  echo IconIndex=23
)
exit /b 0

:manque
echo Fichiers du relecteur introuvables à côté de cet installeur (relecteur.html, dossier relecteur-modele).
echo Décompressez d'abord toute l'archive .zip, puis relancez installer.cmd.
goto :fin

:suite
echo.
echo Installation terminée : raccourci « Relecteur (bulletins anonymes) » sur le Bureau et dans le menu Démarrer.
echo Pour désinstaller : %BA_RACINE%\desinstaller.cmd
if not defined BA_SANS_OUVRIR start "" "%BA_RACINE%\relecteur.html"
:fin
endlocal
if not defined BA_SANS_PAUSE pause
