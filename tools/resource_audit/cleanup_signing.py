#!/usr/bin/env python3
"""Ed25519 permit signing for AEGIS-DESTRUCTIVE-CLEANUP-001.

The cleanup permit is signed by a coordinator-only key that lane agents do not
hold. This module is deliberately dependency-free: it implements Ed25519 as
specified by RFC 8032 using only the Python standard library (hashlib), so the
guard keeps its standard-library-only posture and no third-party crypto package
must be installed on a lane host.

Scope of this module:

* Ed25519 key generation, signing and verification (RFC 8032 section 5.1).
* Coordinator key-store parsing: a small JSON file listing active coordinator
  public keys by fingerprint. The store is the trust anchor; a permit's own
  public key is never trusted merely because the permit names it.
* Canonical byte serialization for the signed permit fields. The domain prefix
  keeps these signatures from being valid in another protocol that happens to
  sign the same JSON.
* A tiny command-line helper the coordinator uses once to create a key pair and
  a matching trust store. The private seed is written to a separate file and is
  never printed to standard output.

This module is isolated on purpose. An independent RFC 8032 test-vector suite
(tests/test_cleanup_signing.py) exercises it directly, so a defect here is
attributed to this file rather than to the guard's policy logic.
"""

from __future__ import annotations

import argparse
import base64
import ctypes
import hashlib
import json
import os
import stat
import sys
from pathlib import Path
from typing import Any, Mapping

# ---------------------------------------------------------------------------
# Ed25519, RFC 8032 section 5.1. Field and group arithmetic use Python big
# integers; the implementation is compact and constant-shape rather than
# constant-time. Permit signing is an offline coordinator action and permit
# verification handles public data only, so the timing side channel is not a
# secret-bearing path here.
# ---------------------------------------------------------------------------

