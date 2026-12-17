@echo off
chcp 65001 >nul
dotnet "%~dp0spe-cli.dll" %*
