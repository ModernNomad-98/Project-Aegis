"""Windows ACL support for the cleanup guard's path-security fixtures.

The hosted Windows runner runs elevated, so a new directory's default owner is
BUILTIN\\Administrators instead of the account running the test. The guard
correctly refuses a lane-owned root, so a test that needs that denial must
first construct one. Temporarily setting the process token's default owner
(TokenOwner) to the token user (TokenUser) makes the fixture root owned by the
lane without SeRestorePrivilege and changes no system setting; a normal
(non-elevated) account already has those two SIDs equal, so the call is a
no-op there. The parent is then locked down so its delete-child gate passes and
the root's owner/DACL denial is the behavior under test.
"""

from __future__ import annotations

import contextlib
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Iterator


if os.name == "nt":
    import ctypes
    from ctypes import wintypes

    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)

    _TOKEN_QUERY = 0x0008
    _TOKEN_ADJUST_DEFAULT = 0x0080
    _TOKEN_USER = 1
    _TOKEN_OWNER = 4
    _SE_FILE_OBJECT = 1
    _OWNER_SECURITY_INFORMATION = 0x00000001

    _kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    _kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    _kernel32.CloseHandle.restype = wintypes.BOOL
    _kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    _kernel32.LocalFree.restype = ctypes.c_void_p
    _advapi32.OpenProcessToken.argtypes = [
        wintypes.HANDLE,
        wintypes.DWORD,
        ctypes.POINTER(wintypes.HANDLE),
    ]
    _advapi32.OpenProcessToken.restype = wintypes.BOOL
    _advapi32.GetTokenInformation.argtypes = [
        wintypes.HANDLE,
        ctypes.c_int,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD),
    ]
    _advapi32.GetTokenInformation.restype = wintypes.BOOL
    _advapi32.SetTokenInformation.argtypes = [
        wintypes.HANDLE,
        ctypes.c_int,
        ctypes.c_void_p,
        wintypes.DWORD,
    ]
    _advapi32.SetTokenInformation.restype = wintypes.BOOL
    _advapi32.ConvertSidToStringSidW.argtypes = [
        ctypes.c_void_p,
        ctypes.POINTER(ctypes.c_wchar_p),
    ]
    _advapi32.ConvertSidToStringSidW.restype = wintypes.BOOL
    _advapi32.GetNamedSecurityInfoW.argtypes = [
        wintypes.LPCWSTR,
        ctypes.c_int,
        wintypes.DWORD,
        ctypes.POINTER(ctypes.c_void_p),
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.POINTER(ctypes.c_void_p),
    ]
    _advapi32.GetNamedSecurityInfoW.restype = wintypes.DWORD

    def _open_token(access: int) -> wintypes.HANDLE:
        token = wintypes.HANDLE()
        if not _advapi32.OpenProcessToken(
            _kernel32.GetCurrentProcess(), access, ctypes.byref(token)
        ):
            raise OSError(ctypes.get_last_error(), "OpenProcessToken failed")
        return token

    def _token_information(
        token: wintypes.HANDLE, info_class: int
    ) -> ctypes.Array:
        needed = wintypes.DWORD()
        _advapi32.GetTokenInformation(
            token, info_class, None, 0, ctypes.byref(needed)
        )
        buffer = ctypes.create_string_buffer(needed.value)
        if not _advapi32.GetTokenInformation(
            token, info_class, buffer, needed, ctypes.byref(needed)
        ):
            raise OSError(ctypes.get_last_error(), "GetTokenInformation failed")
        return buffer

    def _sid_text(sid_pointer: "int | ctypes.c_void_p") -> str:
        text = ctypes.c_wchar_p()
        if not _advapi32.ConvertSidToStringSidW(
            sid_pointer, ctypes.byref(text)
        ):
            raise OSError(
                ctypes.get_last_error(), "ConvertSidToStringSidW failed"
            )
        try:
            return str(text.value)
        finally:
            _kernel32.LocalFree(text)

    def _first_pointer(buffer: ctypes.Array) -> int:
        return ctypes.cast(buffer, ctypes.POINTER(ctypes.c_void_p))[0]

    def token_user_sid() -> str:
        """Return the process token's user SID (TokenUser)."""

        token = _open_token(_TOKEN_QUERY)
        try:
            return _sid_text(_first_pointer(_token_information(token, _TOKEN_USER)))
        finally:
            _kernel32.CloseHandle(token)

    def path_owner_sid(path: "str | Path") -> str:
        """Return the owner SID recorded on an existing file or directory."""

        owner = ctypes.c_void_p()
        descriptor = ctypes.c_void_p()
        result = _advapi32.GetNamedSecurityInfoW(
            os.fspath(path),
            _SE_FILE_OBJECT,
            _OWNER_SECURITY_INFORMATION,
            ctypes.byref(owner),
            None,
            None,
            None,
            ctypes.byref(descriptor),
        )
        if result != 0:
            raise OSError(result, "GetNamedSecurityInfoW failed")
        try:
            return _sid_text(owner)
        finally:
            _kernel32.LocalFree(descriptor)

    def _set_default_owner(owner_record: ctypes.Array) -> None:
        token = _open_token(_TOKEN_QUERY | _TOKEN_ADJUST_DEFAULT)
        try:
            if not _advapi32.SetTokenInformation(
                token, _TOKEN_OWNER, owner_record, ctypes.sizeof(owner_record)
            ):
                raise OSError(
                    ctypes.get_last_error(),
                    "SetTokenInformation(TokenOwner) failed",
                )
        finally:
            _kernel32.CloseHandle(token)

    @contextlib.contextmanager
    def lane_default_owner() -> Iterator[None]:
        """Create fixture paths owned by the test account, then restore."""

        token = _open_token(_TOKEN_QUERY)
        try:
            saved_owner = _token_information(token, _TOKEN_OWNER)
            user = _token_information(token, _TOKEN_USER)
        finally:
            _kernel32.CloseHandle(token)
        owner_record = (ctypes.c_void_p * 1)(_first_pointer(user))
        _set_default_owner(owner_record)
        try:
            probe = Path(tempfile.mkdtemp(prefix="aegis-cleanup-owner-probe-"))
            try:
                actual = path_owner_sid(probe)
            finally:
                probe.rmdir()
            expected = _sid_text(_first_pointer(user))
            if actual != expected:
                raise AssertionError(
                    "the Windows fixture default owner did not take effect: "
                    f"the probe directory is owned by {actual!r}, expected "
                    f"{expected!r}"
                )
            yield
        finally:
            _set_default_owner(saved_owner)

