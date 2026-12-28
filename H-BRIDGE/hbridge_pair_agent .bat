@echo off
echo ========================================================================
echo        H-BRIDGE: ENDPOINT SECURITY AGENT WORKSTATION ENROLLMENT
echo ========================================================================
echo Attesting physical workstation hardware serials and Ed25519 key...
python agent\hbridge_agent.py --register-protocol
python agent/hbridge_agent.py --enroll "hbridge-agent://enroll?token=jpy2o30hmx6zi45k&device=DEV_ALMO_PRIMARY" --force
pause
