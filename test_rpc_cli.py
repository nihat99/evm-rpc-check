import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from rpc_check import main


RPC = "https://rpc.example.invalid"
GENESIS = "0x" + "ab" * 32
ARGS = ["--rpc", RPC, "--chain-id", "4221", "--genesis", GENESIS]


class CommandLineChecks(unittest.TestCase):
    @patch("rpc_check.request_result")
    def test_success_prints_only_json_to_stdout(self, request_result):
        request_result.side_effect = ["0x107d", {"number": "0x0", "hash": GENESIS}]
        stdout, stderr = io.StringIO(), io.StringIO()

        with redirect_stdout(stdout), redirect_stderr(stderr):
            status = main(ARGS)

        self.assertEqual(status, 0)
        self.assertEqual(json.loads(stdout.getvalue()), {"chain_id": 4221, "genesis_hash": GENESIS})
        self.assertEqual(stderr.getvalue(), "")
        self.assertEqual(request_result.call_count, 2)

    @patch("rpc_check.request_result", return_value="0x1")
    def test_identity_mismatch_prints_only_a_diagnostic(self, request_result):
        stdout, stderr = io.StringIO(), io.StringIO()

        with redirect_stdout(stdout), redirect_stderr(stderr):
            status = main(ARGS)

        self.assertEqual(status, 1)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("unexpected chain ID 1", stderr.getvalue())
        request_result.assert_called_once()

    @patch("rpc_check.request_result")
    def test_invalid_timeout_exits_before_requesting_rpc(self, request_result):
        stdout, stderr = io.StringIO(), io.StringIO()

        with redirect_stdout(stdout), redirect_stderr(stderr):
            with self.assertRaises(SystemExit) as caught:
                main(ARGS + ["--timeout", "0"])

        self.assertEqual(caught.exception.code, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("--timeout must be a positive number", stderr.getvalue())
        request_result.assert_not_called()


if __name__ == "__main__":
    unittest.main()
