r"""Project Nimbus — One-Command IPFS Pinning & Mint Metadata Finalizer (Pinata).

Pins the Project Nimbus Genesis Mint Bundle (`nimbus_cover.png`, `WHITEPAPER.md`,
`WHITEPAPER.pdf`, `SHA256SUMS.txt`, and Genesis Vault receipts) to IPFS via Pinata,
automatically injects the real `ipfs://<CID>` URIs into `mint_metadata.json`, and
pins the finalized `mint_metadata.json` so you get a ready-to-mint ERC-721 `tokenURI`.

Usage (PowerShell):
  $env:PINATA_JWT = "<your-pinata-jwt>"
  python C:\Users\Arran\ProjectNimbus\pin_to_ipfs.py

Signature — Visigoth Horizon Vigil
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import requests

ROOT = Path(__file__).resolve().parent
BUNDLE_DIR = ROOT / "ipfs_bundle"
PINATA_FILE_URL = "https://api.pinata.cloud/pinning/pinFileToIPFS"
PINATA_JSON_URL = "https://api.pinata.cloud/pinning/pinJSONToIPFS"


def _pin_single_file(jwt: str, path: Path, pin_name: str) -> str:
    headers = {"Authorization": f"Bearer {jwt}"}
    with open(path, "rb") as fh:
        resp = requests.post(
            PINATA_FILE_URL,
            headers=headers,
            files={"file": (path.name, fh)},
            data={"pinataMetadata": json.dumps({"name": pin_name})},
            timeout=180,
        )
    if resp.status_code != 200:
        raise RuntimeError(f"Pinata pinFile failed ({resp.status_code}): {resp.text[:400]}")
    return str(resp.json()["IpfsHash"])


def _pin_folder(jwt: str, folder: Path, pin_name: str) -> str:
    headers = {"Authorization": f"Bearer {jwt}"}
    file_handles = []
    files_payload: List[Tuple[str, Tuple[str, object]]] = []
    try:
        for p in sorted(folder.rglob("*")):
            if p.is_file():
                rel = f"{folder.name}/{p.relative_to(folder).as_posix()}"
                fh = open(p, "rb")
                file_handles.append(fh)
                files_payload.append(("file", (rel, fh)))
        resp = requests.post(
            PINATA_FILE_URL,
            headers=headers,
            files=files_payload,
            data={"pinataMetadata": json.dumps({"name": pin_name})},
            timeout=300,
        )
    finally:
        for fh in file_handles:
            fh.close()
    if resp.status_code != 200:
        raise RuntimeError(f"Pinata folder pin failed ({resp.status_code}): {resp.text[:400]}")
    return str(resp.json()["IpfsHash"])


def _pin_json(jwt: str, payload: Dict[str, object], pin_name: str) -> str:
    headers = {
        "Authorization": f"Bearer {jwt}",
        "Content-Type": "application/json",
    }
    body = {
        "pinataMetadata": {"name": pin_name},
        "pinataContent": payload,
    }
    resp = requests.post(PINATA_JSON_URL, headers=headers, json=body, timeout=120)
    if resp.status_code != 200:
        raise RuntimeError(f"Pinata pinJSON failed ({resp.status_code}): {resp.text[:400]}")
    return str(resp.json()["IpfsHash"])


def main() -> None:
    jwt = os.environ.get("PINATA_JWT", "").strip()
    if not jwt:
        print(
            "Missing PINATA_JWT environment variable.\n"
            "1. Sign in free at https://app.pinata.cloud -> API Keys -> New Key (enable pinFileToIPFS & pinJSONToIPFS)\n"
            "2. Run in PowerShell:\n"
            '   $env:PINATA_JWT = "<your-jwt>"\n'
            f"   python {Path(__file__).resolve()}",
            file=sys.stderr,
        )
        sys.exit(1)

    cover_p = BUNDLE_DIR / "nimbus_cover.png"
    pdf_p = BUNDLE_DIR / "WHITEPAPER.pdf"
    md_p = BUNDLE_DIR / "WHITEPAPER.md"
    for p in (cover_p, pdf_p, md_p):
        if not p.is_file():
            raise FileNotFoundError(f"Missing bundle file: {p}")

    print("[IPFS] 1/4 Pinning nimbus_cover.png...", flush=True)
    cover_cid = _pin_single_file(jwt, cover_p, "ProjectNimbus_v1_cover.png")
    print(f"       ipfs://{cover_cid}")

    print("[IPFS] 2/4 Pinning WHITEPAPER.pdf...", flush=True)
    pdf_cid = _pin_single_file(jwt, pdf_p, "ProjectNimbus_v1_WHITEPAPER.pdf")
    print(f"       ipfs://{pdf_cid}")

    print("[IPFS] 3/4 Pinning full ipfs_bundle/ folder (whitepaper + cover + Vault receipts)...", flush=True)
    folder_cid = _pin_folder(jwt, BUNDLE_DIR, "ProjectNimbus_v1_GenesisBundle")
    print(f"       ipfs://{folder_cid}")

    meta_p = ROOT / "mint_metadata.json"
    meta = json.loads(meta_p.read_text(encoding="utf-8"))
    meta["image"] = f"ipfs://{cover_cid}"
    meta["animation_url"] = f"ipfs://{pdf_cid}"
    meta["external_url"] = f"ipfs://{folder_cid}"
    meta["provenance"]["ipfs_cids"] = {
        "bundle_folder": f"ipfs://{folder_cid}",
        "nimbus_cover_png": f"ipfs://{cover_cid}",
        "whitepaper_pdf": f"ipfs://{pdf_cid}",
        "whitepaper_md_in_bundle": f"ipfs://{folder_cid}/WHITEPAPER.md",
    }

    final_meta_p = ROOT / "mint_metadata_pinned.json"
    final_meta_p.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    print("[IPFS] 4/4 Pinning finalized mint_metadata.json...", flush=True)
    meta_cid = _pin_json(jwt, meta, "ProjectNimbus_v1_mint_metadata.json")

    print("\n" + "=" * 78)
    print("PROJECT NIMBUS — PINNED TO IPFS (READY TO MINT ON-CHAIN)")
    print("=" * 78)
    print(f"Token URI (Metadata) : ipfs://{meta_cid}")
    print(f"Gateway Preview      : https://gateway.pinata.cloud/ipfs/{meta_cid}")
    print(f"Cover Image CID      : ipfs://{cover_cid}")
    print(f"Whitepaper PDF CID   : ipfs://{pdf_cid}")
    print(f"Full Genesis Folder  : ipfs://{folder_cid}")
    print(f"Saved Locally        : {final_meta_p}")
    print("=" * 78)


if __name__ == "__main__":
    main()
