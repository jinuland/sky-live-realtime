"""Reject environment-specific production identifiers and obvious credential literals."""
from pathlib import Path
import re

root=Path(__file__).resolve().parents[1]
for folder in ("api","worker","web","infra","scripts","examples"):
    for path in (root/folder).rglob("*"):
        if not path.is_file() or "__pycache__" in path.parts or path.suffix not in (".py",".sh",".json",".html",".css",".js"):
            continue
        text=path.read_text()
        patterns=(r"(?:AKIA|ASIA)[A-Z0-9]{16}",r"gh[pousr]_[A-Za-z0-9]{20,}",r"-----BEGIN (?:RSA |OPENSSH )?PRIVATE KEY-----",
                  r"\b[0-9]{12}\b",r"i-[0-9a-f]{17}",r"sky-live-mcp-private-",r"/Users/[^/]+/",r"game-forge")
        # The checker itself contains example signatures so it skips its own contents.
        if path==Path(__file__).resolve():
            continue
        for pattern in patterns:
            if re.search(pattern,text):
                raise SystemExit(f"Environment-specific value or credential signature in {path.relative_to(root)}")
print("No production identifiers or credential signatures in distributable sources")
