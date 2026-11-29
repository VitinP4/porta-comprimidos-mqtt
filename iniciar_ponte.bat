@echo off
rem Inicia a ponte serial-USB <-> MQTT do porta-comprimidos.
rem Troque COM4 pela porta do seu Arduino (Gerenciador de Dispositivos > Portas).
cd /d "%~dp0ponte"
python ponte_mqtt.py --porta COM4
pause