else:

    @contextlib.contextmanager
    def lane_default_owner() -> Iterator[None]:
        """POSIX creates fixtures as the test account already."""

        yield


def lane_sid() -> str:
    """The SID of the account running the tests, or an empty string."""

    if os.name != "nt":
        return ""
    return token_user_sid()


def protect_parent(parent: "str | Path") -> None:
    """Make a fixture root's immediate parent pass the delete-child gate.

    The inherited runner-temp parent grants FILE_DELETE_CHILD to the lane, so a
    fixture under it would be denied by the parent gate before the root's
    owner/DACL denial is reached. Replace the parent's DACL with coordinator
    full control and a lane Modify grant. Modify carries no FILE_DELETE_CHILD;
    the explicit deny documents the intent and keeps any later inheritance from
    adding it. The lane keeps enough access to let TemporaryDirectory clean up.
    """

    if os.name != "nt":
        return
    sid = lane_sid()
    result = subprocess.run(
        [
            "icacls",
            str(parent),
            "/inheritance:r",
            "/grant:r",
            f"*{sid}:(OI)(CI)M",
            "*S-1-5-18:(OI)(CI)F",
            "*S-1-5-32-544:(OI)(CI)F",
            "/deny",
            f"*{sid}:(DC)",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise AssertionError(
            "the Windows fixture could not protect the root's parent: "
            + (result.stderr.strip() or result.stdout.strip())
        )
