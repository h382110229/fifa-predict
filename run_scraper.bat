@echo off
chcp 65001 >nul
cd /d D:\AIDev\fifa-predict
python src/workers/scheduled_scraper.py >> logs\scraper.log 2>&1
