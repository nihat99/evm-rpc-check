import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from urllib.error import URLError
from unittest.mock import patch

from rpc_check import CheckError, check_endpoint, main, request_result


URL = "https://rpc.example.invalid"
GENESIS = "0x" + "ab" * 32
CONTRACT = "0x" + "12" * 20
CODE_SHA256 = "0x4ec1a024510942f680c5564128c3027636b8ce874fc051a057aab275dbc9dffd"
CHAIN_ARGS = ["--rpc", URL, "--chain-id", "4221", "--genesis", GENESIS]


def response(request_id, result):
    return io.BytesIO(
        json.dumps({"jsonrpc": "2.0", "id": request_id, "result": result}).encode()
    )


class EndpointChecks(unittest.TestCase):
    @patch("rpc_check.urlopen")
    def test_reads_chain_genesis_and_deployment(self, urlopen):
        urlopen.side_effect = [
            response(1, "0x107d"),
            response(2, {"number": "0x0", "hash": GENESIS}),
            response(3, "0x6000"),
        ]
        self.assertEqual(
            check_endpoint(URL, 4221, GENESIS, CONTRACT, 5),
            {
                "chain_id": 4221,
                "genesis_hash": GENESIS,
                "contract": CONTRACT,
                "contract_code_bytes": 2,
            },
        )
        requests = [json.loads(call.args[0].data) for call in urlopen.call_args_list]
        self.assertEqual(
            [(item["method"], item["params"]) for item in requests],
            [
                ("eth_chainId", []),
                ("eth_getBlockByNumber", ["0x0", False]),
                ("eth_getCode", [CONTRACT, "latest"]),
            ],
        )
        self.assertTrue(all(call.kwargs == {"timeout": 5} for call in urlopen.call_args_list))

    @patch("rpc_check.urlopen")
    def test_rejects_wrong_chain_before_looking_up_genesis(self, urlopen):
        urlopen.return_value = response(1, "0x1")
        with self.assertRaisesRegex(CheckError, "unexpected chain ID 1"):
            check_endpoint(URL, 4221, GENESIS, None, 5)
        urlopen.assert_called_once()

    @patch("rpc_check.urlopen")
    def test_rejects_same_chain_id_with_different_genesis(self, urlopen):
        urlopen.side_effect = [
            response(1, "0x107d"),
            response(2, {"number": "0x0", "hash": "0x" + "00" * 32}),
        ]
        with self.assertRaisesRegex(CheckError, "unexpected genesis hash"):
            check_endpoint(URL, 4221, GENESIS, None, 5)

    @patch("rpc_check.urlopen")
    def test_rejects_address_without_bytecode(self, urlopen):
        urlopen.side_effect = [
            response(1, "0x107d"),
            response(2, {"number": "0x0", "hash": GENESIS}),
            response(3, "0x"),
        ]
        with self.assertRaisesRegex(CheckError, "no deployed bytecode"):
            check_endpoint(URL, 4221, GENESIS, CONTRACT, 5)

    @patch("rpc_check.urlopen")
    def test_checks_deployed_bytecode_digest(self, urlopen):
        urlopen.side_effect = [
            response(1, "0x107d"),
            response(2, {"number": "0x0", "hash": GENESIS}),
            response(3, "0x60AB"),
        ]
        args = [
            *CHAIN_ARGS, "--contract", CONTRACT,
            "--contract-code-sha256", "0x" + CODE_SHA256[2:].upper(),
        ]
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            self.assertEqual(main(args), 0)
        report = json.loads(stdout.getvalue())
        self.assertEqual(report["contract_code_sha256"], CODE_SHA256)
        self.assertEqual(report["contract_code_bytes"], 2)
        self.assertEqual(urlopen.call_count, 3)

    @patch("rpc_check.urlopen")
    def test_rejects_bytecode_digest_mismatch(self, urlopen):
        urlopen.side_effect = [
            response(1, "0x107d"),
            response(2, {"number": "0x0", "hash": GENESIS}),
            response(3, "0x60ab"),
        ]
        args = [*CHAIN_ARGS, "--contract", CONTRACT, "--contract-code-sha256", "0x" + "00" * 32]
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            self.assertEqual(main(args), 1)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn(f"unexpected bytecode SHA-256 {CODE_SHA256}", stderr.getvalue())

    @patch("rpc_check.urlopen")
    def test_rejects_invalid_digest_arguments_before_connecting(self, urlopen):
        for contract_args, digest, diagnostic in [
            ([], CODE_SHA256, "requires --contract"),
            (["--contract", CONTRACT], "0x1234", "must be a 0x-prefixed 32-byte digest"),
        ]:
            with self.subTest(contract_args=contract_args, digest=digest):
                args = [*CHAIN_ARGS, *contract_args, "--contract-code-sha256", digest]
                stderr = io.StringIO()
                with redirect_stderr(stderr), self.assertRaises(SystemExit) as exit_info:
                    main(args)
                self.assertEqual(exit_info.exception.code, 2)
                self.assertIn(diagnostic, stderr.getvalue())
        urlopen.assert_not_called()

    @patch("rpc_check.urlopen")
    def test_rejects_noncanonical_chain_id(self, urlopen):
        urlopen.return_value = response(1, "0x0107d")
        with self.assertRaisesRegex(CheckError, "expected a hexadecimal"):
            check_endpoint(URL, 4221, GENESIS, None, 5)

    @patch("rpc_check.urlopen")
    def test_rejects_mismatched_response_id(self, urlopen):
        urlopen.return_value = response(2, "0x107d")
        with self.assertRaisesRegex(CheckError, "response ID"):
            request_result(URL, 5, 1, "eth_chainId", [])

    @patch("rpc_check.urlopen")
    def test_reports_rpc_error_code(self, urlopen):
        urlopen.return_value = io.BytesIO(
            b'{"jsonrpc":"2.0","id":1,"error":{"code":-32601,"message":"Method not found"}}'
        )
        with self.assertRaisesRegex(CheckError, "JSON-RPC error -32601"):
            request_result(URL, 5, 1, "eth_chainId", [])

    @patch("rpc_check.urlopen", side_effect=URLError("fixture timeout"))
    def test_reports_connection_failure(self, urlopen):
        with self.assertRaisesRegex(CheckError, "could not read"):
            request_result(URL, 5, 1, "eth_chainId", [])


if __name__ == "__main__":
    unittest.main()
