"""Isolated RFC 8032 and trust-store tests for cleanup_signing.

The coordinator key used by the permit tests is disposable; this suite checks
the signing primitive itself against the published RFC 8032 test vectors and
then checks the trust-store rules that make a permit's self-declared public key
insufficient.
"""

import hashlib
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

import windows_acl_support

MODULE = Path(__file__).resolve().parents[1] / "cleanup_signing.py"
_spec = importlib.util.spec_from_file_location("cleanup_signing_tested", MODULE)
signing = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = signing
_spec.loader.exec_module(signing)

# RFC 8032 section 7.1, test vectors 1-3 and the SHA(abc) vector.
VECTORS = (
    (
        "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
        "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
        "",
        "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
        "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b",
    ),
    (
        "4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb",
        "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c",
        "72",
        "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da"
        "085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00",
    ),
    (
        "c5aa8df43f9f837bedb7442f31dcb7b166d38535076f094b85ce3a2e0b4458f7",
        "fc51cd8e6218a1a38da47ed00230f0580816ed13ba3303ac5deb911548908025",
        "af82",
        "6291d657deec24024827e69c3abe01a30ce548a284743a445e3680d7db5ac3ac"
        "18ff9b538d16f290ae67f760984dc6594a7c15e9716ed28dc027beceea1ec40a",
    ),
    (
        "833fe62409237b9d62ec77587520911e9a759cec1d19755b7da901b96dca3d42",
        "ec172b93ad5e563bf4932c70e1245034c35467ef2efd4d64ebf819683467e2bf",
        "ddaf35a193617abacc417349ae20413112e6fa4e89a97ea20a9eeee64b55d39a"
        "2192992a274fc1a836ba3c23a3feebbd454d4423643ce80e2a9ac94fa54ca49f",
        "dc2a4459e7369633a52b1bf277839a00201009a3efbf3ecb69bea2186c26b589"
        "09351fc9ac90b3ecfdfbc7c66431e0303dca179c138ac17ad9bef1177331a704",
    ),
)


class Rfc8032Cases(unittest.TestCase):
    def test_public_key_and_signature_vectors(self):
        for number, (seed_hex, public_hex, message_hex, signature_hex) in enumerate(
            VECTORS, 1
        ):
            with self.subTest(vector=number):
                seed = bytes.fromhex(seed_hex)
                message = bytes.fromhex(message_hex)
                self.assertEqual(
                    signing.public_key_from_seed(seed), bytes.fromhex(public_hex)
                )
                signature = signing.sign_message(seed, message)
                self.assertEqual(signature, bytes.fromhex(signature_hex))
                self.assertTrue(
                    signing.verify_message(
                        bytes.fromhex(public_hex), message, signature
                    )
                )

    def test_tampered_message_or_signature_fails(self):
        seed = bytes.fromhex(VECTORS[1][0])
        public = bytes.fromhex(VECTORS[1][1])
        message = bytes.fromhex(VECTORS[1][2])
        signature = bytes.fromhex(VECTORS[1][3])
        self.assertFalse(signing.verify_message(public, message + b"x", signature))
        flipped = signature[:-1] + bytes([signature[-1] ^ 1])
        self.assertFalse(signing.verify_message(public, message, flipped))
        self.assertFalse(
            signing.verify_message(public[:-1] + b"\x00", message, signature)
        )

    def test_malformed_signatures_fail_closed(self):
        public = bytes.fromhex(VECTORS[1][1])
        message = bytes.fromhex(VECTORS[1][2])
        self.assertFalse(signing.verify_message(public, message, b""))
        self.assertFalse(signing.verify_message(public, message, b"\x00" * 63))
        self.assertFalse(signing.verify_message(b"", message, b"\x00" * 64))
        self.assertFalse(
            signing.verify_message(public, message, b"\x00" * 64)
        )

    def test_generated_keypair_round_trips(self):
        seed, public = signing.generate_keypair()
        self.assertEqual(len(seed), 32)
        self.assertEqual(len(public), 32)
        self.assertEqual(signing.public_key_from_seed(seed), public)
        message = b"aegis cleanup permit"
        signature = signing.sign_message(seed, message)
        self.assertTrue(signing.verify_message(public, message, signature))


