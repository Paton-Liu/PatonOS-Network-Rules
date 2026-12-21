"""Regression tests for ipverse data versus GitHub commit-history failures."""

import io
import json
from contextlib import ExitStack, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import acquire
import refresh


ITEM = {
    "id": "netflix",
    "file": "netflix.yaml",
    "provider_name": "netflix",
    "acquire": "v2fly",
    "v2fly_category": "netflix",
    "ipverse_asns": [2906, 40027],
    "ipverse_label": "netflix",
    "url": "https://github.com/v2fly/domain-list-community/blob/master/data/netflix",
    "project": "v2fly/domain-list-community and ipverse/as-ip-blocks",
    "license": "MIT AND CC0-1.0",
}
DATE = "2026-12-11 02:30:47"
DOMAIN = "DOMAIN-SUFFIX,netflix.com"
PREFIXES = {
    (2906, "ipv4"): [f"192.0.2.{i}/32" for i in range(1, 6)],
    (2906, "ipv6"): ["2001:db8:1::/48"],
    (40027, "ipv4"): [f"198.51.100.{i}/32" for i in range(1, 6)],
    (40027, "ipv6"): ["2001:db8:2::/48"],
}
PRIOR = acquire.render_classical(
    [f"UPDATED: {DATE}"],
    [DOMAIN] + [
        f"IP-CIDR{'6' if family == 'ipv6' else ''},{prefix},no-resolve"
        for (_, family), prefixes in PREFIXES.items() for prefix in prefixes
    ],
)


class RefreshCommitHistoryTests(unittest.TestCase):
    def setUp(self):
        stack = self.enterContext(ExitStack())
        root = Path(stack.enter_context(TemporaryDirectory()))
        self.prior = root / "dist/rules/netflix.yaml"
        self.prior.parent.mkdir(parents=True)
        self.prior.write_bytes(PRIOR)
        stack.enter_context(patch.object(refresh, "ROOT", root))
        stack.enter_context(patch.object(acquire, "expand_v2fly", return_value=([DOMAIN], ["netflix"])))
        stack.enter_context(patch.object(acquire.time, "sleep"))
        self.output = stack.enter_context(redirect_stdout(io.StringIO()))
        self.warn = stack.enter_context(patch.object(refresh, "warn"))
        self.open_history = stack.enter_context(patch.object(acquire.urllib.request, "urlopen", side_effect=self.history))
        self.download = stack.enter_context(patch.object(acquire, "download_text", side_effect=self.payload))
        self.status = 500
        self.changed = False
        self.invalid = False

    def history(self, request, **kwargs):
        if self.status and "as/2906/ipv4-aggregated.txt" in request.full_url:
            raise HTTPError(request.full_url, self.status, "fixture error", {}, None)
        return io.BytesIO(json.dumps([{
            "commit": {"committer": {"date": DATE.replace(" ", "T") + "Z"}}
        }]).encode())

    def payload(self, url):
        asn, file = url.split("/")[-2:]
        family = file.split("-")[0]
        prefixes = PREFIXES[(int(asn), family)][:]
        if asn == "2906" and family == "ipv6":
            if self.changed:
                prefixes.append("2001:db8:3::/48")
            if self.invalid:
                prefixes.append("invalid")
        return "# Netflix\n" + "\n".join(prefixes)

    def materialize(self):
        return refresh.materialize_upstream(ITEM, reuse_existing=True)

    def test_retries_then_reuses_exact_snapshot_when_payload_unchanged(self):
        self.assertEqual(self.materialize(), PRIOR)
        self.assertEqual(self.download.call_count, 4)
        requests = [call.args[0].full_url for call in self.open_history.call_args_list]
        self.assertEqual(sum("as/2906/ipv4-aggregated.txt" in url for url in requests), 4)
        self.assertIn("payload unchanged", self.warn.call_args.args[0])

    def test_withholds_changed_payload_until_history_recovers(self):
        self.changed = True
        self.assertEqual(self.materialize(), PRIOR)
        self.assertIn("changed payload withheld", self.warn.call_args.args[0])
        self.status = None
        result = self.materialize()
        self.assertIn(b"2001:db8:3::/48", result)
        self.assertIn(f"# UPDATED: {DATE}".encode(), result)
        self.assertIn(f"newest ipv4 file date {DATE}.".encode(), result)

    def test_without_dated_snapshot_fails_closed(self):
        self.prior.unlink()
        with self.assertRaisesRegex(SystemExit, "no dated committed snapshot"):
            self.materialize()
        self.prior.write_bytes(PRIOR.replace(DATE.encode(), b"unknown"))
        with self.assertRaisesRegex(SystemExit, "no dated committed snapshot"):
            self.materialize()

    def test_bad_payload_is_not_treated_as_missing_metadata(self):
        self.invalid = True
        with self.assertRaisesRegex(RuntimeError, "bad prefix"):
            self.materialize()
        self.open_history.assert_called_once()  # v2fly only

    def test_payload_download_failure_is_not_treated_as_missing_metadata(self):
        self.download.side_effect = HTTPError("https://example.com", 500, "payload failure", {}, None)
        with self.assertRaises(HTTPError):
            self.materialize()

    def test_permanent_history_error_is_not_silenced(self):
        self.status = 404
        with self.assertRaisesRegex(RuntimeError, "HTTP Error 404"):
            self.materialize()

    def test_update_keeps_netflix_and_validates_other_provider_changes(self):
        self.changed = True
        other_source = {"id": "other", "url": "https://example.com/other.yaml"}
        with (
            patch.object(refresh, "load_catalog", return_value={"upstream": [ITEM, other_source], "mihomo_version": "fixture"}),
            patch.object(refresh, "ensure_mihomo", return_value="mihomo"),
            patch.object(acquire, "download", return_value=b"other provider updated"),
            patch.object(refresh, "build", return_value=({"dist/rules/netflix.yaml": PRIOR}, [])) as build,
            patch.object(refresh, "write_tree") as write,
            patch.object(refresh, "run_secret_scan") as scan,
        ):
            self.assertEqual(refresh.main(["refresh.py", "update"]), 0)
        self.assertEqual(build.call_args.args[1], {"netflix": PRIOR, "other": b"other provider updated"})
        write.assert_called_once_with(build.return_value[0])
        scan.assert_called_once()


if __name__ == "__main__":
    unittest.main()
