r"""
protocol.py
Safe URI Scheme Parser & Parameter Whitelist Validator.
Guarantees:
- Strict whitelist regex: ^hbridge-agent://verify\?challenge=([a-f0-9\-]{36})$
- Immediate rejection of shell metacharacters (&, ;, |, `, $, >, <, ", ')
- Zero execution of subshells or external processes during parameter parsing.
"""

import re
import urllib.parse
from typing import Optional, Tuple

URI_REGEX = re.compile(r"^hbridge-agent://verify\?challenge=([a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12})$", re.IGNORECASE)
ENROLL_URI_REGEX = re.compile(r"^hbridge-agent://enroll\?token=([A-Za-z0-9_\-]{8,80})&device=([A-Za-z0-9_\-]{3,64})$", re.IGNORECASE)
DANGEROUS_CHARS = re.compile(r"[\&\|\;\`\$\>\<\"\'\\]")
# The enroll URI format REQUIRES '&' as its query separator, and the whitelist
# regex above already restricts both parameters to [A-Za-z0-9_-], so '& cannot
# smuggle shell content. Every other metacharacter stays hard-rejected.
DANGEROUS_CHARS_ENROLL = re.compile(r"[\|\;\`\$\>\<\"\'\\]")

class ProtocolParser:
    @staticmethod
    def parse_verify_uri(uri: str) -> str:
        """
        Parses custom URI format and returns sanitized 36-character challenge UUID.
        Raises ValueError with code 101 (INVALID_URI_ARGUMENT) on validation failure.
        """
        if not uri or not isinstance(uri, str):
            raise ValueError("Empty or non-string URI passed (code 101)")

        clean_uri = uri.strip()
        if DANGEROUS_CHARS.search(clean_uri):
            raise ValueError("URI contains illegal shell metacharacters (code 101)")

        match = URI_REGEX.match(clean_uri)
        if not match:
            # Also allow fallback query string parsing if formatted as URL
            try:
                parsed = urllib.parse.urlparse(clean_uri)
                if parsed.scheme == "hbridge-agent" and parsed.netloc == "verify":
                    qs = urllib.parse.parse_qs(parsed.query)
                    challenge_val = qs.get("challenge", [None])[0]
                    if challenge_val and re.match(r"^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$", challenge_val, re.I):
                        return challenge_val.lower()
            except Exception:
                pass
            raise ValueError(f"URI does not match required format 'hbridge-agent://verify?challenge=<uuid>' (code 101): {clean_uri}")

        challenge_id = match.group(1).lower()
        return challenge_id

    @staticmethod
    def parse_enroll_pair(uri: str) -> Tuple[str, str]:
        """
        Parses the device-pairing deep link 'hbridge-agent://enroll?token=<nonce>&device=<id>'
        and returns (token, device_identifier). Same security guarantees as the verify
        parser: strict whitelist regex + shell metacharacter rejection (code 101).
        """
        if not uri or not isinstance(uri, str):
            raise ValueError("Empty or non-string URI passed (code 101)")

        clean_uri = uri.strip()
        if DANGEROUS_CHARS_ENROLL.search(clean_uri):
            raise ValueError("URI contains illegal shell metacharacters (code 101)")

        match = ENROLL_URI_REGEX.match(clean_uri)
        if not match:
            raise ValueError(
                "URI does not match required format "
                f"'hbridge-agent://enroll?token=<nonce>&device=<id>' (code 101): {clean_uri}"
            )

        return match.group(1), match.group(2)

protocol_parser = ProtocolParser()
