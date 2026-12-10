#!/usr/bin/env python3
"""Interruption executor: suspended start, job-object containment, kill in band.

WHY THIS EXISTS
    docs/consumer-starter-package.md section 7.1 publishes three interruption
    behaviours (resume after a kill during the P6 copy, exit 31 on a divergent
    partial, atomic P9 record write) but nothing executes them. A wall-clock
    sleep-then-kill cannot say which row a 57-file copy had reached. This module
    gives a test the one thing that makes the claim falsifiable: a verified band
    - the child is started suspended, assigned to a job object before it executes
    a single instruction, resumed, then suspended and terminated only when the
    caller's band predicate holds.

CONTAINMENT (APR-140 route; gate-guard red by design)
    CreateJobObjectW + JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE, then
    Popen(creationflags=CREATE_SUSPENDED), AssignProcessToJobObject, an
    IsProcessInJob membership proof, and NtResumeProcess(process handle) - the
    process handle Popen exposes, not a thread handle it does not. A failed
    assignment terminates the suspended child before raising (a suspended
    process left outside the job would never run and never die).
    Termination is TerminateJobObject, not proc.kill(), so the published
    harness's own children (the P2 gate pwsh, git, sh) die with it. The
    known-process tree is read back with JobObjectBasicProcessIdList; a
    non-empty list after termination is an error, not a note.

    Optional JobObjectCpuRateControlInformation (ENABLE | HARD_CAP) throttles the
    killed run so the copy window is wide enough for the caller's millisecond
    poller; the rerun must always run unthrottled.

NO SYNTHESIS
    This module never creates or deletes a target row. It observes the harness's
    own writes and kills the harness; the band predicate is the caller's.

This module is Windows PowerShell 7 machinery; importing it on another platform
is fine, using it raises RuntimeError. It has no unittest code.
"""
from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import time
from pathlib import Path

IS_WINDOWS = sys.platform == "win32"
CREATE_SUSPENDED = 0x00000004
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
JOB_OBJECT_BASIC_PROCESS_ID_LIST = 3
JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9
JOB_OBJECT_CPU_RATE_CONTROL_INFORMATION = 15
JOB_OBJECT_CPU_RATE_CONTROL_ENABLE = 0x1
JOB_OBJECT_CPU_RATE_CONTROL_HARD_CAP = 0x4

if IS_WINDOWS:
    from ctypes import wintypes

    class _IO_COUNTERS(ctypes.Structure):
        _fields_ = [
            ("ReadOperationCount", ctypes.c_ulonglong),
            ("WriteOperationCount", ctypes.c_ulonglong),
            ("OtherOperationCount", ctypes.c_ulonglong),
            ("ReadTransferCount", ctypes.c_ulonglong),
            ("WriteTransferCount", ctypes.c_ulonglong),
            ("OtherTransferCount", ctypes.c_ulonglong),
        ]

    class _JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", ctypes.c_longlong),
            ("PerJobUserTimeLimit", ctypes.c_longlong),
            ("LimitFlags", wintypes.DWORD),
            ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t),
            ("ActiveProcessLimit", wintypes.DWORD),
            ("Affinity", ctypes.c_size_t),
            ("PriorityClass", wintypes.DWORD),
            ("SchedulingClass", wintypes.DWORD),
        ]

    class _JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("BasicLimitInformation", _JOBOBJECT_BASIC_LIMIT_INFORMATION),
            ("IoInfo", _IO_COUNTERS),
            ("ProcessMemoryLimit", ctypes.c_size_t),
            ("JobMemoryLimit", ctypes.c_size_t),
            ("PeakProcessMemoryUsed", ctypes.c_size_t),
            ("PeakJobMemoryUsed", ctypes.c_size_t),
        ]

    class _JOBOBJECT_CPU_RATE_CONTROL_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("ControlFlags", wintypes.DWORD),
            ("CpuRate", wintypes.DWORD),
        ]

    class _JOBOBJECT_BASIC_PROCESS_ID_LIST(ctypes.Structure):
        _fields_ = [
            ("NumberOfAssignedProcesses", wintypes.DWORD),
            ("NumberOfProcessIdsInList", wintypes.DWORD),
            ("ProcessIdList", ctypes.c_size_t * 1),
        ]

    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _ntdll = ctypes.WinDLL("ntdll", use_last_error=True)

    _kernel32.CreateJobObjectW.restype = wintypes.HANDLE
    _kernel32.CreateJobObjectW.argtypes = [wintypes.LPVOID, wintypes.LPCWSTR]
    _kernel32.SetInformationJobObject.restype = wintypes.BOOL
    _kernel32.SetInformationJobObject.argtypes = [
        wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD]
    _kernel32.AssignProcessToJobObject.restype = wintypes.BOOL
    _kernel32.AssignProcessToJobObject.argtypes = [
        wintypes.HANDLE, wintypes.HANDLE]
    _kernel32.IsProcessInJob.restype = wintypes.BOOL
    _kernel32.IsProcessInJob.argtypes = [
        wintypes.HANDLE, wintypes.HANDLE, ctypes.POINTER(wintypes.BOOL)]
    _kernel32.TerminateJobObject.restype = wintypes.BOOL
    _kernel32.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    _kernel32.QueryInformationJobObject.restype = wintypes.BOOL
    _kernel32.QueryInformationJobObject.argtypes = [
        wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD)]
    _kernel32.CloseHandle.restype = wintypes.BOOL
    _kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    _ntdll.NtSuspendProcess.restype = wintypes.LONG
    _ntdll.NtSuspendProcess.argtypes = [wintypes.HANDLE]
    _ntdll.NtResumeProcess.restype = wintypes.LONG
    _ntdll.NtResumeProcess.argtypes = [wintypes.HANDLE]


