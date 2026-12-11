#!/usr/bin/env python3
"""Trust manifest checks on an entry's `trustManifests` array (§4.5, §4.5.1).

The term is an array, every element carries `contributor`, and the element whose
contributor denotes the URN publisher domain is the entry's publisher manifest.
A contributor denotes that domain only when it is the same domain, compared as
lowercase ASCII A-labels, so a subdomain is a third-party manifest (§4.5.1).
An entry whose manifests are all third-party MUST NOT be rejected for it, so the
publisher-manifest search reports and never fails.
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
CONFORMANCE_TOOL = REPO_ROOT / "conformance" / "bin" / "conformance-test"
PUBLISHER_CONTRIBUTOR = "did:web:acme.com"
THIRD_PARTY_CONTRIBUTOR = "https://assessor.example.org/org/1"


def _entry(**overrides):
    entry = {
        "identifier": "urn:air:acme.com:finance/reconciler",
        "displayName": "Invoice Reconciler",
        "type": "application/a2a-agent-card+json",
        "url": "https://api.acme.com/agents/reconciler.json",
        "representativeQueries": [
            "reconcile invoices against purchase orders",
            "match a payment to an open invoice",
        ],
    }
    entry.update(overrides)
    return entry


def _run(entry, *, timeout=10):
    with tempfile.TemporaryDirectory() as temp_dir:
        path = Path(temp_dir) / "ard.json"
        path.write_text(json.dumps({"entries": [entry]}), encoding="utf-8")
        return subprocess.run(
            [sys.executable, "-S", str(CONFORMANCE_TOOL), "manifest", str(path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )


class TrustManifestTests(unittest.TestCase):
    def assert_passed(self, result):
        self.assertEqual(
            result.returncode,
            0,
            f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}",
        )

    def test_publisher_manifest_is_found(self):
        result = _run(_entry(trustManifests=[{"contributor": PUBLISHER_CONTRIBUTOR}]))
        self.assert_passed(result)
        self.assertIn("Publisher manifest found", result.stdout)

    def test_third_party_only_manifest_passes(self):
        """§4.5.1: a registry MUST NOT reject an entry for carrying no publisher manifest."""
        result = _run(_entry(trustManifests=[{"contributor": THIRD_PARTY_CONTRIBUTOR}]))
        self.assert_passed(result)
        self.assertIn("No publisher manifest", result.stdout)

    def test_publisher_manifest_alongside_a_third_party_one_is_found(self):
        result = _run(
            _entry(
                trustManifests=[
                    {"contributor": THIRD_PARTY_CONTRIBUTOR},
                    {"contributor": PUBLISHER_CONTRIBUTOR},
                ]
            )
        )
        self.assert_passed(result)
        self.assertIn("Publisher manifest found", result.stdout)

    def test_subdomain_contributor_is_not_the_publisher_manifest(self):
        """§4.5.1: alignment is the same domain, so a subdomain does not align."""
        result = _run(_entry(trustManifests=[{"contributor": "spiffe://prod.acme.com/ns/prod/sa/weather"}]))
        self.assert_passed(result)
        self.assertIn("No publisher manifest", result.stdout)

    def test_publisher_domain_as_a_prefix_is_not_the_publisher_manifest(self):
        """§4.5.1: `acme.com.evil.example` is a different domain, not the publisher."""
        result = _run(_entry(trustManifests=[{"contributor": "spiffe://acme.com.evil.example/ns/prod/sa/weather"}]))
        self.assert_passed(result)
        self.assertIn("No publisher manifest", result.stdout)

    def test_contributor_case_does_not_affect_alignment(self):
        """§4.5.1: both sides are compared as lowercase ASCII A-labels."""
        result = _run(_entry(trustManifests=[{"contributor": "did:web:ACME.com"}]))
        self.assert_passed(result)
        self.assertIn("Publisher manifest found", result.stdout)

    def test_manifest_without_contributor_is_an_error(self):
        result = _run(_entry(trustManifests=[{"identity": PUBLISHER_CONTRIBUTOR}]))
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("missing required 'contributor'", result.stdout)

    def test_non_array_trust_manifests_is_an_error(self):
        result = _run(_entry(trustManifests={"contributor": PUBLISHER_CONTRIBUTOR}))
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("must be a JSON array", result.stdout)

    def test_non_object_element_is_an_error(self):
        result = _run(_entry(trustManifests=["did:web:acme.com"]))
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("must be a JSON object", result.stdout)

    def test_empty_array_is_equivalent_to_absent(self):
        empty = _run(_entry(trustManifests=[]))
        absent = _run(_entry())
        self.assert_passed(empty)
        self.assert_passed(absent)
        self.assertNotIn("Publisher manifest", empty.stdout)
        self.assertNotIn("No publisher manifest", empty.stdout)

    def test_singular_trust_manifest_warns_and_still_validates(self):
        result = _run(_entry(trustManifest={"identity": PUBLISHER_CONTRIBUTOR}))
        self.assert_passed(result)
        self.assertIn("Found singular 'trustManifest'", result.stdout)

    def test_entry_without_an_identifier_does_not_crash_the_trust_check(self):
        entry = _entry(trustManifests=[{"contributor": PUBLISHER_CONTRIBUTOR}])
        del entry["identifier"]
        result = _run(entry)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("Missing required 'identifier'", result.stdout)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
