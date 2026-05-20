"""
⚠️ 已废弃 - 请使用 app.py

此文件保留仅为向后兼容。
启动 Dashboard 请执行: streamlit run app.py
"""

import sys
import warnings

warnings.warn(
    "fund_web_dashboard.py is deprecated — use 'streamlit run app.py' instead.",
    DeprecationWarning,
    stacklevel=2,
)

print("⚠️  此文件已废弃，请使用 app.py:")
print("   streamlit run app.py")
sys.exit(1)