def _require_windows() -> None:
    if not IS_WINDOWS:
        raise RuntimeError(
            "the interruption executor is Windows PowerShell 7 machinery only")


def sha256_file(path: Path) -> str:
    """SHA-256 of a file's bytes, the same measure the harness uses."""
    import hashlib
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def wait_until(predicate, timeout: float, interval: float = 0.001):
    """Poll predicate() until it returns a truthy value or the timeout expires.

    Returns (value, timed_out). The poller is deliberately short-interval: the
    callers watch a copy loop whose gap between two Copy-Item calls is small.
    """
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value, False
        time.sleep(interval)
    return predicate(), True


class InterruptionExecutor:
    """Own one suspended-started, job-contained child and kill it in band.

    Usage:
        with InterruptionExecutor(cpu_percent=5) as ex:
            proc = ex.spawn(argv, cwd=..., env=...)
            ... poll, ex.suspend(), inspect, ex.resume() ...
            ex.terminate()

    close() is always safe and is the kill-on-close backstop: the job is closed
    last, so a child that somehow survived an earlier step still dies.
    """

    def __init__(self, cpu_percent: int | None = None):
        _require_windows()
        if cpu_percent is not None and not 1 <= cpu_percent <= 100:
            raise ValueError("cpu_percent must be 1-100 or None")
        self._job = _kernel32.CreateJobObjectW(None, None)
        if not self._job:
            raise OSError(ctypes.get_last_error(), "CreateJobObjectW failed")
        self._proc: subprocess.Popen | None = None
        self._closed = False
        self._configure(cpu_percent)

    def _configure(self, cpu_percent: int | None) -> None:
        info = _JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
        info.BasicLimitInformation.LimitFlags = (
            JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE)
        if not _kernel32.SetInformationJobObject(
                self._job, JOB_OBJECT_EXTENDED_LIMIT_INFORMATION,
                ctypes.byref(info), ctypes.sizeof(info)):
            raise OSError(ctypes.get_last_error(),
                          "SetInformationJobObject(extended) failed")
        if cpu_percent is not None:
            rate = _JOBOBJECT_CPU_RATE_CONTROL_INFORMATION()
            rate.ControlFlags = (JOB_OBJECT_CPU_RATE_CONTROL_ENABLE
                                 | JOB_OBJECT_CPU_RATE_CONTROL_HARD_CAP)
            rate.CpuRate = int(cpu_percent) * 100
            if not _kernel32.SetInformationJobObject(
                    self._job, JOB_OBJECT_CPU_RATE_CONTROL_INFORMATION,
                    ctypes.byref(rate), ctypes.sizeof(rate)):
                raise OSError(ctypes.get_last_error(),
                              "SetInformationJobObject(cpu rate) failed")

    def _handle(self) -> int:
        if self._proc is None:
            raise RuntimeError("no child has been spawned")
        return int(self._proc._handle)  # type: ignore[attr-defined]

    def spawn(self, argv, cwd, env) -> subprocess.Popen:
        """Start argv suspended, assign it to the job, prove membership, resume."""
        if self._proc is not None:
            raise RuntimeError("this executor already owns a child")
        proc = subprocess.Popen(
            list(argv), cwd=str(cwd), env=env,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", errors="replace",
            creationflags=CREATE_SUSPENDED,
        )
        self._proc = proc
        handle = int(proc._handle)  # type: ignore[attr-defined]
        if not _kernel32.AssignProcessToJobObject(self._job, handle):
            # The child is suspended and outside the job: it would never run and
            # never die. Terminate it before reporting the failure (P3-3).
            proc.kill()
            proc.wait(timeout=10)
            raise OSError(ctypes.get_last_error(),
                          "AssignProcessToJobObject failed; the suspended child "
                          "was terminated")
        in_job = wintypes.BOOL()
        if not _kernel32.IsProcessInJob(handle, self._job, ctypes.byref(in_job)):
            raise OSError(ctypes.get_last_error(), "IsProcessInJob failed")
        if not in_job.value:
            proc.kill()
            proc.wait(timeout=10)
            raise RuntimeError("the child is not in the job after assignment")
        if _ntdll.NtResumeProcess(handle) != 0:
            raise OSError(ctypes.get_last_error(), "NtResumeProcess failed")
        return proc

    def suspend(self) -> None:
        if _ntdll.NtSuspendProcess(self._handle()) != 0:
            raise OSError(ctypes.get_last_error(), "NtSuspendProcess failed")

    def resume(self) -> None:
        if _ntdll.NtResumeProcess(self._handle()) != 0:
            raise OSError(ctypes.get_last_error(), "NtResumeProcess failed")

    def poll(self):
        return None if self._proc is None else self._proc.poll()

    def wait(self, timeout: float = 30):
        return self._proc.wait(timeout=timeout) if self._proc else None

    def read_output(self) -> tuple[str, str]:
        """Drain the child's pipes (only valid after it has been terminated)."""
        if self._proc is None:
            return "", ""
        out, err = self._proc.communicate(timeout=30)
        return out or "", err or ""

    def pids(self) -> list[int]:
        """The job's known-process tree via JobObjectBasicProcessIdList."""
        size = (ctypes.sizeof(_JOBOBJECT_BASIC_PROCESS_ID_LIST)
                + 63 * ctypes.sizeof(ctypes.c_size_t))
        buffer = (ctypes.c_char * size)()
        returned = wintypes.DWORD()
        if not _kernel32.QueryInformationJobObject(
                self._job, JOB_OBJECT_BASIC_PROCESS_ID_LIST,
                buffer, size, ctypes.byref(returned)):
            raise OSError(ctypes.get_last_error(),
                          "QueryInformationJobObject(process id list) failed")
        listing = ctypes.cast(
            buffer, ctypes.POINTER(_JOBOBJECT_BASIC_PROCESS_ID_LIST)).contents
        return [int(listing.ProcessIdList[i])
                for i in range(listing.NumberOfProcessIdsInList)]

    def owner_pid(self) -> int:
        if self._proc is None:
            raise RuntimeError("no child has been spawned")
        return self._proc.pid

    def terminate(self) -> None:
        """Kill the whole job, wait, and prove the known-process list is empty."""
        if self._proc is None or self._closed:
            return
        if self._proc.poll() is None:
            if not _kernel32.TerminateJobObject(self._job, 1):
                raise OSError(ctypes.get_last_error(), "TerminateJobObject failed")
        try:
            self._proc.wait(timeout=30)
        except subprocess.TimeoutExpired:  # pragma: no cover - hard failure
            self._proc.kill()
            self._proc.wait(timeout=10)
        remaining = self.pids()
        if remaining:
            raise RuntimeError(
                "the job still lists processes after TerminateJobObject: "
                + repr(remaining))

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            if self._proc is not None:
                self.terminate()
        finally:
            _kernel32.CloseHandle(self._job)

    def __enter__(self) -> "InterruptionExecutor":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()


def run_plain(argv, cwd, env, timeout: float = 600):
    """Run an unthrottled child to completion (the rerun the tests assert on)."""
    return subprocess.run(
        list(argv), cwd=str(cwd), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout)
