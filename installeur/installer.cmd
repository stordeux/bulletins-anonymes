@echo off
rem Installe « Bulletins anonymes » pour l'utilisateur courant, SANS droits administrateur :
rem copie l'appli dans %LOCALAPPDATA%\Programs\BulletinsAnonymes et crée deux raccourcis
rem (Bureau et menu Démarrer). Rien n'est envoyé sur Internet, rien n'est modifié ailleurs.
chcp 65001 >nul
setlocal
set "SRC=%~dp0"
if not defined BA_RACINE set "BA_RACINE=%LOCALAPPDATA%\Programs\BulletinsAnonymes"
if not defined BA_MENU set "BA_MENU=%APPDATA%\Microsoft\Windows\Start Menu\Programs"
if not defined BA_BUREAU for /f "usebackq delims=" %%D in (`powershell -NoProfile -Command "[Environment]::GetFolderPath('Desktop')" 2^>nul`) do set "BA_BUREAU=%%D"
if not defined BA_BUREAU set "BA_BUREAU=%USERPROFILE%\Desktop"

if not exist "%SRC%bulletins.html" (
  echo Fichier bulletins.html introuvable à côté de cet installeur.
  echo Décompressez d'abord toute l'archive .zip, puis relancez installer.cmd.
  goto :fin
)

echo Installation de « Bulletins anonymes » dans :
echo   %BA_RACINE%
if not exist "%BA_RACINE%" mkdir "%BA_RACINE%"
for %%F in (bulletins.html LISEZMOI.html LICENCE.txt LICENCES.txt desinstaller.cmd) do (
  if exist "%SRC%%%F" copy /y "%SRC%%%F" "%BA_RACINE%\" >nul
)

rem Raccourcis : un vrai raccourci .lnk (créé par PowerShell, accepte les accents) ; si le poste
rem bloque PowerShell, un raccourci .url qui ouvre la page dans le navigateur par défaut.
set "CIBLE=file:///%BA_RACINE:\=/%/bulletins.html"
setlocal enabledelayedexpansion
set "CIBLE=!CIBLE: =%%20!"
endlocal & set "CIBLE=%CIBLE%"
for %%R in ("%BA_BUREAU%" "%BA_MENU%") do if exist "%%~R" call :raccourci "%%~R"
goto :suite

:raccourci
del /q "%~1\Bulletins anonymes.lnk" "%~1\Bulletins anonymes.url" 2>nul
set "BA_LNK=%~1\Bulletins anonymes.lnk"
set "BA_HTML=%BA_RACINE%\bulletins.html"
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:BA_LNK); $s.TargetPath=$env:BA_HTML; $s.IconLocation=$env:SystemRoot+'\System32\shell32.dll,70'; $s.Description='Analyse de bulletins scolaires pseudonymisés, sans IA'; $s.Save()" >nul 2>&1
if exist "%BA_LNK%" exit /b 0
> "%~1\Bulletins anonymes.url" (
  echo [InternetShortcut]
  echo URL=%CIBLE%
  echo IconFile=%SystemRoot%\System32\shell32.dll
  echo IconIndex=70
)
exit /b 0

:suite
echo.
echo Installation terminée : raccourci « Bulletins anonymes » sur le Bureau et dans le menu Démarrer.
echo Pour désinstaller : %BA_RACINE%\desinstaller.cmd
if not defined BA_SANS_OUVRIR start "" "%BA_RACINE%\bulletins.html"
:fin
endlocal
if not defined BA_SANS_PAUSE pause
