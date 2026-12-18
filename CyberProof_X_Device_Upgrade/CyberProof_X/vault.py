"""Passphrase-derived authenticated encryption for a local, single-user vault.
No passphrase or plaintext key is saved. Copies/exports and OS memory are not encrypted.
"""
import os, secrets
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from cryptography.exceptions import InvalidTag
MAGIC=b"CPX1"
def derive(password:str,salt:bytes)->bytes:
    if not isinstance(password,str) or len(password)<10:raise ValueError("Use a passphrase of at least 10 characters.")
    return Scrypt(salt=salt,length=32,n=2**15,r=8,p=1).derive(password.encode("utf-8"))
def lock(key:bytes,data:bytes,context:str)->bytes:
    nonce=secrets.token_bytes(12)
    return MAGIC+nonce+AESGCM(key).encrypt(nonce,data,context.encode("utf-8"))
def unlock(key:bytes,data:bytes,context:str)->bytes:
    if not data.startswith(MAGIC) or len(data)<32:raise ValueError("Encrypted record header is invalid.")
    try:return AESGCM(key).decrypt(data[4:16],data[16:],context.encode("utf-8"))
    except InvalidTag:raise ValueError("Wrong passphrase or damaged encrypted record.") from None
def open_vault(directory:Path,password:str)->bytes:
    directory.mkdir(parents=True,exist_ok=True)
    meta=directory/"vault.check"
    if meta.exists():
        raw=meta.read_bytes()
        if len(raw)<48:raise ValueError("Vault header is damaged.")
        salt,check=raw[:16],raw[16:]
        key=derive(password,salt)
        if unlock(key,check,"vault-check")!=b"CyberProof X":raise ValueError("Vault check failed.")
        return key
    if (directory/"cases.vault").exists() or (directory/"originals").exists():raise ValueError("Vault metadata missing; restore it from your backup.")
    salt=secrets.token_bytes(16);key=derive(password,salt)
    with meta.open("xb") as f:f.write(salt+lock(key,b"CyberProof X","vault-check"))
    try:os.chmod(meta,0o600)
    except OSError:pass
    return key
