@echo off
setlocal
title Dziesiecina II
set "UE="
for /f "tokens=2,*" %%A in ('reg query "HKLM\SOFTWARE\EpicGames\Unreal Engine\5.9" /v InstalledDirectory 2^>nul ^| find "REG_SZ"') do call :szukaj "%%B"
for /f "tokens=2,*" %%A in ('reg query "HKCU\Software\Epic Games\Unreal Engine\Builds" /v 5.9 2^>nul ^| find "REG_SZ"') do call :szukaj "%%B"
call :szukaj "%ProgramFiles%\Epic Games\UE_5.9"
call :szukaj "%USERPROFILE%\Epic Games\UE_5.9"
for %%D in (C D E F G) do call :szukaj "%%D:\Epic Games\UE_5.9"
if not defined UE (
    echo.
    echo Nie znaleziono Unreal Engine 5.9. Bez niego gra sie nie uruchomi.
    echo Jest darmowy: zainstaluj Epic Games Launcher, wejdz w Unreal Engine,
    echo potem Library i dodaj wersje 5.9.
    echo.
    echo Masz juz wersje 5.9? Otworz plik DziesiecinaII.uproject i nacisnij Play.
    echo.
    pause
    exit /b 1
)
echo Uruchamiam gre. Pierwszy start moze potrwac kilkanascie minut.
start "" "%UE%" "%~dp0DziesiecinaII.uproject" -immersive -NoScreenMessages -DKPlay -DKExtraHigh
exit /b 0
:szukaj
if defined UE exit /b 0
if exist "%~1\Engine\Binaries\Win64\UnrealEditor.exe" set "UE=%~1\Engine\Binaries\Win64\UnrealEditor.exe"
exit /b 0
