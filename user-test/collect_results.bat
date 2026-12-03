@echo off
rem Collects the app's logs and your questionnaire into send-back.zip. Double-click this file.
cd /d "%~dp0"
if exist send-back rmdir /s /q send-back
if exist send-back.zip del send-back.zip
mkdir send-back
if exist app\outputs (xcopy /e /i /q app\outputs send-back\outputs >nul) else (echo Note: no app logs found ^(app\outputs is missing^).)
if exist app\practice\spend.csv copy app\practice\spend.csv send-back\ >nul
set found=0
for %%f in (questionnaire*.docx) do (copy "%%f" send-back\ >nul & set found=1)
if "%found%"=="0" echo Note: no questionnaire found next to this file. Attach it to your message yourself.
powershell -NoProfile -c "Compress-Archive -Path send-back -DestinationPath send-back.zip" && (
  echo Done. Please send this file to Yunus:
  echo   %cd%\send-back.zip
) || echo Could not make the zip. Right-click the send-back folder, choose Compress to ZIP file, and send that zip to Yunus.
pause
