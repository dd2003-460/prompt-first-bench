#!/bin/bash
# persona-advisor launchd 包装：TCC 权限挂在 /bin/bash 上（d-observer 先例），
# python3 直连会被 macOS 拦（Operation not permitted）。
exec /opt/homebrew/bin/python3 /Users/a1-6/Desktop/workspace/pfb/modules/G-think-mechanism/persona-advisor/advisor_wake.py