class EncodingAndPayloadCases(unittest.TestCase):
    def test_key_and_signature_text_round_trip(self):
        seed, public = signing.generate_keypair()
        self.assertEqual(signing.decode_key(signing.encode_key(public)), public)
        signature = signing.sign_message(seed, b"payload")
        self.assertEqual(
            signing.decode_signature(signing.encode_signature(signature)), signature
        )
        with self.assertRaises(signing.SigningError):
            signing.decode_key("not base64!")
        with self.assertRaises(signing.SigningError):
            signing.decode_signature(signing.encode_key(public))

    def test_fingerprint_is_sha256_of_the_public_key(self):
        _, public = signing.generate_keypair()
        self.assertEqual(
            signing.fingerprint(public),
            "sha256:" + hashlib.sha256(public).hexdigest(),
        )

    def test_canonical_payload_is_deterministic_and_order_sensitive(self):
        fields = {
            "permit_id": "CP-1",
            "resources": ["a", "b"],
            "scope": {"lane": "x", "checkout": "C:\\c"},
        }
        first = signing.canonical_signing_payload(fields)
        second = signing.canonical_signing_payload(dict(reversed(list(fields.items()))))
        self.assertEqual(first, second)
        self.assertTrue(first.startswith(signing.SIGNING_DOMAIN))
        reordered = dict(fields, resources=["b", "a"])
        changed = signing.canonical_signing_payload(reordered)
        self.assertNotEqual(first, changed)
        with self.assertRaises(signing.SigningError):
            signing.canonical_signing_payload({"bad": object()})


class TrustStoreCases(unittest.TestCase):
    def write_store(self, directory, entries):
        path = Path(directory) / "coordinator-keys.json"
        path.write_text(
            json.dumps({"schema": signing.TRUST_STORE_SCHEMA, "keys": entries}),
            encoding="utf-8",
        )
        return path

    def entry(self, public, **overrides):
        data = {
            "fingerprint": signing.fingerprint(public),
            "public_key": signing.encode_key(public),
            "role": "coordinator",
            "status": "active",
        }
        data.update(overrides)
        return data

    def test_valid_store_lists_the_key(self):
        _, public = signing.generate_keypair()
        with tempfile.TemporaryDirectory() as tmp:
            path = self.write_store(tmp, [self.entry(public)])
            trusted = signing.read_trust_store(path)
        self.assertEqual(trusted, {signing.fingerprint(public): public})

    def test_role_and_status_are_enforced(self):
        _, public = signing.generate_keypair()
        for field, value in (("role", "lane"), ("status", "retired")):
            with self.subTest(field=field):
                with tempfile.TemporaryDirectory() as tmp:
                    path = self.write_store(
                        tmp, [self.entry(public, **{field: value})]
                    )
                    with self.assertRaises(signing.SigningError):
                        signing.read_trust_store(path)

    def test_fingerprint_mismatch_is_rejected(self):
        _, public = signing.generate_keypair()
        with tempfile.TemporaryDirectory() as tmp:
            path = self.write_store(
                tmp,
                [self.entry(public, fingerprint="sha256:" + "0" * 64)],
            )
            with self.assertRaises(signing.SigningError):
                signing.read_trust_store(path)

    def test_duplicate_and_empty_stores_are_rejected(self):
        _, public = signing.generate_keypair()
        with tempfile.TemporaryDirectory() as tmp:
            path = self.write_store(tmp, [self.entry(public), self.entry(public)])
            with self.assertRaises(signing.SigningError):
                signing.read_trust_store(path)
        with tempfile.TemporaryDirectory() as tmp:
            path = self.write_store(tmp, [])
            with self.assertRaises(signing.SigningError):
                signing.read_trust_store(path)
        with self.assertRaises(signing.SigningError):
            signing.read_trust_store(Path(tmp) / "absent.json")

    def test_generated_store_round_trips(self):
        seed, public = signing.generate_keypair()
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "store.json"
            signing.write_trust_store(store, public)
            self.assertEqual(
                signing.read_trust_store(store),
                {signing.fingerprint(public): public},
            )