_P = 2**255 - 19
_L = 2**252 + 27742317777372353535851937790883648493
_D = (-121665 * pow(121666, _P - 2, _P)) % _P
_I = pow(2, (_P - 1) // 4, _P)

_BY = (4 * pow(5, _P - 2, _P)) % _P


def _recover_x(y: int) -> int:
    xx = ((y * y - 1) * pow(_D * y * y + 1, _P - 2, _P)) % _P
    x = pow(xx, (_P + 3) // 8, _P)
    if (x * x - xx) % _P != 0:
        x = (x * _I) % _P
    if x % 2 != 0:
        x = _P - x
    return x


_BX = _recover_x(_BY)
_BASE = (_BX, _BY, 1, (_BX * _BY) % _P)
_IDENTITY = (0, 1, 1, 0)


def _point_add(
    left: tuple[int, int, int, int], right: tuple[int, int, int, int]
) -> tuple[int, int, int, int]:
    x1, y1, z1, t1 = left
    x2, y2, z2, t2 = right
    a = ((y1 - x1) * (y2 - x2)) % _P
    b = ((y1 + x1) * (y2 + x2)) % _P
    c = (t1 * 2 * _D * t2) % _P
    d = (z1 * 2 * z2) % _P
    e = (b - a) % _P
    f = (d - c) % _P
    g = (d + c) % _P
    h = (b + a) % _P
    return ((e * f) % _P, (g * h) % _P, (f * g) % _P, (e * h) % _P)


def _scalar_mult(
    point: tuple[int, int, int, int], scalar: int
) -> tuple[int, int, int, int]:
    result = _IDENTITY
    addend = point
    while scalar:
        if scalar & 1:
            result = _point_add(result, addend)
        addend = _point_add(addend, addend)
        scalar >>= 1
    return result


def _encode_point(point: tuple[int, int, int, int]) -> bytes:
    x, y, z, _ = point
    inverse = pow(z, _P - 2, _P)
    x = (x * inverse) % _P
    y = (y * inverse) % _P
    return (y | ((x & 1) << 255)).to_bytes(32, "little")


def _decode_point(encoded: bytes) -> tuple[int, int, int, int]:
    if len(encoded) != 32:
        raise ValueError("an Ed25519 point is exactly 32 bytes")
    raw = int.from_bytes(encoded, "little")
    sign = raw >> 255
    y = raw & ((1 << 255) - 1)
    if y >= _P:
        raise ValueError("the Ed25519 point is not canonically encoded")
    x = _recover_x(y)
    if (x & 1) != sign:
        x = _P - x
    point = (x, y, 1, (x * y) % _P)
    if not _on_curve(point):
        raise ValueError("the Ed25519 point is not on the curve")
    return point


def _on_curve(point: tuple[int, int, int, int]) -> bool:
    x, y, z, t = point
    return (
        (y * y - x * x - z * z - _D * t * t) % _P == 0
        and (t - x * y) % _P == 0
    )


def _expand_seed(seed: bytes) -> tuple[int, bytes]:
    if len(seed) != 32:
        raise ValueError("an Ed25519 private seed is exactly 32 bytes")
    digest = hashlib.sha512(seed).digest()
    scalar = int.from_bytes(digest[:32], "little")
    scalar &= (1 << 254) - 8
    scalar |= 1 << 254
    return scalar, digest[32:]


def public_key_from_seed(seed: bytes) -> bytes:
    """Derive the 32-byte Ed25519 public key for a 32-byte seed."""

    scalar, _ = _expand_seed(seed)
    return _encode_point(_scalar_mult(_BASE, scalar))


def sign_message(seed: bytes, message: bytes) -> bytes:
    """Return the 64-byte Ed25519 signature of message under seed."""

    scalar, prefix = _expand_seed(seed)
    public = _encode_point(_scalar_mult(_BASE, scalar))
    nonce = (
        int.from_bytes(hashlib.sha512(prefix + message).digest(), "little") % _L
    )
    encoded_r = _encode_point(_scalar_mult(_BASE, nonce))
    challenge = int.from_bytes(
        hashlib.sha512(encoded_r + public + message).digest(), "little"
    ) % _L
    s = (nonce + challenge * scalar) % _L
    return encoded_r + s.to_bytes(32, "little")


def verify_message(public: bytes, message: bytes, signature: bytes) -> bool:
    """True only for a valid Ed25519 signature; malformed input is False."""

    if len(public) != 32 or len(signature) != 64:
        return False
    try:
        public_point = _decode_point(public)
        r_point = _decode_point(signature[:32])
    except ValueError:
        return False
    s = int.from_bytes(signature[32:], "little")
    if s >= _L:
        return False
    challenge = int.from_bytes(
        hashlib.sha512(signature[:32] + public + message).digest(), "little"
    ) % _L
    left = _scalar_mult(_BASE, s)
    right = _point_add(r_point, _scalar_mult(public_point, challenge))
    return _encode_point(left) == _encode_point(right)


# ---------------------------------------------------------------------------
# Text encodings and the coordinator trust store.
# ---------------------------------------------------------------------------

SIGNING_ALGORITHM = "ed25519"
TRUST_STORE_SCHEMA = "aegis.coordinator-keys/1"
SEED_FILE_SCHEMA = "aegis.coordinator-seed/1"
SIGNING_DOMAIN = b"AEGIS-CLEANUP-PERMIT-V3\n"
MIN_SEED_BYTES = 32
MAX_KEY_FILE_BYTES = 64 * 1024


class SigningError(ValueError):
    """A key, signature, trust store or signed payload cannot be used."""


def encode_key(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def decode_key(text: Any) -> bytes:
    if not isinstance(text, str) or not text.strip():
        raise SigningError("a base64 key is required")
    try:
        raw = base64.b64decode(text.strip(), validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise SigningError(f"the key is not valid base64: {exc}") from exc
    if len(raw) != 32:
        raise SigningError("an Ed25519 key is exactly 32 bytes")
    return raw


def encode_signature(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def decode_signature(text: Any) -> bytes:
    if not isinstance(text, str) or not text.strip():
        raise SigningError("a base64 signature is required")
    try:
        raw = base64.b64decode(text.strip(), validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise SigningError(f"the signature is not valid base64: {exc}") from exc
    if len(raw) != 64:
        raise SigningError("an Ed25519 signature is exactly 64 bytes")
    return raw


def fingerprint(raw_public: bytes) -> str:
    """A stable human-comparable key fingerprint."""

    if len(raw_public) != 32:
        raise SigningError("an Ed25519 public key is exactly 32 bytes")
    return "sha256:" + hashlib.sha256(raw_public).hexdigest()


# ---------------------------------------------------------------------------
# Trust-anchor path security
#
# The coordinator trust store is the one trust anchor for a permit signature.
# A lane that can choose, create or write that store can mint its own
# coordinator. The location is therefore fixed by the guard, and this module
# refuses a store whose owner or ACL lets the lane control it. Windows checks
# the owner SID and every write-capable allow ACE in the DACL; POSIX checks the
# owner uid and the group/other write bits on the file and its parent.
#
# Checks are bounded to the fixed coordinator root (C:\ProgramData\Aegis on
# Windows, or the /etc/aegis and /var/lib/aegis trees on POSIX) and its
# descendants. C:\ and C:\ProgramData are deployment anchors owned by the OS
# with standard create rights that a coordinator cannot provision away; they
# are not required to be coordinator-owned. The root itself must be
# coordinator-owned with no lane write or delete grant. Only the root's
# immediate parent is inspected, and only for a delete-child grant that would
# let a lane remove or rename the root.
# ---------------------------------------------------------------------------

COORDINATOR_SIDS = frozenset({"S-1-5-32-544", "S-1-5-18"})  # Administrators, SYSTEM
_WIN_SE_FILE_OBJECT = 1
_WIN_OWNER_SECURITY_INFORMATION = 0x00000001
_WIN_DACL_SECURITY_INFORMATION = 0x00000004
_WIN_ACL_SIZE_INFORMATION = 2
_WIN_ACCESS_ALLOWED_ACE_TYPE = 0
_WIN_ACCESS_DENIED_ACE_TYPE = 1
_WIN_WRITE_MASK = (
    0x00000002  # FILE_WRITE_DATA / FILE_ADD_FILE
    | 0x00000004  # FILE_APPEND_DATA / FILE_ADD_SUBDIRECTORY
    | 0x00000010  # FILE_WRITE_EA
    | 0x00000040  # FILE_DELETE_CHILD
    | 0x00000100  # FILE_WRITE_ATTRIBUTES
    | 0x00010000  # DELETE
    | 0x00040000  # WRITE_DAC
    | 0x00080000  # WRITE_OWNER
    | 0x10000000  # GENERIC_ALL
    | 0x40000000  # GENERIC_WRITE
    | 0x02000000  # MAXIMUM_ALLOWED
)
# The anchor key is an HMAC secret, not a public trust store. A non-coordinator
# account that can read it can forge the ledger anchor.
_WIN_READ_MASK = (
    0x00000001  # FILE_READ_DATA / FILE_LIST_DIRECTORY
    | 0x00000008  # FILE_READ_EA
    | 0x00000080  # FILE_READ_ATTRIBUTES
    | 0x00020000  # READ_CONTROL
    | 0x80000000  # GENERIC_READ
    | 0x10000000  # GENERIC_ALL
)
_WIN_ACE_ALLOWED = 0
_WIN_ACE_DENIED = 1
_WIN_ACE_SYSTEM_AUDIT = 2
_WIN_ACE_SYSTEM_ALARM = 3
_WIN_INHERIT_ONLY_ACE = 0x08
_WIN_FILE_DELETE_CHILD = 0x00000040
_WIN_GENERIC_ALL = 0x10000000
_WIN_MAXIMUM_ALLOWED = 0x02000000
_WIN_CREATOR_OWNER = "S-1-3-0"
_WIN_OWNER_RIGHTS = "S-1-3-4"


def default_coordinator_root(path: "str | Path | None" = None) -> Path:
    """The fixed coordinator root whose descendants may be checked.

    Windows keeps every fixed coordinator path under C:\\ProgramData\\Aegis.
    POSIX keeps the trust store and anchors under /etc/aegis and the ledger
    under /var/lib/aegis, so the root is selected from the path being checked.
    The location is a constant, never an environment lookup or a command-line
    option.
    """

    if os.name == "nt":
        return Path(r"C:\ProgramData") / "Aegis"
    candidate = Path(path) if path is not None else Path("/etc/aegis")
    for root in (Path("/var/lib/aegis"), Path("/etc/aegis")):
        try:
            if candidate == root or candidate.is_relative_to(root):
                return root
        except (OSError, ValueError):
            continue
    return Path("/etc/aegis")


class _AclSizeInformation(ctypes.Structure):
    _fields_ = [
        ("AceCount", ctypes.c_ulong),
        ("AclBytesInUse", ctypes.c_ulong),
        ("AclBytesFree", ctypes.c_ulong),
    ]


class _AceHeader(ctypes.Structure):
    _fields_ = [
        ("AceType", ctypes.c_ubyte),
        ("AceFlags", ctypes.c_ubyte),
        ("AceSize", ctypes.c_ushort),
    ]


class _AccessAllowedAce(ctypes.Structure):
    _fields_ = [
        ("Header", _AceHeader),
        ("Mask", ctypes.c_ulong),
        ("SidStart", ctypes.c_ulong),
    ]


def _windows_sid_string(advapi32: Any, sid_pointer: Any) -> str:
    text_pointer = ctypes.c_wchar_p()
    if not advapi32.ConvertSidToStringSidW(
        ctypes.c_void_p(sid_pointer), ctypes.byref(text_pointer)
    ):
        raise OSError(ctypes.get_last_error(), "cannot render a Windows SID")
    try:
        return str(text_pointer.value or "")
    finally:
        # LocalFree is exposed by kernel32; the caller owns the security
        # descriptor, not this string.
        try:
            ctypes.windll.kernel32.LocalFree(text_pointer)
        except (AttributeError, OSError):
            pass


def coordinator_acl_errors(
    label: str,
    owner_sid: str,
    aces: "list[tuple] | None",
    *,
    require_private_read: bool = False,
    coordinator_sids: "frozenset[str] | None" = None,
) -> list[str]:
    """Evaluate a Windows owner SID and DACL against the coordinator policy.

    This is a pure function so the acceptance path can be tested without an
    elevated token: the audit host's filtered administrator cannot set a
    temporary file's owner to BUILTIN\\Administrators. A NULL DACL (None) is
    denied: it grants everyone full control and the owner check alone cannot
    recover that. Every allow ACE is inspected for write access (including
    FILE_DELETE_CHILD) and, when the object is a secret such as the anchor key,
    for read access. Deny ACEs are not grants and are ignored; an ACE type whose
    mask cannot be read safely fails closed.
    """

    owner_sids = (
        COORDINATOR_SIDS if coordinator_sids is None else frozenset(coordinator_sids)
    )
    # CREATOR OWNER and OWNER RIGHTS grant their rights to the object owner,
    # which the owner check above has already required to be the coordinator.
    trustees = owner_sids | frozenset({_WIN_CREATOR_OWNER, _WIN_OWNER_RIGHTS})
    errors: list[str] = []
    if owner_sid not in owner_sids:
        errors.append(
            f"the coordinator path {label!r} is owned by {owner_sid!r}, not the "
            "coordinator (Administrators or SYSTEM); denying"
        )
    if aces is None:
        errors.append(
            f"the coordinator path {label!r} has a NULL DACL, which grants every "
            "account full control; denying"
        )
        return errors
    for entry in aces:
        if len(entry) == 4:
            ace_type, ace_flags, mask, trustee = entry
        else:
            ace_type, mask, trustee = entry
            ace_flags = 0
        if ace_flags & _WIN_INHERIT_ONLY_ACE:
            # An inherit-only ACE applies to children, not to this object.
            continue
        if ace_type in (_WIN_ACE_SYSTEM_AUDIT, _WIN_ACE_SYSTEM_ALARM):
            # Audit and alarm ACEs describe logging, not access.
            continue
        if ace_type == _WIN_ACE_DENIED:
            continue
        if ace_type != _WIN_ACE_ALLOWED:
            errors.append(
                f"the coordinator path {label!r} has an ACL entry type {ace_type} "
                "that cannot be proven read-only; denying"
            )
            continue
        if mask & _WIN_WRITE_MASK and trustee not in trustees:
            errors.append(
                f"the coordinator path {label!r} grants write access to "
                f"{trustee!r}; a lane-writable coordinator path is refused"
            )
        if (
            require_private_read
            and mask & _WIN_READ_MASK
            and trustee not in trustees
        ):
            errors.append(
                f"the coordinator path {label!r} grants read access to "
                f"{trustee!r}; a lane-readable coordinator secret is refused"
            )
    return errors


def _windows_acl_entries(
    path: Path,
) -> "tuple[str, list[tuple[int, int, int, str]] | None, list[str]]":
    """Read one Windows owner SID and DACL entries.

    Returns a tuple of (owner_sid, aces, errors). Each ACE is
    (ace_type, ace_flags, mask, trustee_sid); aces is None for a NULL DACL. An
    unreadable security descriptor or ACE fails closed through errors. Audit and
    alarm ACEs are not access grants and are skipped; a type whose mask cannot
    be read safely still fails closed.
    """

    if os.name != "nt":
        return "", None, []
    import ctypes as _ctypes

    advapi32 = _ctypes.WinDLL("advapi32", use_last_error=True)
    kernel32 = _ctypes.WinDLL("kernel32", use_last_error=True)
    get_info = advapi32.GetNamedSecurityInfoW
    get_info.argtypes = [
        _ctypes.c_wchar_p,
        _ctypes.c_int,
        _ctypes.c_ulong,
        _ctypes.POINTER(_ctypes.c_void_p),
        _ctypes.POINTER(_ctypes.c_void_p),
        _ctypes.POINTER(_ctypes.c_void_p),
        _ctypes.POINTER(_ctypes.c_void_p),
        _ctypes.POINTER(_ctypes.c_void_p),
    ]
    get_info.restype = _ctypes.c_ulong
    owner = _ctypes.c_void_p()
    dacl = _ctypes.c_void_p()
    descriptor = _ctypes.c_void_p()
    result = get_info(
        str(path),
        _WIN_SE_FILE_OBJECT,
        _WIN_OWNER_SECURITY_INFORMATION | _WIN_DACL_SECURITY_INFORMATION,
        _ctypes.byref(owner),
        None,
        _ctypes.byref(dacl),
        None,
        _ctypes.byref(descriptor),
    )
    if result != 0:
        return "", None, [
            f"the coordinator path {str(path)!r} has no readable Windows "
            f"security descriptor (error {result}); denying"
        ]
    errors: list[str] = []
    owner_sid = ""
    aces: list[tuple[int, int, int, str]] | None = None
    try:
        owner_sid = _windows_sid_string(advapi32, owner.value)
        if dacl.value:
            aces = []
            size = _AclSizeInformation()
            if not advapi32.GetAclInformation(
                _ctypes.c_void_p(dacl.value),
                _ctypes.byref(size),
                _ctypes.sizeof(size),
                _WIN_ACL_SIZE_INFORMATION,
            ):
                errors.append(
                    f"the coordinator path {str(path)!r} has an unreadable ACL; denying"
                )
            for index in range(int(size.AceCount)):
                ace_pointer = _ctypes.c_void_p()
                if not advapi32.GetAce(
                    _ctypes.c_void_p(dacl.value), index, _ctypes.byref(ace_pointer)
                ):
                    errors.append(
                        f"the coordinator path {str(path)!r} has an unreadable ACL "
                        f"entry {index}; denying"
                    )
                    continue
                ace = _ctypes.cast(
                    ace_pointer, _ctypes.POINTER(_AccessAllowedAce)
                ).contents
                ace_type = int(ace.Header.AceType)
                if ace_type in (_WIN_ACE_SYSTEM_AUDIT, _WIN_ACE_SYSTEM_ALARM):
                    # Audit and alarm ACEs do not grant access; they are not a
                    # reason to refuse the coordinator path.
                    continue
                if ace_type not in (
                    _WIN_ACCESS_ALLOWED_ACE_TYPE,
                    _WIN_ACCESS_DENIED_ACE_TYPE,
                ):
                    # Object and callback ACEs place the mask behind extra
                    # fields. Fail closed rather than guess whether they grant
                    # a write or a read.
                    errors.append(
                        f"the coordinator path {str(path)!r} has an ACL entry "
                        f"type {ace_type} that cannot be proven "
                        "read-only; denying"
                    )
                    continue
                sid_pointer = _ctypes.addressof(ace) + _AccessAllowedAce.SidStart.offset
                trustee = _windows_sid_string(advapi32, sid_pointer)
                aces.append(
                    (
                        ace_type,
                        int(ace.Header.AceFlags),
                        int(ace.Mask),
                        trustee,
                    )
                )
    finally:
        if descriptor.value:
            kernel32.LocalFree(descriptor)
    return owner_sid, aces, errors


def _windows_path_security_errors(
    path: Path,
    *,
    require_private_read: bool = False,
    coordinator_sids: "frozenset[str] | None" = None,
) -> list[str]:
    """Owner SID and DACL checks for one Windows path."""

    if os.name != "nt":
        return []
    owner_sid, aces, errors = _windows_acl_entries(Path(path))
    if errors:
        return list(dict.fromkeys(errors))
    errors.extend(
        coordinator_acl_errors(
            str(path),
            owner_sid,
            aces,
            require_private_read=require_private_read,
            coordinator_sids=coordinator_sids,
        )
    )
    return list(dict.fromkeys(errors))


def windows_delete_child_ace_errors(
    label: str,
    aces: "list[tuple] | None",
    *,
    coordinator_sids: "frozenset[str] | None" = None,
) -> list[str]:
    """Evaluate one parent DACL for an effective FILE_DELETE_CHILD grant.

    This is a pure policy function so the NULL-DACL and inherit-only cases can
    be tested without a privileged token. aces is None for a NULL DACL, which
    grants everyone full control and therefore fails closed for this gate too.
    An inherit-only ACE applies to children, not to the parent's own delete
    right, so it is not a grant here. Audit and alarm ACEs are not access
    grants. Any other ACE type fails closed because its mask cannot be read
    safely.
    """

    if aces is None:
        return [
            f"the coordinator root's parent {label!r} has a NULL DACL, which "
            "grants every account full control; denying"
        ]
    owner_sids = (
        COORDINATOR_SIDS if coordinator_sids is None else frozenset(coordinator_sids)
    )
    trustees = owner_sids | frozenset({_WIN_CREATOR_OWNER, _WIN_OWNER_RIGHTS})
    errors: list[str] = []
    for entry in aces:
        if len(entry) == 4:
            ace_type, ace_flags, mask, trustee = entry
        else:
            ace_type, mask, trustee = entry
            ace_flags = 0
        if ace_flags & _WIN_INHERIT_ONLY_ACE:
            continue
        if ace_type in (_WIN_ACE_SYSTEM_AUDIT, _WIN_ACE_SYSTEM_ALARM):
            continue
        if ace_type == _WIN_ACE_DENIED:
            continue
        if ace_type != _WIN_ACE_ALLOWED:
            errors.append(
                f"the coordinator root's parent {label!r} has an ACL entry "
                f"type {ace_type} that cannot be proven delete-child-safe; denying"
            )
            continue
        # GENERIC_ALL grants every file right, including FILE_DELETE_CHILD;
        # a parent ACE carrying it must be treated as a delete-child grant.
        if (
            mask
            & (_WIN_FILE_DELETE_CHILD | _WIN_GENERIC_ALL | _WIN_MAXIMUM_ALLOWED)
            and trustee not in trustees
        ):
            errors.append(
                f"the coordinator root's parent {label!r} grants "
                f"delete-child access to {trustee!r}; a lane could remove or "
                "rename the coordinator root"
            )
    return list(dict.fromkeys(errors))


def _windows_delete_child_errors(
    path: Path, *, coordinator_sids: "frozenset[str] | None" = None
) -> list[str]:
    """Deny a lane grant of FILE_DELETE_CHILD on the coordinator root's parent."""

    if os.name != "nt":
        return []
    _, aces, errors = _windows_acl_entries(Path(path))
    if errors:
        return list(dict.fromkeys(errors))
    return windows_delete_child_ace_errors(
        str(path), aces, coordinator_sids=coordinator_sids
    )


def posix_mode_errors(
    label: str, uid: int, mode: int, *, require_private_read: bool = False
) -> list[str]:
    """Evaluate a POSIX owner uid and mode against the coordinator policy."""

    errors: list[str] = []
    if uid != 0:
        errors.append(
            f"the coordinator path {label!r} is owned by uid {uid}, not root "
            "(uid 0); denying"
        )
    if mode & 0o022:
        errors.append(
            f"the coordinator path {label!r} is group- or world-writable; denying"
        )
    if require_private_read and mode & 0o077:
        errors.append(
            f"the coordinator path {label!r} is readable by group or other; a "
            "lane-readable coordinator secret is refused"
        )
    return errors


def _posix_path_security_errors(
    path: Path, *, require_private_read: bool = False
) -> list[str]:
    if os.name == "nt":
        return []
    try:
        info = path.stat()
    except OSError as exc:
        return [f"cannot stat the coordinator path {str(path)!r}: {exc}"]
    return posix_mode_errors(
        str(path),
        int(info.st_uid),
        stat.S_IMODE(info.st_mode),
        require_private_read=require_private_read,
    )


def posix_delete_child_errors(label: str, mode: int) -> list[str]:
    """Evaluate a POSIX parent mode for group/world-writable delete authority."""

    if mode & 0o022:
        return [
            f"the coordinator root's parent {label!r} is group- or "
            "world-writable; a lane could remove or replace the coordinator root"
        ]
    return []


def _posix_delete_child_errors(path: Path) -> list[str]:
    """Deny a group/world-writable parent that can remove the coordinator root."""

    if os.name == "nt":
        return []
    try:
        info = path.stat()
    except OSError as exc:
        return [f"cannot stat the coordinator root's parent {str(path)!r}: {exc}"]
    return posix_delete_child_errors(
        str(path), stat.S_IMODE(info.st_mode)
    )


def _delete_child_errors(
    path: Path, *, coordinator_sids: "frozenset[str] | None" = None
) -> list[str]:
    if os.name == "nt":
        return _windows_delete_child_errors(path, coordinator_sids=coordinator_sids)
    return _posix_delete_child_errors(path)


def _path_security_errors(
    path: Path,
    *,
    require_private_read: bool = False,
    coordinator_sids: "frozenset[str] | None" = None,
) -> list[str]:
    if os.name == "nt":
        return _windows_path_security_errors(
            path,
            require_private_read=require_private_read,
            coordinator_sids=coordinator_sids,
        )
    return _posix_path_security_errors(
        path, require_private_read=require_private_read
    )


def secure_path_errors(
    path: "str | Path",
    *,
    coordinator_root: "str | Path | None" = None,
    require_private_read: bool = False,
    coordinator_sids: "frozenset[str] | None" = None,
) -> list[str]:
    """Deny a coordinator path a lane could own or rewrite.

    The check is bounded to the fixed coordinator root and its descendants: the
    root, each intermediate directory down to the leaf, and the root's
    immediate parent for a FILE_DELETE_CHILD grant. The OS-owned ancestors
    above that root (C:\\ and C:\\ProgramData on Windows) are deployment anchors:
    a coordinator cannot provision their standard create rights away, so they
    are not required to be coordinator-owned. A symlink, a NULL DACL, a
    lane write/delete ACE, and a non-coordinator read ACE on a secret all deny.
    require_private_read applies to the leaf only: a world-readable intermediate
    directory does not reject a 0600 secret.
    """

    source = Path(path)
    try:
        if source.is_symlink():
            return [f"the coordinator path {str(source)!r} is a symlink; denying"]
        if not source.exists():
            return [f"the coordinator path {str(source)!r} is absent; denying"]
        resolved = source.resolve(strict=True)
        same_file = os.path.samefile(source, resolved)
    except OSError as exc:
        return [f"the coordinator path {str(source)!r} cannot be resolved: {exc}"]
    if not same_file:
        return [
            f"the coordinator path {str(source)!r} resolves to {str(resolved)!r}; "
            "a redirected coordinator path is refused"
        ]
    root = (
        Path(coordinator_root)
        if coordinator_root is not None
        else default_coordinator_root(resolved)
    )
    try:
        if root.is_symlink():
            return [f"the coordinator root {str(root)!r} is a symlink; denying"]
        root_resolved = root.resolve(strict=True)
    except OSError as exc:
        return [f"the coordinator root {str(root)!r} cannot be resolved: {exc}"]
    if not root_resolved.is_dir():
        return [f"the coordinator root {str(root)!r} is not a directory"]
    try:
        relative = resolved.relative_to(root_resolved)
    except ValueError:
        return [
            f"the coordinator path {str(resolved)!r} is outside the fixed "
            f"coordinator root {str(root_resolved)!r}; the guard checks only "
            "that root and its descendants"
        ]
    chain = [root_resolved]
    for part in relative.parts:
        chain.append(chain[-1] / part)
    errors: list[str] = []
    for index, node in enumerate(chain):
        errors.extend(
            _path_security_errors(
                node,
                require_private_read=require_private_read
                and index == len(chain) - 1,
                coordinator_sids=coordinator_sids,
            )
        )
    parent = root_resolved.parent
    if parent != root_resolved:
        # A parent's create rights are not enough to remove the root; only a
        # delete-child grant lets a lane rename or delete it. This is the one
        # check above the root, and it deliberately does not require the OS
        # parent to be coordinator-owned.
        errors.extend(_delete_child_errors(parent, coordinator_sids=coordinator_sids))
    return list(dict.fromkeys(errors))


def private_key_from_hex(text: Any) -> bytes:
    if not isinstance(text, str) or not text.strip():
        raise SigningError("the coordinator seed is missing")
    try:
        seed = bytes.fromhex(text.strip())
    except ValueError as exc:
        raise SigningError(f"the coordinator seed is not hex: {exc}") from exc
    if len(seed) != 32:
        raise SigningError("the coordinator seed is exactly 32 bytes (64 hex characters)")
    return seed


def read_private_key(path: "str | Path") -> bytes:
    """Read a coordinator seed file and reject a group/world-readable file.

    The seed file is the coordinator-only secret. On POSIX, a file that another
    account can read is refused. Windows ACLs are not inspected here; the
    deployment step that provisions the file is documented as the boundary.
    """

    source = Path(path)
    try:
        raw = source.read_bytes()
    except OSError as exc:
        raise SigningError(f"cannot read the coordinator seed file {source}: {exc}") from exc
    if len(raw) > MAX_KEY_FILE_BYTES:
        raise SigningError("the coordinator seed file is too large")
    if os.name != "nt":
        try:
            mode = stat.S_IMODE(source.stat().st_mode)
        except OSError as exc:
            raise SigningError(f"cannot stat the coordinator seed file {source}: {exc}") from exc
        if mode & 0o077:
            raise SigningError(
                "the coordinator seed file is readable by group or other; "
                "chmod 600 it before use"
            )
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        payload = None
    if isinstance(payload, Mapping):
        if payload.get("schema") not in (None, SEED_FILE_SCHEMA):
            raise SigningError(f"unsupported coordinator seed schema {payload.get('schema')!r}")
        return private_key_from_hex(payload.get("seed_hex"))
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise SigningError(f"the coordinator seed file is not UTF-8 or JSON: {exc}") from exc
    return private_key_from_hex(text)


def read_trust_store(path: "str | Path") -> dict[str, bytes]:
    """Read the active coordinator public keys, keyed by fingerprint.

    The store must be an explicit file outside every checkout. A permit carries
    its public key and fingerprint, but a key is trusted only when this store
    lists the same fingerprint with role 'coordinator' and status 'active'.
    A malformed or empty store is an error, never an empty trust set that could
    silently accept nothing (or, worse, everything).
    """

    source = Path(path)
    try:
        raw = source.read_bytes()
    except OSError as exc:
        raise SigningError(f"cannot read the coordinator key store {source}: {exc}") from exc
    if len(raw) > MAX_KEY_FILE_BYTES:
        raise SigningError("the coordinator key store is too large")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SigningError(f"the coordinator key store is not valid JSON: {exc}") from exc
    if not isinstance(payload, Mapping):
        raise SigningError("the coordinator key store must be a JSON object")
    if payload.get("schema") != TRUST_STORE_SCHEMA:
        raise SigningError(
            f"the coordinator key store schema must be {TRUST_STORE_SCHEMA!r}"
        )
    entries = payload.get("keys")
    if not isinstance(entries, list) or not entries:
        raise SigningError("the coordinator key store must list at least one key")
    trusted: dict[str, bytes] = {}
    for index, entry in enumerate(entries, 1):
        if not isinstance(entry, Mapping):
            raise SigningError(f"coordinator key entry {index} is not an object")
        if entry.get("role") != "coordinator":
            raise SigningError(
                f"coordinator key entry {index} must declare role 'coordinator'"
            )
        if entry.get("status") != "active":
            raise SigningError(
                f"coordinator key entry {index} must declare status 'active'"
            )
        problem = entry.get("problem")
        if problem:
            raise SigningError(
                f"coordinator key entry {index} is marked with a problem: {problem}"
            )
        public = decode_key(entry.get("public_key"))
        declared = entry.get("fingerprint")
        actual = fingerprint(public)
        if not isinstance(declared, str) or declared.strip().casefold() != actual:
            raise SigningError(
                f"coordinator key entry {index} fingerprint does not match its public key"
            )
        if actual in trusted:
            raise SigningError(
                f"coordinator key entry {index} duplicates fingerprint {actual}"
            )
        trusted[actual] = public
    return trusted


def canonical_signing_payload(fields: Mapping[str, Any]) -> bytes:
    """Serialize the exact operation into a signed, unambiguous byte string.

    The four-field binding block binds a GitHub comment to an operation. This
    payload binds the coordinator's signature to the same operation, including
    the ordered resource list, volume consent, scope, expiry and one-use nonce.
    Sorted JSON keys and compact separators make the bytes deterministic; the
    domain prefix prevents cross-protocol reuse.
    """

    if not isinstance(fields, Mapping):
        raise SigningError("the signed fields must be a mapping")
    try:
        encoded = json.dumps(
            dict(fields), sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise SigningError(f"the signed fields cannot be serialized: {exc}") from exc
    return SIGNING_DOMAIN + encoded


def write_private_key(path: "str | Path", seed: bytes) -> None:
    if len(seed) != 32:
        raise SigningError("an Ed25519 private seed is exactly 32 bytes")
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(
        {"schema": SEED_FILE_SCHEMA, "seed_hex": seed.hex()},
        indent=2,
        sort_keys=True,
    ) + "\n"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    try:
        descriptor = os.open(str(destination), flags, 0o600)
    except FileExistsError:
        raise SigningError(
            f"the coordinator seed file {destination} already exists; refusing to overwrite it"
        ) from None
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(payload)
    except OSError as exc:
        raise SigningError(f"cannot write the coordinator seed file {destination}: {exc}") from exc


def write_trust_store(path: "str | Path", public: bytes, label: str = "coordinator") -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": TRUST_STORE_SCHEMA,
        "keys": [
            {
                "fingerprint": fingerprint(public),
                "public_key": encode_key(public),
                "role": "coordinator",
                "status": "active",
                "label": str(label),
            }
        ],
    }
    try:
        destination.write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )
    except OSError as exc:
        raise SigningError(f"cannot write the coordinator key store {destination}: {exc}") from exc


def generate_keypair() -> tuple[bytes, bytes]:
    """Return (seed, public_key) from the operating system's CSPRNG."""

    seed = os.urandom(32)
    return seed, public_key_from_seed(seed)


def main(argv: "list[str] | None" = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cleanup_signing.py",
        description=(
            "Create or inspect the coordinator-only Ed25519 key used to sign "
            "AEGIS cleanup permits. Standard library only."
        ),
    )
    sub = parser.add_subparsers(dest="action", required=True)
    generate = sub.add_parser("generate", help="create a new seed file and trust store")
    generate.add_argument("--seed-file", required=True, help="write the private seed here (0600)")
    generate.add_argument("--trust-store", required=True, help="write the public trust store here")
    generate.add_argument("--label", default="coordinator")
    inspect = sub.add_parser("fingerprint", help="print a key's fingerprint")
    inspect.add_argument("--seed-file", required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == "generate":
            seed, public = generate_keypair()
            write_private_key(args.seed_file, seed)
            write_trust_store(args.trust_store, public, args.label)
            print(
                json.dumps(
                    {
                        "fingerprint": fingerprint(public),
                        "public_key": encode_key(public),
                        "seed_file": str(args.seed_file),
                        "trust_store": str(args.trust_store),
                    },
                    sort_keys=True,
                )
            )
            return 0
        if args.action == "fingerprint":
            print(fingerprint(public_key_from_seed(read_private_key(args.seed_file))))
            return 0
    except SigningError as exc:
        print(f"cleanup_signing: {exc}", file=sys.stderr)
        return 1
    parser.error("unknown action")
    return 1


if __name__ == "__main__":
    sys.exit(main())
