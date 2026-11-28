#!/bin/bash
# Collects the app's logs and your questionnaire into send-back.zip. Run in Terminal:  bash collect_results.sh

cd "$(dirname "$0")" || exit 1
rm -rf send-back send-back.zip
mkdir -p send-back
if [ -d app/outputs ]; then cp -R app/outputs send-back/; else echo "Note: no app logs found (app/outputs is missing)."; fi
cp app/practice/spend.csv send-back/ 2>/dev/null || true
found=0
for f in questionnaire*.docx questionnaire*.pages; do
  [ -e "$f" ] && cp "$f" send-back/ && found=1
done
[ "$found" = 1 ] || echo "Note: no questionnaire found next to this script. Attach it to your message yourself."
if zip -qr send-back.zip send-back; then
  echo "Done. Please send this file to Yunus:"
  echo "  $(pwd)/send-back.zip"
else
  echo "Could not make the zip. In Finder, right-click the send-back folder, choose Compress, and send that zip to Yunus."
fi