class PathSecurityCases(unittest.TestCase):
    """B1/B2: the coordinator ACL policy accepts the positive path too."""

    ADMIN = "S-1-5-32-544"
    SYSTEM = "S-1-5-18"
    USERS = "S-1-5-32-545"
    LANE = "S-1-12-1-2463848790-1132923800-2147897788-858325250"
    ALLOW = 0
    DENY = 1
    AUDIT = 2
    INHERIT_ONLY = 0x08
    FULL = 0x1F01FF

    def test_coordinator_owned_windows_acl_is_accepted(self):
        self.assertEqual(
            signing.coordinator_acl_errors(
                "store",
                self.ADMIN,
                [
                    (self.ALLOW, self.FULL, self.ADMIN),
                    (self.ALLOW, self.FULL, self.SYSTEM),
                ],
            ),
            [],
        )

    def test_non_coordinator_windows_owner_is_denied(self):
        errors = signing.coordinator_acl_errors(
            "store", self.LANE, [(self.ALLOW, self.FULL, self.LANE)]
        )
        self.assertTrue(any("owned by" in item for item in errors), errors)

    def test_null_dacl_is_denied(self):
        errors = signing.coordinator_acl_errors("store", self.ADMIN, None)
        self.assertTrue(any("NULL DACL" in item for item in errors), errors)

    def test_file_delete_child_is_treated_as_write(self):
        errors = signing.coordinator_acl_errors(
            "store", self.ADMIN, [(self.ALLOW, 0x40, self.USERS)]
        )
        self.assertTrue(any("write access" in item for item in errors), errors)

    def test_inherit_only_ace_is_not_an_effective_grant(self):
        aces = [(self.ALLOW, self.INHERIT_ONLY, self.FULL, self.USERS)]
        self.assertEqual(
            signing.coordinator_acl_errors("store", self.ADMIN, aces),
            [],
        )
        self.assertEqual(
            signing.windows_delete_child_ace_errors("parent", aces),
            [],
        )

    def test_audit_ace_is_not_an_access_grant(self):
        aces = [(self.AUDIT, 0, self.FULL, self.USERS)]
        self.assertEqual(
            signing.coordinator_acl_errors("store", self.ADMIN, aces),
            [],
        )
        self.assertEqual(
            signing.windows_delete_child_ace_errors("parent", aces),
            [],
        )

    def test_full_control_ace_on_parent_is_a_delete_child_grant(self):
        errors = signing.windows_delete_child_ace_errors(
            "parent", [(self.ALLOW, 0, self.FULL, self.USERS)]
        )
        self.assertTrue(
            any("delete-child" in item and self.USERS in item for item in errors),
            errors,
        )

    def test_null_dacl_parent_fails_closed_for_delete_child(self):
        errors = signing.windows_delete_child_ace_errors("parent", None)
        self.assertTrue(any("NULL DACL" in item for item in errors), errors)

    def test_posix_delete_child_mode_policy(self):
        for mode in (0o755, 0o750, 0o700):
            with self.subTest(mode=oct(mode)):
                self.assertEqual(
                    signing.posix_delete_child_errors("parent", mode), []
                )
        for mode in (0o775, 0o757, 0o777, 0o702):
            with self.subTest(mode=oct(mode)):
                errors = signing.posix_delete_child_errors("parent", mode)
                self.assertTrue(
                    any("writable" in item for item in errors), errors
                )

    def test_non_coordinator_read_is_denied_only_for_a_secret(self):
        aces = [(self.ALLOW, 0x1, self.USERS)]
        self.assertEqual(
            signing.coordinator_acl_errors("public", self.ADMIN, aces),
            [],
        )
        errors = signing.coordinator_acl_errors(
            "secret", self.ADMIN, aces, require_private_read=True
        )
        self.assertTrue(any("read access" in item for item in errors), errors)

    def test_posix_coordinator_mode_is_accepted(self):
        self.assertEqual(
            signing.posix_mode_errors("path", 0, 0o600), []
        )
        self.assertEqual(
            signing.posix_mode_errors(
                "secret", 0, 0o600, require_private_read=True
            ),
            [],
        )

    def test_posix_owner_and_modes_are_denied(self):
        self.assertTrue(signing.posix_mode_errors("path", 501, 0o600))
        self.assertTrue(
            any("writable" in item for item in signing.posix_mode_errors("path", 0, 0o660))
        )
        self.assertTrue(
            any(
                "readable by group or other" in item
                for item in signing.posix_mode_errors(
                    "secret", 0, 0o644, require_private_read=True
                )
            )
        )

    def test_bounded_chain_checks_the_root_and_descendants_only(self):
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Aegis"
            state = root / "cleanup-state"
            state.mkdir(parents=True)
            seen = []
            delete_child_seen = []

            def checker(path, *, require_private_read=False, coordinator_sids=None):
                seen.append(Path(path))
                return []

            def delete_checker(path, *, coordinator_sids=None):
                delete_child_seen.append(Path(path))
                return []

            with mock.patch.object(
                signing, "_path_security_errors", side_effect=checker
            ), mock.patch.object(
                signing, "_delete_child_errors", side_effect=delete_checker
            ):
                errors = signing.secure_path_errors(state, coordinator_root=root)
        self.assertEqual(errors, [])
        self.assertEqual(
            [path.resolve() for path in seen],
            [root.resolve(), state.resolve()],
        )
        # The only check above the root is the root's immediate parent for a
        # delete-child grant. C:\, C:\ProgramData and every other ancestor are
        # deliberately not inspected.
        self.assertEqual(
            [path.resolve() for path in delete_child_seen],
            [Path(tmp).resolve()],
        )

    def test_path_outside_the_coordinator_root_is_denied_without_an_ancestor_walk(self):
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Aegis"
            root.mkdir()
            outside = Path(tmp) / "elsewhere"
            outside.mkdir()
            seen = []

            def checker(path, *, require_private_read=False, coordinator_sids=None):
                seen.append(Path(path))
                return []

            with mock.patch.object(
                signing, "_path_security_errors", side_effect=checker
            ):
                errors = signing.secure_path_errors(outside, coordinator_root=root)
        self.assertTrue(
            any("outside the fixed coordinator root" in item for item in errors),
            errors,
        )
        self.assertEqual(seen, [])

    @staticmethod
    def _current_sid():
        import csv
        import io
        import subprocess

        output = subprocess.check_output(
            ["whoami", "/user", "/fo", "csv", "/nh"], text=True
        )
        return next(csv.reader(io.StringIO(output)))[1].strip()

    @staticmethod
    def _icacls(*arguments):
        import subprocess

        return subprocess.run(
            ["icacls", *arguments], capture_output=True, text=True, check=False
        )

    @unittest.skipUnless(os.name == "nt", "Windows ACL test")
    def test_real_path_coordinator_acl_is_accepted(self):
        """A real temporary root with a lane-denying DACL passes the check.

        This host's filtered administrator cannot set a file's owner to
        BUILTIN\\Administrators (no SeRestorePrivilege), so the test account's
        SID is supplied as the coordinator identity while the production
        default remains Administrators/SYSTEM. The DACL, descriptor parsing,
        bounded root walk and delete-child check are all real OS operations.
        """

        sid = self._current_sid()
        coordinators = frozenset({sid, "S-1-5-18", "S-1-5-32-544"})
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp) / "parent"
            root = parent / "Aegis"
            state = root / "cleanup-state"
            state.mkdir(parents=True)
            # Bind the parent too, so the root's delete-child check does not
            # depend on the host's %TEMP% ACL.
            for target in (parent, root):
                result = self._icacls(
                    str(target),
                    "/inheritance:r",
                    "/grant:r",
                    f"*{sid}:(OI)(CI)F",
                    "*S-1-5-18:(OI)(CI)F",
                )
                if result.returncode != 0:
                    self.skipTest(
                        "this host cannot set a coordinator-only ACL: "
                        + (result.stderr.strip() or result.stdout.strip())
                    )
            errors = signing.secure_path_errors(
                state, coordinator_root=root, coordinator_sids=coordinators
            )
            self.assertEqual(errors, [])
            # The real DACL scan must refuse a real lane write grant.
            granted = self._icacls(
                str(root), "/grant", "*S-1-5-32-545:(OI)(CI)(M)"
            )
            self.assertEqual(
                granted.returncode, 0, granted.stderr or granted.stdout
            )
            refused = signing.secure_path_errors(
                state, coordinator_root=root, coordinator_sids=coordinators
            )
        self.assertTrue(
            any(
                "S-1-5-32-545" in item and "write access" in item
                for item in refused
            ),
            refused,
        )

    @unittest.skipUnless(os.name == "nt", "Windows ACL test")
    def test_real_path_lane_owned_root_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp) / "parent"
            with windows_acl_support.lane_default_owner():
                root = parent / "Aegis"
                state = root / "cleanup-state"
                state.mkdir(parents=True)
            windows_acl_support.protect_parent(parent)
            errors = signing.secure_path_errors(
                state, coordinator_root=root
            )
        self.assertTrue(any("owned by" in item for item in errors), errors)

    @unittest.skipUnless(os.name == "nt", "Windows ACL test")
    def test_real_path_delete_child_grant_on_root_parent_is_denied(self):
        sid = self._current_sid()
        coordinators = frozenset({sid, "S-1-5-18", "S-1-5-32-544"})
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp) / "parent"
            root = parent / "Aegis"
            state = root / "cleanup-state"
            state.mkdir(parents=True)
            parent_acl = self._icacls(
                str(parent),
                "/inheritance:r",
                "/grant:r",
                f"*{sid}:(OI)(CI)F",
                "*S-1-5-18:(OI)(CI)F",
                "*S-1-5-32-545:(DC)",
            )
            root_acl = self._icacls(
                str(root),
                "/inheritance:r",
                "/grant:r",
                f"*{sid}:(OI)(CI)F",
                "*S-1-5-18:(OI)(CI)F",
            )
            if parent_acl.returncode != 0 or root_acl.returncode != 0:
                self.skipTest(
                    "this host cannot set a coordinator-only ACL: "
                    + (parent_acl.stderr or root_acl.stderr).strip()
                )
            errors = signing.secure_path_errors(
                state, coordinator_root=root, coordinator_sids=coordinators
            )
        self.assertTrue(
            any(
                "delete-child" in item and "S-1-5-32-545" in item
                for item in errors
            ),
            errors,
        )

    @unittest.skipUnless(os.name == "nt", "Windows ACL test")
    def test_real_inherit_only_full_control_ace_is_not_a_delete_child_grant(self):
        """An inherit-only ACE does not apply to the parent itself."""
        sid = self._current_sid()
        coordinators = frozenset({sid, "S-1-5-18", "S-1-5-32-544"})
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp) / "parent"
            parent.mkdir()
            parent_acl = self._icacls(
                str(parent),
                "/inheritance:r",
                "/grant:r",
                f"*{sid}:F",
                "*S-1-5-18:F",
                "*S-1-5-32-545:(OI)(CI)(IO)F",
            )
            if parent_acl.returncode != 0:
                self.skipTest(
                    "this host cannot set an inherit-only ACE: "
                    + (parent_acl.stderr or parent_acl.stdout).strip()
                )
            errors = signing._windows_delete_child_errors(
                parent, coordinator_sids=coordinators
            )
        self.assertEqual(errors, [])

    @unittest.skipUnless(os.name == "nt", "Windows ACL test")
    def test_real_null_dacl_parent_is_denied_for_delete_child(self):
        import ctypes

        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp) / "parent"
            parent.mkdir()
            advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
            advapi32.SetNamedSecurityInfoW.argtypes = [
                ctypes.c_wchar_p,
                ctypes.c_int,
                ctypes.c_ulong,
                ctypes.c_void_p,
                ctypes.c_void_p,
                ctypes.c_void_p,
                ctypes.c_void_p,
            ]
            advapi32.SetNamedSecurityInfoW.restype = ctypes.c_ulong
            result = advapi32.SetNamedSecurityInfoW(
                str(parent),
                1,  # SE_FILE_OBJECT
                0x00000004,  # DACL_SECURITY_INFORMATION, NULL DACL
                None,
                None,
                None,
                None,
            )
            self.assertEqual(result, 0)
            try:
                errors = signing._windows_delete_child_errors(parent)
            finally:
                self._icacls(str(parent), "/reset")
        self.assertTrue(any("NULL DACL" in item for item in errors), errors)


class SeedFileCases(unittest.TestCase):
    def test_json_seed_file_round_trips(self):
        seed, _ = signing.generate_keypair()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "seed.json"
            signing.write_private_key(path, seed)
            self.assertEqual(signing.read_private_key(path), seed)

    def test_plain_hex_seed_is_accepted(self):
        seed, _ = signing.generate_keypair()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "seed.hex"
            path.write_text(seed.hex() + "\n", encoding="utf-8")
            if os.name != "nt":
                path.chmod(0o600)
            self.assertEqual(signing.read_private_key(path), seed)

    @unittest.skipIf(os.name == "nt", "POSIX file-mode check")
    def test_group_readable_seed_is_refused(self):
        seed, _ = signing.generate_keypair()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "seed.json"
            signing.write_private_key(path, seed)
            path.chmod(0o644)
            with self.assertRaises(signing.SigningError) as raised:
                signing.read_private_key(path)
        self.assertIn("chmod 600", str(raised.exception))

    def test_existing_seed_file_is_not_overwritten(self):
        seed, _ = signing.generate_keypair()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "seed.json"
            signing.write_private_key(path, seed)
            with self.assertRaises(signing.SigningError):
                signing.write_private_key(path, seed)


if __name__ == "__main__":
    unittest.main()
