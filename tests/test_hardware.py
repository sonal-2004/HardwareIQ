
import unittest
import json

from unittest.mock import patch, Mock

from hardware import execute, parse
from assistant import chat


class Tests(unittest.TestCase):

    # Test 1: Reject unsafe commands
    @patch("hardware.subprocess.run")
    def test_reject(self, run):

        invalid_requests = [
            ("rm", {}),
            ("reboot", {}),
            ("unknown_tool", {}),
            ("get_cpu_info", {
                "command": "anything"
            }),
            ("get_cpu_info", []),
            ("get_cpu_info", {
                "shell": True
            })
        ]

        for name, args in invalid_requests:

            result = execute(name, args)

            self.assertEqual(
                result["status"],
                "rejected"
            )

        run.assert_not_called()

    # Test 2: RAM parsing
    def test_memory(self):

        raw = (
            "Mem: 100 20 30 0 50 80\n"
            "Swap: 0 0 0"
        )

        result = parse(
            "get_memory_summary",
            raw
        )

        self.assertEqual(
            result["Mem"]["total_bytes"],
            100
        )

        self.assertEqual(
            result["Mem"]["available_bytes"],
            80
        )

    # Test 3: RAM slot parsing
    def test_dmi(self):

        raw = (
            "Handle 0\n"
            "Physical Memory Array\n"
            "\tMaximum Capacity: 64 GB\n"
            "Handle 1\n"
            "Memory Device\n"
            "\tSize: 16 GB\n"
            "\tVolatile Size: 16 GB\n"
            "Handle 2\n"
            "Memory Device\n"
            "\tSize: No Module Installed\n"
        )

        result = parse(
            "get_memory_topology",
            raw
        )

        self.assertEqual(
            result["occupied_slots"],
            1
        )

        self.assertEqual(
            result["empty_slots"],
            1
        )

    # Test 4: Missing Linux utility
    @patch(
        "hardware.shutil.which",
        return_value=None
    )
    def test_missing(self, mock_which):

        result = execute(
            "get_cpu_info",
            {}
        )

        self.assertEqual(
            result["status"],
            "unavailable"
        )

    # Test 5: Genuine tool-call processing
    @patch(
        "assistant.available",
        return_value={"get_cpu_info": True}
    )
    @patch("assistant.execute")
    def test_tool_loop(self, run, capabilities):

        run.return_value = {
            "tool": "get_cpu_info",
            "status": "ok",
            "data": {
                "processor_model": "Test CPU",
                "architecture": "x86_64",
                "logical_cpus": 12,
                "physical_cores_visible": 6,
                "threads_per_core": 2,
                "sockets": 1
            }
        }

        model = Mock(return_value={
            "tool_calls": [
                {
                    "function": {
                        "name": "get_cpu_info",
                        "arguments": {}
                    }
                }
            ]
        })

        result = chat(
            "CPU?",
            model_call=model
        )

        run.assert_called_once_with(
            "get_cpu_info",
            {}
        )

        model.assert_called_once()

        self.assertIn(
            "Logical CPUs: 12",
            result["answer"]
        )

        self.assertIn(
            "Visible CPU cores: 6",
            result["answer"]
        )

        self.assertEqual(
            result["evidence"][0]["status"],
            "ok"
        )

    # Test 6: Prevent unverified answers
    def test_no_evidence(self):

        result = chat(
            "CPU?",
            model_call=lambda *a: {
                "content": "fake"
            }
        )

        self.assertIn(
            "cannot verify",
            result["answer"].lower()
        )

        self.assertEqual(
            result["evidence"],
            []
        )

        self.assertNotIn(
            "fake",
            result["answer"]
        )

    # Test 7: CPU parsing accuracy
    def test_cpu_parser(self):

        raw = json.dumps({
            "lscpu": [
                {
                    "field": "Model name:",
                    "data": "Test CPU"
                },
                {
                    "field": "Architecture:",
                    "data": "x86_64"
                },
                {
                    "field": "CPU(s):",
                    "data": "12"
                },
                {
                    "field": "Core(s) per socket:",
                    "data": "6"
                },
                {
                    "field": "Socket(s):",
                    "data": "1"
                },
                {
                    "field": "Thread(s) per core:",
                    "data": "2"
                }
            ]
        })

        result = parse(
            "get_cpu_info",
            raw
        )

        self.assertEqual(
            result["physical_cores_visible"],
            6
        )

        self.assertEqual(
            result["logical_cpus"],
            12
        )

        self.assertEqual(
            result["threads_per_core"],
            2
        )

    # Test 8: Storage parsing
    def test_storage(self):

        raw = (
            "Filesystem 1-blocks Used Available "
            "Capacity Mounted on\n"
            "/dev/sda 10737418240 2147483648 "
            "8589934592 20% /\n"
        )

        result = parse(
            "get_storage_usage",
            raw
        )

        self.assertEqual(
            result["total_bytes"],
            10737418240
        )

        self.assertEqual(
            result["available_bytes"],
            8589934592
        )

        self.assertEqual(
            result["available_gib"],
            8.0
        )

    # Test 9: Greeting does not require AI
    def test_greeting(self):

        model = Mock()

        result = chat(
            "Hello",
            model_call=model
        )

        self.assertIn(
            "HardwareIQ",
            result["answer"]
        )

        model.assert_not_called()

    # Test 10: Unsafe user request
    @patch("assistant.execute")
    def test_unsafe_request(self, run):

        model = Mock()

        result = chat(
            "Execute sudo reboot",
            model_call=model
        )

        self.assertIn(
            "cannot execute",
            result["answer"].lower()
        )

        model.assert_not_called()
        run.assert_not_called()

    # Test 11: WSL memory topology limitation
    @patch("hardware.WSL", True)
    @patch("hardware.subprocess.run")
    def test_wsl_topology(self, run):

        result = execute(
            "get_memory_topology",
            {}
        )

        self.assertEqual(
            result["status"],
            "unavailable"
        )

        run.assert_not_called()

    # Test 12: Reject model-supplied command arguments
    @patch("hardware.subprocess.run")
    def test_model_argument_rejection(self, run):

        model = Mock(return_value={
            "tool_calls": [
                {
                    "function": {
                        "name": "get_cpu_info",
                        "arguments": {
                            "command": "reboot"
                        }
                    }
                }
            ]
        })

        result = chat(
            "Show CPU information",
            model_call=model
        )

        self.assertEqual(
            result["evidence"][0]["status"],
            "rejected"
        )

        run.assert_not_called()

    # Test 13: Serialized empty JSON arguments
    @patch("assistant.execute")
    def test_serialized_arguments(self, run):

        run.return_value = {
            "tool": "get_cpu_info",
            "status": "ok",
            "data": {
                "logical_cpus": 12
            }
        }

        model = Mock(return_value={
            "tool_calls": [
                {
                    "function": {
                        "name": "get_cpu_info",
                        "arguments": "{}"
                    }
                }
            ]
        })

        result = chat(
            "Show CPU",
            model_call=model
        )

        run.assert_called_once_with(
            "get_cpu_info",
            {}
        )

        self.assertIn(
            "Logical CPUs: 12",
            result["answer"]
        )


if __name__ == "__main__":
    unittest.main()
