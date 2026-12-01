"""OpenTimestamps: stamp, upgrade and *verify* a manifest's proof without a local Bitcoin node (R10).

Verification recomputes the proof's commitment for the file's SHA-256 and compares it with the merkle root of the
attested block, fetched from two independent block explorers that must agree. Only the block height and hash are
sent to the explorers; the manifest's own hash is sent only to the OTS calendars (stamp/upgrade).
Evidence time = block header time + 2 hours (header times can lag reality; the buffer only makes a forecast look later).
"""
from __future__ import annotations

import hashlib
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
from opentimestamps.core.notary import BitcoinBlockHeaderAttestation, PendingAttestation
from opentimestamps.core.serialize import StreamDeserializationContext
from opentimestamps.core.timestamp import DetachedTimestampFile

from .provenance import USER_AGENT

EXPLORERS = ("https://blockstream.info/api", "https://mempool.space/api")
BUFFER = timedelta(hours=2)
OTS = [str(Path(sys.executable).with_name("ots"))]


def stamp(path: Path) -> Path:
    subprocess.run([*OTS, "stamp", str(path)], check=True)
    return Path(str(path) + ".ots")


def upgrade(ots_path: Path) -> str:
    r = subprocess.run([*OTS, "upgrade", str(ots_path)], capture_output=True, text=True)
    return (r.stdout + r.stderr).strip()


def _block(height: int) -> dict:
    seen = []
    for base in EXPLORERS:
        h = requests.get(f"{base}/block-height/{height}", headers={"User-Agent": USER_AGENT}, timeout=30)
        h.raise_for_status()
        b = requests.get(f"{base}/block/{h.text.strip()}", headers={"User-Agent": USER_AGENT}, timeout=30).json()
        seen.append((b["id"], b["merkle_root"], int(b["timestamp"])))
    if len(set(seen)) != 1:
        raise RuntimeError(f"explorers disagree on block {height}: {seen}")
    bid, root, ts = seen[0]
    return {"hash": bid, "merkle_root": root, "time": ts}


def verify(path: Path, ots_path: Path, network: bool = True) -> dict:
    with open(ots_path, "rb") as fh:
        dtf = DetachedTimestampFile.deserialize(StreamDeserializationContext(fh))
    digest = hashlib.sha256(Path(path).read_bytes()).digest()
    if dtf.file_digest != digest:
        return {"status": "MISMATCH", "detail": "proof is for a different file"}
    bitcoin, pending = [], []
    for msg, att in dtf.timestamp.all_attestations():
        if isinstance(att, BitcoinBlockHeaderAttestation):
            bitcoin.append((att.height, msg))
        elif isinstance(att, PendingAttestation):
            pending.append(att.uri)
    if not bitcoin:
        return {"status": "PENDING", "calendars": sorted(pending)}
    if not network:
        return {"status": "UNVERIFIED_OFFLINE", "heights": sorted(h for h, _ in bitcoin)}
    for height, msg in sorted(bitcoin):
        blk = _block(height)
        if bytes.fromhex(blk["merkle_root"])[::-1] == msg:
            t = datetime.fromtimestamp(blk["time"], timezone.utc)
            return {"status": "VERIFIED", "height": height, "block_hash": blk["hash"],
                    "block_time_utc": t.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "evidence_utc": (t + BUFFER).strftime("%Y-%m-%dT%H:%M:%SZ"), "explorers": list(EXPLORERS)}
    return {"status": "FAILED", "detail": "no attestation matched its block's merkle root"}


if __name__ == "__main__":
    import json
    for p in sys.argv[1:]:
        print(p, upgrade(Path(p + ".ots")) if "--upgrade" in sys.argv else "")
        print(json.dumps(verify(Path(p), Path(p + ".ots")), indent=1))
