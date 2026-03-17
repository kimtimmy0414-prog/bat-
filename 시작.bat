@echo off
title Discord SelfBot Control

echo ================================================
echo             Discord SelfBot 시작
echo ================================================
echo.

echo 패키지 설치 확인 중...
pip install -q discord.py discord.py-self

echo.
echo 봇을 시작합니다...
echo 종료하려면 Ctrl + C 를 누르세요.
echo.

python main.py

echo.
echo 봇이 종료되었습니다.
pause
